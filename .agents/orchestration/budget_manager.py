"""Resource policy and in-process or canonical-state resource accounting.

This class does not measure provider usage, authenticate prices, pause an
external account, or enforce remote billing. An execution adapter must reserve
a defensible upper bound, impose that bound on the real operation, and settle
measured usage. Provider/GPU use defaults to a zero allowance. ``BudgetManager``
retains its in-process API. ``PersistentBudget`` mutates the canonical campaign
document and MUST be used inside StateStore.transaction for writes.
"""

from collections.abc import Mapping
import copy
from decimal import Decimal, InvalidOperation
import hashlib
import json
import math
from pathlib import Path
import threading
import time
import uuid

from state_store import StateError, load_json


class BudgetExceeded(RuntimeError):
    """An allocation, elapsed-time check or recorded overrun violated a cap."""


_RESOURCES = ("tokens", "api_cost_usd", "compute_seconds", "gpu_seconds", "gpu_cost_usd")
_LIMITS = {
    "wall_seconds": ("max_campaign_wall_seconds", 3600),
    "tasks": ("max_campaign_tasks", 100),
    "attempts_per_task": ("max_attempts_per_task", 2),
    "tokens": ("max_campaign_tokens", 200000),
    "api_cost_usd": ("max_campaign_api_cost_usd", 0),
    "compute_seconds": ("max_campaign_compute_seconds", 3600),
    "gpu_seconds": ("max_campaign_gpu_seconds", 0),
    "gpu_cost_usd": ("max_campaign_gpu_cost_usd", 0),
}


def _quantity(name, value):
    if isinstance(value, bool) or not isinstance(value, (int, float, str, Decimal)):
        raise ValueError(f"{name} must be a finite nonnegative number")
    try:
        number = Decimal(str(value))
    except InvalidOperation as error:
        raise ValueError(f"{name} must be a finite nonnegative number") from error
    if not number.is_finite() or number < 0:
        raise ValueError(f"{name} must be a finite nonnegative number")
    if name in {"tokens", "tasks", "attempts_per_task"} and number != number.to_integral_value():
        raise ValueError(f"{name} must be an integer")
    return number


def _json_number(number):
    return int(number) if number == number.to_integral_value() else float(number)


class BudgetManager:
    """Reserve caps atomically, then settle actual usage or cancel allocations.

    Limits use the campaign config keys above; ``max_<resource>`` aliases are
    accepted as well. Unrelated settings in a shared config are ignored.
    ``max_attempts_per_task`` includes the initial attempt: 2 allows one retry.
    Reserving/then canceling still consumes an attempt and a distinct-task slot
    so repeated allocations cannot bypass retry limits. None of these counters
    claim that a task actually executed.
    """

    def __init__(self, limits, *, clock=time.monotonic):
        if not isinstance(limits, Mapping):
            raise ValueError("limits must be a mapping")
        self._limits = {}
        for name, (canonical, default) in _LIMITS.items():
            alias = "max_" + name
            if canonical in limits and alias in limits and limits[canonical] != limits[alias]:
                raise ValueError(f"conflicting limits: {canonical} and {alias}")
            self._limits[name] = _quantity(name, limits.get(canonical, limits.get(alias, default)))
        self._clock = clock
        self._started = clock()
        if not math.isfinite(self._started):
            raise ValueError("clock must return finite seconds")
        self._lock = threading.RLock()
        self._spent = {resource: Decimal(0) for resource in _RESOURCES}
        self._reservations = {}
        self._attempts = {}
        self._breaches = []

    def _elapsed(self):
        value = self._clock() - self._started
        if not math.isfinite(value) or value < 0:
            raise BudgetExceeded("clock moved backward or returned a nonfinite value")
        return Decimal(str(value))

    def _reserved(self):
        return {
            resource: sum(
                (item["amounts"][resource] for item in self._reservations.values()), Decimal(0)
            )
            for resource in _RESOURCES
        }

    def _check(self):
        if self._breaches:
            raise BudgetExceeded(
                "budget frozen after recorded overrun: " + "; ".join(self._breaches)
            )
        if self._elapsed() >= self._limits["wall_seconds"]:
            raise BudgetExceeded("campaign wall-clock limit exhausted")
        reserved = self._reserved()
        for resource in _RESOURCES:
            if self._spent[resource] + reserved[resource] > self._limits[resource]:
                raise BudgetExceeded(f"{resource} budget exhausted")

    def check(self):
        """Raise if the manager is frozen or the campaign wall clock expired."""
        with self._lock:
            self._check()

    def reserve(
        self, task_id, *, tokens=0, api_cost_usd=0, compute_seconds=0, gpu_seconds=0, gpu_cost_usd=0
    ):
        """Reserve upper bounds and an attempt; return an opaque reservation ID."""
        if not isinstance(task_id, str) or not task_id.strip():
            raise ValueError("task_id must be a nonempty string")
        values = {
            "tokens": tokens,
            "api_cost_usd": api_cost_usd,
            "compute_seconds": compute_seconds,
            "gpu_seconds": gpu_seconds,
            "gpu_cost_usd": gpu_cost_usd,
        }
        amounts = {key: _quantity(key, value) for key, value in values.items()}
        with self._lock:
            self._check()
            if any(item["task_id"] == task_id for item in self._reservations.values()):
                raise BudgetExceeded(f"task {task_id} already has an active reservation")
            if self._attempts.get(task_id, 0) >= self._limits["attempts_per_task"]:
                raise BudgetExceeded(f"attempt limit exhausted for task {task_id}")
            if task_id not in self._attempts and len(self._attempts) >= self._limits["tasks"]:
                raise BudgetExceeded("distinct-task limit exhausted")
            reserved = self._reserved()
            for resource in _RESOURCES:
                if (
                    self._spent[resource] + reserved[resource] + amounts[resource]
                    > self._limits[resource]
                ):
                    raise BudgetExceeded(f"{resource} reservation exceeds remaining budget")
            reservation_id = uuid.uuid4().hex
            self._reservations[reservation_id] = {"task_id": task_id, "amounts": amounts}
            self._attempts[task_id] = self._attempts.get(task_id, 0) + 1
            return reservation_id

    def settle(
        self,
        reservation_id,
        *,
        actual_tokens=None,
        actual_api_cost_usd=None,
        actual_compute_seconds=None,
        actual_gpu_seconds=None,
        actual_gpu_cost_usd=None,
    ):
        """Record actual usage and release unused capacity, exactly once.

        Actual values are required for every nonzero reserved resource. Missing
        values for zero reservations mean zero. Overruns are recorded before
        raising BudgetExceeded and freeze all later allocations; this preserves
        actual evidence even when an adapter failed to enforce its reservation.
        Settlement remains possible after wall-clock expiry to avoid losing
        usage records, but it raises after recording if the clock is exhausted.
        """
        values = {
            "tokens": actual_tokens,
            "api_cost_usd": actual_api_cost_usd,
            "compute_seconds": actual_compute_seconds,
            "gpu_seconds": actual_gpu_seconds,
            "gpu_cost_usd": actual_gpu_cost_usd,
        }
        with self._lock:
            if reservation_id not in self._reservations:
                raise ValueError("unknown or already settled reservation")
            reservation = self._reservations[reservation_id]
            actual = {}
            for resource, value in values.items():
                if value is None and reservation["amounts"][resource] != 0:
                    raise ValueError(f"actual_{resource} is required for this reservation")
                actual[resource] = _quantity(resource, 0 if value is None else value)
            del self._reservations[reservation_id]
            for resource, quantity in actual.items():
                self._spent[resource] += quantity
                if quantity > reservation["amounts"][resource]:
                    self._breaches.append(f"{reservation_id}: {resource} exceeded its reservation")
            receipt = {
                "reservation_id": reservation_id,
                "task_id": reservation["task_id"],
                "actual": {key: _json_number(value) for key, value in actual.items()},
            }
            self._check()
            return receipt

    def cancel(self, reservation_id):
        """Release unused allocation, retaining its attempt count; no usage claim."""
        with self._lock:
            if reservation_id not in self._reservations:
                raise ValueError("unknown or already settled reservation")
            item = self._reservations.pop(reservation_id)
            return {"reservation_id": reservation_id, "task_id": item["task_id"], "cancelled": True}

    def snapshot(self):
        """Return JSON-compatible counters for audit; not proof of execution."""
        with self._lock:
            return {
                "limits": {key: _json_number(value) for key, value in self._limits.items()},
                "elapsed_seconds": _json_number(self._elapsed()),
                "spent": {key: _json_number(value) for key, value in self._spent.items()},
                "reserved": {key: _json_number(value) for key, value in self._reserved().items()},
                "attempts_reserved": dict(self._attempts),
                "distinct_tasks_reserved": len(self._attempts),
                "active_reservations": {
                    key: {
                        "task_id": value["task_id"],
                        "amounts": {
                            resource: _json_number(amount)
                            for resource, amount in value["amounts"].items()
                        },
                    }
                    for key, value in self._reservations.items()
                },
                "breaches": list(self._breaches),
                "external_billing_enforced": False,
            }


DEFAULT_POLICY_PATH = Path(__file__).resolve().parents[1] / "config/resource_limits.yaml"
POLICY_DEFAULTS = {
    "max_concurrent_agents": 3,
    "max_attempts_per_task": 2,
    "agent_timeout_seconds": 1800,
    "max_campaign_tasks": 100,
    "max_campaign_tokens": 200000,
    "max_campaign_api_cost_usd": 0,
    "max_campaign_compute_seconds": 3600,
    "max_campaign_wall_seconds": 3600,
    "max_campaign_gpu_seconds": 0,
    "max_campaign_gpu_cost_usd": 0,
    "max_command_output_bytes": 65536,
}


def normalize_policy(document):
    """Validate the execution subset of the shared JSON-compatible policy."""
    if (
        not isinstance(document, dict)
        or type(document.get("schema_version")) is not int
        or document["schema_version"] != 1
    ):
        raise StateError("Resource policy requires schema_version 1")
    result = {"schema_version": 1}
    integers = {
        "max_concurrent_agents",
        "max_attempts_per_task",
        "max_campaign_tasks",
        "max_campaign_tokens",
        "max_command_output_bytes",
    }
    for name, default in POLICY_DEFAULTS.items():
        value = document.get(name, default)
        if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
            raise StateError(f"Resource policy {name} must be a finite nonnegative number")
        if name in integers and type(value) is not int:
            raise StateError(f"Resource policy {name} must be an integer")
        if name in {"max_concurrent_agents", "max_attempts_per_task"} and not 1 <= value <= 100:
            raise StateError(f"Resource policy {name} must be between 1 and 100")
        if name == "agent_timeout_seconds" and value <= 0:
            raise StateError("Resource policy agent_timeout_seconds must be positive")
        if name == "max_command_output_bytes" and value > 1024 * 1024:
            raise StateError("Resource policy command output cannot exceed 1 MiB per attempt")
        result[name] = value
    return result


def policy_digest(policy):
    return hashlib.sha256(
        json.dumps(policy, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    ).hexdigest()


def load_resource_policy(path=None):
    return normalize_policy(load_json(path or DEFAULT_POLICY_PATH, max_bytes=65536))


def campaign_policy(state, path=None, *, persist=False):
    """Pin one policy per campaign; explicit alternate files must match it.

    Existing campaigns without a pinned policy adopt the shared policy on their
    first mutation. Earlier usage is explicitly unmeasured. A new process cannot
    enlarge a pinned cap by supplying a different file. Changing a campaign's
    policy requires a separately reviewed migration; this API has no reset flag.
    """
    recorded = state.get("resource_policy")
    policy = load_resource_policy(path) if recorded is None else normalize_policy(recorded)
    if recorded is not None:
        if recorded != policy or state.get("resource_policy_sha256") != policy_digest(policy):
            raise StateError("Pinned resource policy checksum or normalized content mismatch")
        if path is not None and load_resource_policy(path) != policy:
            raise StateError("Resource policy differs from the pinned campaign policy")
    if persist and recorded is None:
        state["resource_policy"] = copy.deepcopy(policy)
        state["resource_policy_sha256"] = policy_digest(policy)
        state["resource_accounting_coverage"] = (
            "Owned local commands after policy adoption; earlier and external usage is unmeasured"
        )
    return policy


def bounded_override(value, policy, key, *, minimum=1):
    limit = policy[key]
    effective = limit if value is None else value
    if (
        type(effective) not in (int, float)
        or not math.isfinite(effective)
        or effective < minimum
        or effective > limit
    ):
        raise StateError(f"Override for {key} must be between {minimum} and policy cap {limit}")
    if (
        type(limit) is int
        and key in {"max_concurrent_agents", "max_attempts_per_task", "max_command_output_bytes"}
        and type(effective) is not int
    ):
        raise StateError(f"Override for {key} must be an integer")
    return effective


def clock_anchor():
    """Wall time survives reboot; monotonic time also guards same-boot rollback."""
    return {
        "wall_seconds": time.time(),
        "monotonic_seconds": time.monotonic(),
        "boot_id": Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
    }


def elapsed_since(anchor):
    current = clock_anchor()
    elapsed = current["wall_seconds"] - anchor["wall_seconds"]
    if anchor["boot_id"] == current["boot_id"]:
        elapsed = max(elapsed, current["monotonic_seconds"] - anchor["monotonic_seconds"])
    if not math.isfinite(elapsed) or elapsed < 0:
        raise BudgetExceeded("Campaign clock moved backward across a restart")
    return elapsed


class PersistentBudget:
    """A ledger inside the locked canonical state, never a separate snapshot.

    Attempts and distinct tasks come from the canonical task histories. Local
    compute means summed elapsed command seconds, including bounded cleanup,
    not CPU-seconds. Settlement always preserves usage and breaches; it does not
    raise after recording an overrun, which would roll back StateStore writes.
    """

    def __init__(self, state, policy):
        self.state = state
        self.policy = policy
        self.ledger = state.setdefault(
            "local_execution_budget",
            {
                "schema_version": 1,
                "clock_started": None,
                "spent": dict.fromkeys(_RESOURCES, 0),
                "reservations": {},
                "settlements": {},
                "breaches": [],
                "compute_measurement": "summed elapsed seconds of owned local commands including cleanup",
                "external_billing_enforced": False,
                "gpu_isolation_enforced": False,
            },
        )
        self.validate()

    def validate(self):
        ledger = self.ledger
        if not isinstance(ledger, dict) or ledger.get("schema_version") != 1:
            raise StateError("Invalid persistent budget envelope")
        for field in ("spent", "reservations", "settlements"):
            if not isinstance(ledger.get(field), dict):
                raise StateError(f"Persistent budget requires {field} mapping")
        if set(ledger["spent"]) != set(_RESOURCES) or not isinstance(ledger.get("breaches"), list):
            raise StateError("Invalid persistent resource counters")
        for resource, value in ledger["spent"].items():
            _quantity(resource, value)
        seen = set()
        for run_id, reservation in ledger["reservations"].items():
            if (
                not isinstance(reservation, dict)
                or reservation.get("task_id") not in self.state["tasks"]
            ):
                raise StateError("Invalid persistent reservation task")
            if run_id in ledger["settlements"] or reservation["task_id"] in seen:
                raise StateError("Duplicate active or already settled reservation")
            seen.add(reservation["task_id"])
            amounts = reservation.get("amounts")
            if not isinstance(amounts, dict) or set(amounts) != set(_RESOURCES):
                raise StateError("Invalid persistent reservation amounts")
            for resource, value in amounts.items():
                _quantity(resource, value)
        reconstructed = {key: Decimal(0) for key in _RESOURCES}
        for receipt in ledger["settlements"].values():
            if not isinstance(receipt, dict) or set(receipt.get("charged", {})) != set(_RESOURCES):
                raise StateError("Invalid persistent settlement")
            for resource, value in receipt["charged"].items():
                reconstructed[resource] += _quantity(resource, value)
        if any(_json_number(reconstructed[key]) != ledger["spent"][key] for key in _RESOURCES):
            raise StateError("Persistent budget counters disagree with settlement history")

    def spent(self):
        # JSON floats are convenient for readers; use the preserved individual
        # charges for exact decimal sums rather than repeatedly rounding totals.
        return {
            key: sum(
                (
                    _quantity(key, item["charged"][key])
                    for item in self.ledger["settlements"].values()
                ),
                Decimal(0),
            )
            for key in _RESOURCES
        }

    def start_clock(self):
        if self.ledger["clock_started"] is None:
            self.ledger["clock_started"] = clock_anchor()

    def remaining_wall_seconds(self):
        anchor = self.ledger["clock_started"]
        elapsed = elapsed_since(anchor) if anchor is not None else 0
        return max(0, self.policy["max_campaign_wall_seconds"] - elapsed)

    def reserved(self):
        return {
            key: sum(
                (
                    _quantity(key, item["amounts"][key])
                    for item in self.ledger["reservations"].values()
                ),
                Decimal(0),
            )
            for key in _RESOURCES
        }

    def check(self):
        if self.ledger["breaches"]:
            raise BudgetExceeded("Persistent budget frozen after recorded overrun")
        if self.remaining_wall_seconds() <= 0:
            raise BudgetExceeded("Campaign wall-clock limit exhausted")
        reserved = self.reserved()
        spent = self.spent()
        for key in _RESOURCES:
            if spent[key] + reserved[key] > _quantity(key, self.policy[_LIMITS[key][0]]):
                raise BudgetExceeded(f"Persistent {key} budget exhausted")

    def check_task_allocation(self, task):
        self.check()
        if len(task["attempts"]) >= self.policy["max_attempts_per_task"]:
            raise BudgetExceeded(f"Attempt limit reached for {task['id']}")
        attempted = sum(bool(item["attempts"]) for item in self.state["tasks"].values())
        if not task["attempts"] and attempted >= self.policy["max_campaign_tasks"]:
            raise BudgetExceeded("Distinct-task limit exhausted")

    def reserve(self, run_id, task_id, attempt, compute_seconds, *, metadata):
        self.check()
        if run_id in self.ledger["reservations"] or run_id in self.ledger["settlements"]:
            raise StateError("Run identity has already been used")
        if any(item["task_id"] == task_id for item in self.ledger["reservations"].values()):
            raise BudgetExceeded(
                "Task has an unresolved local reservation; explicit recovery required"
            )
        if len(self.ledger["reservations"]) >= self.policy["max_concurrent_agents"]:
            raise BudgetExceeded("Local command concurrency exhausted")
        quantity = _quantity("compute_seconds", compute_seconds)
        used = self.spent()["compute_seconds"]
        if used + self.reserved()["compute_seconds"] + quantity > _quantity(
            "compute_seconds", self.policy["max_campaign_compute_seconds"]
        ):
            raise BudgetExceeded("Local compute reservation exceeds remaining campaign budget")
        if compute_seconds > self.remaining_wall_seconds():
            raise BudgetExceeded(
                "Command timeout and cleanup allowance exceed remaining campaign wall time"
            )
        self.ledger["reservations"][run_id] = {
            **copy.deepcopy(metadata),
            "task_id": task_id,
            "attempt": attempt,
            "amounts": {**dict.fromkeys(_RESOURCES, 0), "compute_seconds": _json_number(quantity)},
            "clock_reserved": clock_anchor(),
            "cancel_requested": None,
        }
        return self.ledger["reservations"][run_id]

    def settle(self, run_id, compute_seconds, *, basis="measured_local_elapsed"):
        reservation = self.ledger["reservations"].get(run_id)
        if reservation is None:
            raise StateError("Unknown or already settled persistent reservation")
        quantity = _quantity("compute_seconds", compute_seconds)
        charged = {**dict.fromkeys(_RESOURCES, 0), "compute_seconds": _json_number(quantity)}
        receipt = {
            "run_id": run_id,
            "task_id": reservation["task_id"],
            "attempt": reservation["attempt"],
            "charged": charged,
            "basis": basis,
        }
        del self.ledger["reservations"][run_id]
        self.ledger["settlements"][run_id] = receipt
        spent = self.spent()
        for resource, amount in charged.items():
            new_value = spent[resource]
            self.ledger["spent"][resource] = _json_number(new_value)
            if amount > reservation["amounts"][resource]:
                self.ledger["breaches"].append(f"{run_id}: {resource} exceeded reserved bound")
            if new_value > _quantity(resource, self.policy[_LIMITS[resource][0]]):
                self.ledger["breaches"].append(f"{run_id}: campaign {resource} cap exceeded")
        receipt["budget_frozen"] = bool(self.ledger["breaches"])
        return copy.deepcopy(receipt)

    def snapshot(self):
        return {
            **copy.deepcopy(self.ledger),
            "reserved": {key: _json_number(value) for key, value in self.reserved().items()},
            "remaining_wall_seconds": self.remaining_wall_seconds(),
        }

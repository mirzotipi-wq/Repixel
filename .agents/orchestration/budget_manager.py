"""Thread-safe in-process reservations for explicitly declared resource use.

This class does not measure provider usage, authenticate prices, pause an
external account, or enforce remote billing. An execution adapter must reserve
a defensible upper bound, impose that bound on the real operation, and settle
measured usage. Provider/GPU use defaults to a zero allowance. A snapshot is an
audit record, not a cross-process transaction or a persistence mechanism.
"""

from collections.abc import Mapping
from decimal import Decimal, InvalidOperation
import math
import threading
import time
import uuid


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

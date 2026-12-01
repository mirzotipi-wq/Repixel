"""Explicit, foreground local execution with durable reservations and evidence.

Only the owning dispatcher signals its child process group. Recovery never
signals a saved PID: it requires an unlocked run lease, a dead original owner,
no matching live direct child, and an explicit stopped-descendant attestation.
A local command does not constitute an independently spawned engineering agent.
"""

from contextlib import contextmanager
import fcntl
import hashlib
import itertools
import os
from pathlib import Path
import re
import signal
import stat
import threading
import uuid

from budget_manager import (
    PersistentBudget,
    bounded_override,
    campaign_policy,
    elapsed_since,
)
from dispatcher import CLEANUP_ALLOWANCE_SECONDS, run_command, validate_command
from state_store import StateError, StateStore


def process_identity(pid):
    """Observe Linux PID start time as well as boot identity; PID alone is unsafe."""
    try:
        tail = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
        return {
            "pid": pid,
            "start_ticks": int(tail[19]),
            "boot_id": Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
            "process_state": tail[0],
        }
    except (FileNotFoundError, ProcessLookupError):
        return None


def _matching_live_process(expected):
    if not isinstance(expected, dict):
        return False
    current = process_identity(expected["pid"])
    return bool(
        current
        and current["process_state"] not in {"Z", "X"}
        and all(current[key] == expected[key] for key in ("pid", "start_ticks", "boot_id"))
    )


@contextmanager
def _run_lease(store, run_id, *, create):
    if not re.fullmatch(r"[a-f0-9]{32}", run_id):
        raise StateError("Invalid local run identity")
    directory = store.directory / "local-runs"
    if create:
        directory.mkdir(parents=True, exist_ok=True)
    flags = os.O_RDWR | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK
    if create:
        flags |= os.O_CREAT | os.O_EXCL
    descriptor = os.open(directory / f"{run_id}.lock", flags, 0o600)
    try:
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            raise StateError("Local run lease must be a regular file")
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise StateError("Local runner still owns its lease; recovery refused") from error
        yield
    finally:
        os.close(descriptor)


@contextmanager
def _interruption_flag():
    requested = {"reason": None}
    previous = {}

    def request(signum, frame):
        requested["reason"] = f"signal_{signal.Signals(signum).name}"

    if threading.current_thread() is threading.main_thread():
        for signum in (signal.SIGINT, signal.SIGTERM):
            previous[signum] = signal.signal(signum, request)
    try:
        yield requested
    finally:
        for signum, handler in previous.items():
            signal.signal(signum, handler)


def _result_code(result):
    if result.get("cancelled"):
        return 130
    if result.get("timed_out"):
        return 124
    if (
        result.get("spawn_error")
        or result.get("control_error")
        or result.get("cleanup_incomplete")
        or result.get("settlement", {}).get("budget_frozen")
    ):
        return 125
    code = result.get("exit_code")
    return min(255, code if code >= 0 else 128 - code) if code is not None else 125


def run_local(
    store,
    task_id,
    argv,
    cwd,
    *,
    config_path=None,
    campaign_id=None,
    timeout_seconds=None,
    output_limit_bytes=None,
    max_parallel=None,
    max_attempts=None,
):
    """Reserve and run exactly one attempt; retry requires another explicit call."""
    from orchestrator import check_campaign, claim, event, get_task, now, promotion_blockers

    inspected = store.read()
    check_campaign(inspected, campaign_id)
    policy = campaign_policy(inspected, config_path)
    timeout = bounded_override(timeout_seconds, policy, "agent_timeout_seconds", minimum=0.001)
    output_limit = bounded_override(
        output_limit_bytes, policy, "max_command_output_bytes", minimum=0
    )
    parallel = bounded_override(max_parallel, policy, "max_concurrent_agents")
    attempts = bounded_override(max_attempts, policy, "max_attempts_per_task")
    argv, directory = validate_command(argv, cwd, timeout, output_limit)
    if sum(len(value.encode()) for value in argv) > 65536:
        raise StateError("Command argument vector exceeds 64 KiB evidence bound")
    run_id = uuid.uuid4().hex
    with _run_lease(store, run_id, create=True), _interruption_flag() as interruption:

        def reserve(state):
            check_campaign(state, campaign_id)
            active_policy = campaign_policy(state, config_path, persist=True)
            if active_policy != policy:
                raise StateError("Campaign policy changed while preparing local execution")
            if state["status"] != "running":
                raise StateError("Local commands require a running campaign")
            budget = PersistentBudget(state, policy)
            budget.start_clock()
            budget.check()
            task = get_task(state, task_id)
            if task["status"] == "running":
                attempt = task["attempts"][-1]
                if attempt.get("execution_started") or attempt.get("local_run_id"):
                    raise StateError("Attempt has already executed; report or explicitly retry it")
                if attempt["number"] > attempts or promotion_blockers(state, task):
                    raise StateError(
                        "Allocated attempt exceeds retry policy or has unaccepted dependencies"
                    )
                active = sum(
                    t["status"] in {"running", "awaiting_review"} for t in state["tasks"].values()
                )
                if active > parallel:
                    raise StateError("Allocated attempts exceed requested concurrency")
            else:
                attempt = claim(state, task, max_parallel=parallel, max_attempts=attempts)
            budget.reserve(
                run_id,
                task_id,
                attempt["number"],
                timeout + CLEANUP_ALLOWANCE_SECONDS,
                metadata={
                    "owner": process_identity(os.getpid()),
                    "process": None,
                    "argv": argv,
                    "cwd": str(directory),
                    "timeout_seconds": timeout,
                    "output_limit_bytes": output_limit,
                    "cleanup_allowance_seconds": CLEANUP_ALLOWANCE_SECONDS,
                    "log_directory": str(
                        store.directory.resolve() / "local-runs" / run_id / "logs"
                    ),
                    "reserved_at": now(),
                },
            )
            attempt.update(
                local_run_id=run_id,
                local_execution_active=True,
                local_process_started=False,
                status="local_reserved",
            )
            event(
                state,
                "local_command_reserved",
                task_id=task_id,
                run_id=run_id,
                attempt=attempt["number"],
            )
            return attempt["number"]

        _, attempt_number = store.transaction(reserve)
        # A slow or unavailable campaign lock requests cancellation, rather than
        # extending a command indefinitely while trying to read control state.
        control_store = StateStore(store.directory, lock_timeout=0.1)

        def cancellation():
            if interruption["reason"]:
                return interruption["reason"]
            state = control_store.read()
            reservation = state["local_execution_budget"]["reservations"].get(run_id)
            if reservation is None:
                return "reservation_missing"
            if reservation.get("cancel_requested"):
                return reservation["cancel_requested"]
            if state["status"] != "running":
                return f"campaign_{state['status']}"
            budget = PersistentBudget(state, policy)
            if budget.remaining_wall_seconds() <= CLEANUP_ALLOWANCE_SECONDS:
                return "campaign_wall_exhausted"
            if budget.ledger["breaches"]:
                return "campaign_budget_frozen"
            return None

        def started(pid):
            def record(state):
                reservation = state["local_execution_budget"]["reservations"][run_id]
                reservation["process"] = process_identity(pid)
                attempt = state["tasks"][task_id]["attempts"][attempt_number - 1]
                attempt.update(
                    started_at=now(),
                    execution_started=True,
                    local_process_started=True,
                    execution_evidence="owned_local_command",
                    status="running",
                )
                event(state, "local_command_started", task_id=task_id, run_id=run_id, pid=pid)

            # Ownership recording also has a bounded wait inside command timeout.
            control_store.transaction(record)

        result = run_command(
            argv,
            directory,
            timeout,
            output_limit,
            log_dir=store.directory.resolve() / "local-runs" / run_id / "logs",
            cancel_requested=cancellation,
            on_started=started,
        )
        result.update(run_id=run_id, task_id=task_id, attempt=attempt_number, executed_agents=0)

        def finish(state):
            reservation = state["local_execution_budget"]["reservations"].get(run_id)
            if reservation is None:
                raise StateError(
                    "Local reservation missing; refusing to overwrite execution history"
                )
            budget = PersistentBudget(state, policy)
            receipt = budget.settle(run_id, result["elapsed_seconds"])
            result["settlement"] = receipt
            result["campaign_control_request"] = reservation.get("cancel_requested")
            task = state["tasks"][task_id]
            attempt = task["attempts"][attempt_number - 1]
            interrupted = result["cancelled"] or state["status"] == "terminated"
            succeeded = _result_code(result) == 0 and not interrupted
            attempt.update(
                local_execution_active=False,
                command_result=result,
                local_process_started=result["execution_started"],
                finished_at=result["finished_at"],
                status="interrupted"
                if interrupted
                else ("command_succeeded" if succeeded else "command_failed"),
            )
            # Successful commands still hold their assignment for a real report.
            task["status"] = "blocked" if interrupted else ("running" if succeeded else "failed")
            event(
                state,
                "local_command_finished",
                task_id=task_id,
                run_id=run_id,
                exit_code=result["exit_code"],
                timed_out=result["timed_out"],
                cancelled=result["cancelled"],
                budget_frozen=receipt["budget_frozen"],
            )
            return result

        _, persisted = store.transaction(finish)
        return persisted, _result_code(persisted)


def request_local_cancellation(state, reason):
    """Persist cancellation requests so a quick pause/resume cannot erase them."""
    reservations = state.get("local_execution_budget", {}).get("reservations", {})
    for reservation in reservations.values():
        reservation["cancel_requested"] = reason
    return len(reservations)


def _recover_output(directory, limit):
    """Read only the bounded regular log left by this uniquely named run."""
    candidates = list(itertools.islice(directory.glob("repixel-run-*.log"), 2))
    if len(candidates) != 1:
        return {"output_path": None, "output": None, "output_recovery": "Log missing or ambiguous"}
    path = candidates[0]
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    try:
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            raise StateError("Recovery log must be a regular file")
        chunks, remaining = [], limit
        while remaining:
            chunk = os.read(descriptor, min(remaining, 65536))
            if not chunk:
                break
            chunks.append(chunk)
            remaining -= len(chunk)
        output = b"".join(chunks)
    finally:
        os.close(descriptor)
    return {
        "output_path": str(path),
        "output": output.decode("utf-8", errors="replace"),
        "output_sha256": hashlib.sha256(output).hexdigest(),
        "output_bytes_kept": len(output),
        "output_bytes_seen": None,
        "output_truncated": None,
        "output_is_partial": True,
        "output_recovery": "Retained prefix only; total emitted bytes and final outcome are unknown",
    }


def recover_local(store, task_id, *, confirm_stopped, reason, campaign_id=None):
    """Conservatively settle an orphan; never signal PIDs or infer successful work.

    Charge at least the reservation and the elapsed time until recovery. The
    latter covers a timeout supervisor lost to SIGKILL. An overrun is recorded
    and freezes future allocations. The stop attestation includes descendants
    that escaped the original process group; the adapter cannot verify those.
    """
    from orchestrator import check_campaign, event, get_task, now

    if confirm_stopped is not True or not isinstance(reason, str) or not reason.strip():
        raise StateError("Recovery requires --confirm-stopped and a nonempty --reason")
    state = store.read()
    check_campaign(state, campaign_id)
    task = get_task(state, task_id)
    if not task["attempts"]:
        raise StateError("Task has no local attempt to recover")
    run_id = task["attempts"][-1].get("local_run_id", "")
    with _run_lease(store, run_id, create=False):

        def recover(current):
            check_campaign(current, campaign_id)
            policy = campaign_policy(current, persist=True)
            budget = PersistentBudget(current, policy)
            reservation = budget.ledger["reservations"].get(run_id)
            if reservation is None or reservation["task_id"] != task_id:
                raise StateError("No unresolved local reservation for this task")
            if _matching_live_process(reservation.get("owner")):
                raise StateError("Original runner is still alive; recovery refused")
            if _matching_live_process(reservation.get("process")):
                raise StateError(
                    "Original command is still alive; stop it through its owner before recovery"
                )
            charge = max(
                reservation["amounts"]["compute_seconds"],
                elapsed_since(reservation["clock_reserved"]),
            )
            receipt = budget.settle(
                run_id, charge, basis="conservative_recovery_charge_not_measured_usage"
            )
            result = {
                "run_id": run_id,
                "task_id": task_id,
                "attempt": reservation["attempt"],
                "exit_code": None,
                "elapsed_seconds": None,
                "finished_at": None,
                "outcome": "unknown_after_runner_loss",
                "recovered_at": now(),
                "confirmed_stopped": True,
                "reason": reason,
                "settlement": receipt,
                "output_directory": reservation["log_directory"],
                "executed_agents": 0,
                **_recover_output(
                    store.directory.resolve() / "local-runs" / run_id / "logs",
                    reservation["output_limit_bytes"],
                ),
            }
            task = get_task(current, task_id)
            attempt = task["attempts"][reservation["attempt"] - 1]
            attempt.update(
                local_execution_active=False,
                status="interrupted",
                command_result=result,
                recovered_at=result["recovered_at"],
            )
            task["status"] = "blocked"
            event(
                current,
                "local_command_recovered",
                task_id=task_id,
                run_id=run_id,
                reason=reason,
                charge=charge,
            )
            return result

        _, result = store.transaction(recover)
    return result

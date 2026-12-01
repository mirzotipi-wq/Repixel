"""Bounded Linux subprocess execution with owned-process-group cancellation.

Argument vectors use shell=False. This is not a filesystem, network, GPU, or
billing sandbox. Descendants that escape the session can escape cleanup. Output
is drained continuously but only the requested byte bound is retained. A local
execution adapter must persist the returned evidence and account for cleanup.
"""

from datetime import datetime, timezone
import hashlib
import math
import os
from pathlib import Path
import selectors
import signal
import subprocess
import sys
import tempfile
import time


TERMINATION_GRACE_SECONDS = 0.1
KILL_WAIT_SECONDS = 1.0
REAP_WAIT_SECONDS = 0.2
# Reserved by the adapter in addition to the command timeout. Host scheduling
# can exceed a soft userspace deadline; actual overrun is preserved and freezes
# subsequent allocation instead of being clipped to this allowance.
CLEANUP_ALLOWANCE_SECONDS = 1.5


def _signal_group(process, sig):
    try:
        os.killpg(process.pid, sig)
        return True
    except ProcessLookupError:
        return False


def validate_command(argv, cwd, timeout_seconds, output_limit_bytes):
    if not sys.platform.startswith("linux"):
        raise RuntimeError("The dispatcher supports Linux only")
    if not isinstance(argv, (list, tuple)) or not argv:
        raise ValueError("argv must be a nonempty argument list, never a shell string")
    if any(not isinstance(arg, str) or "\x00" in arg for arg in argv) or not argv[0]:
        raise ValueError("argv must contain strings without NUL and a nonempty executable")
    if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, (int, float)):
        raise ValueError("timeout_seconds must be a finite positive number")
    if not math.isfinite(timeout_seconds) or timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be a finite positive number")
    if type(output_limit_bytes) is not int or not 0 <= output_limit_bytes <= 64 * 1024 * 1024:
        raise ValueError("output_limit_bytes must be an integer between 0 and 64 MiB")
    directory = Path(cwd).resolve(strict=True)
    if not directory.is_dir():
        raise ValueError("cwd must be an existing directory")
    return list(argv), directory


def _leader_exited_without_reaping(process):
    # Keep the leader's PID reserved until group cleanup, even after it exits.
    # Reaping it first could let an unrelated process reuse that process-group ID.
    return os.waitid(os.P_PID, process.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT) is not None


def run_command(
    argv,
    cwd,
    timeout_seconds,
    output_limit_bytes,
    *,
    log_dir=None,
    cancel_requested=None,
    on_started=None,
):
    """Run one command and return actual outcome, including interruption errors.

    ``cancel_requested()`` may return a reason; it is polled before launch and
    at most every 50 ms of the ordinary dispatch loop. It must itself be bounded.
    ``on_started(pid)`` records ownership before polling. Callback failure stops
    the owned command and is retained in ``control_error``. SIGTERM is followed
    by SIGKILL after 100 ms; the direct child has at most 1.2 s additional reap
    wait. Neither callback receives a process object or permission to reap it.
    """
    argv, directory = validate_command(argv, cwd, timeout_seconds, output_limit_bytes)
    logs = Path(log_dir) if log_dir is not None else Path(".agents/runs/logs")
    if not logs.is_absolute():
        logs = directory / logs
    logs.mkdir(parents=True, exist_ok=True)
    started_at = datetime.now(timezone.utc).isoformat()
    started = time.monotonic()
    deadline = started + timeout_seconds
    timed_out = False
    cancellation_reason = None
    control_error = None
    spawn_error = None
    termination_at = None
    hard_deadline = None
    killed = False
    group_cleanup_signal_sent = False
    output = bytearray()
    total_bytes = 0
    process = None
    selector = selectors.DefaultSelector()
    log = tempfile.NamedTemporaryFile(
        mode="wb",
        dir=logs,
        prefix="repixel-run-",
        suffix=".log",
        delete=False,
        buffering=0,
    )

    def cancellation():
        nonlocal control_error
        if cancel_requested is None:
            return None
        try:
            return cancel_requested()
        except Exception as error:
            control_error = f"{type(error).__name__}: {error}"
            return "control_callback_failed"

    try:
        cancellation_reason = cancellation()
        if not cancellation_reason:
            try:
                process = subprocess.Popen(
                    argv,
                    cwd=directory,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    shell=False,
                    start_new_session=True,
                    bufsize=0,
                )
            except OSError as error:
                spawn_error = f"{type(error).__name__}: {error}"
        if process is not None:
            os.set_blocking(process.stdout.fileno(), False)
            selector.register(process.stdout, selectors.EVENT_READ)
            if on_started is not None:
                try:
                    on_started(process.pid)
                except Exception as error:
                    control_error = f"{type(error).__name__}: {error}"
                    cancellation_reason = "start_record_failed"
            eof = False
            while True:
                current = time.monotonic()
                if _leader_exited_without_reaping(process) and eof:
                    break
                if termination_at is None:
                    cancellation_reason = cancellation_reason or cancellation()
                    if current >= deadline:
                        timed_out = True
                    if cancellation_reason or timed_out:
                        _signal_group(process, signal.SIGTERM)
                        termination_at = time.monotonic() + TERMINATION_GRACE_SECONDS
                        hard_deadline = termination_at + KILL_WAIT_SECONDS
                if termination_at is not None and not killed and current >= termination_at:
                    _signal_group(process, signal.SIGKILL)
                    killed = True
                if hard_deadline is not None and current >= hard_deadline:
                    break
                next_deadline = (
                    (hard_deadline if killed else termination_at)
                    if termination_at is not None
                    else deadline
                )
                for key, _ in selector.select(timeout=max(0, min(0.05, next_deadline - current))):
                    try:
                        chunk = os.read(key.fd, 65536)
                    except BlockingIOError:
                        continue
                    if not chunk:
                        selector.unregister(key.fileobj)
                        eof = True
                        continue
                    total_bytes += len(chunk)
                    kept = chunk[: max(0, output_limit_bytes - len(output))]
                    if kept:
                        log.write(kept)
                        output.extend(kept)
    except KeyboardInterrupt:
        cancellation_reason = "keyboard_interrupt"
    except Exception as error:
        control_error = f"{type(error).__name__}: {error}"
        cancellation_reason = "dispatcher_error"
    finally:
        if process is not None:
            # The unreaped leader anchors ownership of its process-group ID.
            # Ordinary silent background descendants are cleaned on success too.
            group_cleanup_signal_sent = _signal_group(process, signal.SIGKILL)
            try:
                process.wait(timeout=REAP_WAIT_SECONDS)
            except subprocess.TimeoutExpired:
                pass
            if process.stdout is not None:
                process.stdout.close()
        selector.close()
        log.flush()
        os.fsync(log.fileno())
        log.close()

    return {
        "argv": argv,
        "cwd": str(directory),
        "started_at": started_at,
        "finished_at": datetime.now(timezone.utc).isoformat(),
        "elapsed_seconds": time.monotonic() - started,
        "execution_started": process is not None,
        "pid": process.pid if process is not None else None,
        "exit_code": process.returncode if process is not None else None,
        "timed_out": timed_out,
        "cancelled": bool(cancellation_reason),
        "cancellation_reason": cancellation_reason,
        "spawn_error": spawn_error,
        "control_error": control_error,
        "cleanup_incomplete": process is not None and process.returncode is None,
        "process_group_cleanup_attempted": process is not None,
        "process_group_cleanup_signal_sent": group_cleanup_signal_sent,
        "descendant_reaping": "host_responsibility",
        "output": bytes(output).decode("utf-8", errors="replace"),
        "output_path": log.name,
        "output_sha256": hashlib.sha256(output).hexdigest(),
        "output_bytes_seen": total_bytes,
        "output_bytes_kept": len(output),
        "output_truncated": total_bytes > len(output),
    }

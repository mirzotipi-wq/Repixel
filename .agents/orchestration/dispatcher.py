"""Bounded Linux subprocess execution; no model-provider or agent adapter.

The combined output log is a private file under ``cwd/.agents/runs/logs`` by
default, retained for the caller to persist or remove. Only
``output_limit_bytes`` bytes are kept on disk/in memory;
excess output is drained and counted. Timeout termination targets the process
group, including ordinary descendants. A process that deliberately changes its
session can escape that group; this is not an OS sandbox or billing boundary.
"""

from datetime import datetime, timezone
import math
import os
from pathlib import Path
import selectors
import signal
import subprocess
import tempfile
import time


def _signal_group(process, sig):
    try:
        os.killpg(process.pid, sig)
        return True
    except ProcessLookupError:
        return False


def run_command(argv, cwd, timeout_seconds, output_limit_bytes, *, log_dir=None):
    """Run an explicit argument list with ``shell=False`` and bounded output.

    The JSON-compatible result includes the actual return code (possibly
    negative for a signal), measured duration, timeout state and output path.
    ``exit_code`` is null only if a process could not be reaped within bounded
    cleanup after SIGKILL; ``cleanup_incomplete`` then reports that limitation.
    Nonzero exit codes are returned, not converted into successes. Interrupts
    kill the process group and propagate to the human-controllable caller.
    Ordinary background descendants are killed even when their leader exits
    successfully and closes its output; only the direct child can be reaped by
    this process. Orphan zombie reaping is the host's responsibility.
    """
    if os.name != "posix":
        raise RuntimeError("the dispatcher requires Linux/POSIX process groups")
    if not isinstance(argv, (list, tuple)) or not argv:
        raise ValueError("argv must be a nonempty argument list, never a shell string")
    if any(not isinstance(arg, str) or "\x00" in arg for arg in argv) or not argv[0]:
        raise ValueError("argv must contain strings without NUL and a nonempty executable")
    if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, (int, float)):
        raise ValueError("timeout_seconds must be a finite positive number")
    if not math.isfinite(timeout_seconds) or timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be a finite positive number")
    if (
        isinstance(output_limit_bytes, bool)
        or not isinstance(output_limit_bytes, int)
        or not 0 <= output_limit_bytes <= 64 * 1024 * 1024
    ):
        raise ValueError("output_limit_bytes must be an integer between 0 and 64 MiB")
    directory = Path(cwd).resolve(strict=True)
    if not directory.is_dir():
        raise ValueError("cwd must be an existing directory")
    logs = Path(log_dir) if log_dir is not None else Path(".agents/runs/logs")
    if not logs.is_absolute():
        logs = directory / logs
    logs.mkdir(parents=True, exist_ok=True)

    started_at = datetime.now(timezone.utc).isoformat()
    started = time.monotonic()
    deadline = started + timeout_seconds
    timed_out = False
    termination_at = None
    hard_deadline = None
    killed = False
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
    )
    try:
        process = subprocess.Popen(
            list(argv),
            cwd=directory,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            shell=False,
            start_new_session=True,
            bufsize=0,
        )
        os.set_blocking(process.stdout.fileno(), False)
        selector.register(process.stdout, selectors.EVENT_READ)
        eof = False
        while True:
            now = time.monotonic()
            if process.poll() is not None and eof:
                break
            if not timed_out and now >= deadline:
                timed_out = True
                _signal_group(process, signal.SIGTERM)
                termination_at = now + 0.1
                hard_deadline = termination_at + 1.0
            if timed_out and not killed and now >= termination_at:
                _signal_group(process, signal.SIGKILL)
                killed = True
            if timed_out and now >= hard_deadline:
                break
            next_deadline = (
                (termination_at if not killed else hard_deadline) if timed_out else deadline
            )
            for key, _ in selector.select(timeout=max(0, min(0.05, next_deadline - now))):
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
        # A successful leader can leave silent descendants after closing output.
        # Always clean its process group; preserve the leader's actual exit code.
        group_cleanup_signal_sent = _signal_group(process, signal.SIGKILL)
        try:
            process.wait(timeout=0.2)
        except subprocess.TimeoutExpired:
            _signal_group(process, signal.SIGKILL)
    except BaseException:
        if process is not None:
            _signal_group(process, signal.SIGKILL)
            try:
                process.wait(timeout=0.2)
            except subprocess.TimeoutExpired:
                pass
        log.close()
        Path(log.name).unlink(missing_ok=True)
        raise
    finally:
        selector.close()
        if process is not None and process.stdout is not None:
            process.stdout.close()
        log.close()

    return {
        "argv": list(argv),
        "cwd": str(directory),
        "started_at": started_at,
        "finished_at": datetime.now(timezone.utc).isoformat(),
        "elapsed_seconds": time.monotonic() - started,
        "exit_code": process.poll(),
        "timed_out": timed_out,
        "cleanup_incomplete": process.poll() is None,
        "process_group_cleanup_attempted": True,
        "process_group_cleanup_signal_sent": group_cleanup_signal_sent,
        "descendant_reaping": "host_responsibility",
        "output": bytes(output).decode("utf-8", errors="replace"),
        "output_path": log.name,
        "output_bytes_seen": total_bytes,
        "output_bytes_kept": len(output),
        "output_truncated": total_bytes > len(output),
    }

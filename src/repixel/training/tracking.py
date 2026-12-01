"""Bounded, append-only local evidence for explicitly supplied training results.

This Linux standard-library tracker does not run training or authenticate a
caller's measurements. See experiments/README.md for its storage and trust
boundary. Every public mutation verifies the existing immutable hash chain.
"""

from __future__ import annotations

from collections.abc import Mapping
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import time
import uuid


MAX_RECORD_BYTES = 262_144
MAX_RUN_BYTES = 16_777_216
MAX_EVENTS = 4096
LOCK_TIMEOUT_SECONDS = 5.0
_SHA = re.compile(r"[0-9a-f]{64}\Z")
_RUN = re.compile(r"run-[0-9a-f]{32}\Z")
_TERMINAL = {"completed", "failed", "interrupted", "blocked"}
_SESSION = uuid.uuid4().hex
_CONFIG_FIELDS = {
    "device",
    "precision",
    "loss",
    "batch_size",
    "accumulation_steps",
    "max_steps",
    "max_wall_seconds",
}
_STEP_FIELDS = {"completed_steps", "loss", "samples", "accumulation_steps", "elapsed_seconds"}
_RESULT_FIELDS = {
    "status",
    "completed_steps",
    "steps_this_run",
    "stop_reason",
    "losses",
    "elapsed_seconds",
}
_RESULT_OPTIONAL = {
    "error_type",
    "error",
    "optimizer_state_uncertain",
    "checkpoint_hash",
    "metrics_with_domains_and_denominators",
}


class TrackingError(ValueError):
    """Invalid input, unsafe storage, corrupt evidence, or inconsistent progress."""


def _require(condition, message):
    if not condition:
        raise TrackingError(message)


def _text(value, name):
    _require(
        isinstance(value, str)
        and bool(value.strip())
        and value == value.strip()
        and not any(ord(c) < 32 for c in value),
        f"{name} must be nonempty text without control characters",
    )
    return value


def _integer(value, name, minimum=0):
    _require(
        type(value) is int and minimum <= value <= 2**63 - 1,
        f"{name} must be an integer >= {minimum} and <= 2**63-1",
    )
    return value


def _number(value, name):
    try:
        valid = type(value) in (int, float) and math.isfinite(value) and value >= 0
    except OverflowError:
        valid = False
    _require(valid, f"{name} must be a finite nonnegative number")
    return value


def _digest(value, name):
    _require(isinstance(value, str) and _SHA.fullmatch(value), f"{name} must be SHA256")
    return value


def _json(value):
    """Copy a bounded JSON tree; no NaN, implicit type conversion, or custom encoder."""
    count = 0

    def copy(item, depth=0):
        nonlocal count
        count += 1
        _require(count <= 32768 and depth <= 24, "JSON tree exceeds structural limits")
        if item is None or type(item) in (str, bool, int):
            return item
        if type(item) is float:
            _require(math.isfinite(item), "JSON numbers must be finite")
            return item
        if isinstance(item, Mapping):
            _require(all(type(k) is str for k in item), "JSON object keys must be strings")
            return {k: copy(v, depth + 1) for k, v in item.items()}
        if isinstance(item, list):
            return [copy(v, depth + 1) for v in item]
        raise TrackingError("expected JSON-compatible mappings, lists and scalar values")

    result = copy(value)
    _require(len(_encode(result)) <= MAX_RECORD_BYTES, "record exceeds byte limit")
    return result


def _encode(value):
    try:
        return json.dumps(
            value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
        ).encode("utf-8")
    except (ValueError, TypeError, UnicodeError, RecursionError) as error:
        raise TrackingError("invalid JSON record") from error


def _hash(value):
    return hashlib.sha256(_encode(value)).hexdigest()


def _configuration(config):
    _require(
        isinstance(config, dict) and set(config) == _CONFIG_FIELDS,
        "config must contain exactly the seven A026 engine fields",
    )
    _require(
        config["device"] == "cpu" and config["precision"] == "fp32" and config["loss"] == "mse",
        "only the CPU fp32 mse protocol is supported",
    )
    _integer(config["max_steps"], "max_steps")
    _integer(config["batch_size"], "batch_size", 1)
    _integer(config["accumulation_steps"], "accumulation_steps", 1)
    _number(config["max_wall_seconds"], "max_wall_seconds")


def _pairs(items):
    result = {}
    for key, value in items:
        _require(key not in result, "duplicate JSON object key")
        result[key] = value
    return result


def _path(value, *, run=False):
    try:
        path = Path(value)
    except (TypeError, ValueError) as error:
        raise TrackingError("storage path must be a local path") from error
    _require(".." not in path.parts and "\x00" not in str(path), "unsafe storage path")
    if run:
        _require(path.is_absolute() and _RUN.fullmatch(path.name), "invalid run_id")
    path = Path(os.path.abspath(path))
    return path


@contextmanager
def _directory(path, *, create=False):
    """Walk with directory descriptors, refusing symlinks in every component."""
    fd = os.open("/", os.O_RDONLY | os.O_DIRECTORY)
    try:
        for part in path.parts[1:]:
            if create:
                try:
                    os.mkdir(part, mode=0o700, dir_fd=fd)
                except FileExistsError:
                    pass
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = child
        yield fd
    except OSError as error:
        raise TrackingError(f"unsafe or unavailable local storage: {error.strerror}") from error
    finally:
        os.close(fd)


@contextmanager
def _locked(run_id):
    with _directory(_path(run_id, run=True)) as directory:
        lock = os.open(
            ".lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600, dir_fd=directory
        )
        try:
            info = os.fstat(lock)
            _require(
                stat.S_ISREG(info.st_mode) and info.st_nlink == 1,
                "lock must be a regular single-link file",
            )
            deadline = time.monotonic() + LOCK_TIMEOUT_SECONDS
            while True:
                try:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    _require(time.monotonic() < deadline, "run is busy; bounded lock wait expired")
                    time.sleep(0.01)
            yield directory
        finally:
            os.close(lock)


def _read(directory, name):
    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
    try:
        info = os.fstat(fd)
        _require(
            stat.S_ISREG(info.st_mode) and info.st_nlink == 1,
            "evidence must be a regular single-link file",
        )
        _require(0 < info.st_size <= MAX_RECORD_BYTES, "evidence file size exceeds limits")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            raw = stream.read(MAX_RECORD_BYTES + 1)
        _require(len(raw) <= MAX_RECORD_BYTES, "evidence file exceeds byte limit")
        try:
            envelope = json.loads(raw, object_pairs_hook=_pairs)
        except (ValueError, UnicodeError, RecursionError) as error:
            raise TrackingError("corrupt JSON evidence") from error
        envelope = _json(envelope)
        _require(
            isinstance(envelope, dict) and set(envelope) == {"payload", "sha256"},
            "invalid evidence envelope",
        )
        _require(envelope["sha256"] == _hash(envelope["payload"]), "evidence checksum mismatch")
        return envelope["payload"], envelope["sha256"], len(raw)
    finally:
        os.close(fd)


def _write(directory, name, payload):
    """Fsync a private temporary, then publish atomically without replacement."""
    digest = _hash(payload)
    raw = _encode({"payload": payload, "sha256": digest}) + b"\n"
    _require(len(raw) <= MAX_RECORD_BYTES, "record exceeds byte limit")
    temporary = ".pending-" + uuid.uuid4().hex
    fd = os.open(
        temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=directory
    )
    try:
        with os.fdopen(fd, "wb", closefd=False) as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(fd)
        os.link(temporary, name, src_dir_fd=directory, dst_dir_fd=directory, follow_symlinks=False)
    finally:
        os.close(fd)
        os.unlink(temporary, dir_fd=directory)
    os.fsync(directory)
    return digest


def _clock():
    try:
        boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    except OSError:
        boot = f"process-{os.getpid()}-{_SESSION}"
    return {
        "utc": datetime.now(timezone.utc).isoformat(),
        "monotonic_ns": time.monotonic_ns(),
        "process_cpu_ns": time.process_time_ns(),
        "clock_id": boot,
        "process_id": f"{os.getpid()}-{_SESSION}",
    }


def _provenance(value):
    p = _json(value)
    _require(isinstance(p, dict), "provenance must be a mapping")
    required = {
        "experiment_id",
        "protocol_id",
        "protocol_hash",
        "source_commit",
        "source_hashes",
        "manifest_hash",
        "license_register_sha256",
        "environment",
        "seed",
    }
    optional = {"parent_run_id", "parent_checkpoint_hash", "start_step"}
    _require(
        required <= p.keys() and not p.keys() - required - optional,
        "provenance fields do not match the documented contract",
    )
    for key in ("experiment_id", "protocol_id"):
        _text(p[key], key)
    _require(
        isinstance(p["source_commit"], str)
        and re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", p["source_commit"]),
        "source_commit must be a full lowercase Git commit identity",
    )
    for key in ("protocol_hash", "manifest_hash", "license_register_sha256"):
        _digest(p[key], key)
    _require(
        isinstance(p["source_hashes"], dict) and p["source_hashes"],
        "source_hashes must be a nonempty mapping",
    )
    for name, digest in p["source_hashes"].items():
        _text(name, "source name")
        _digest(digest, "source hash")
    _require(
        isinstance(p["environment"], dict) and p["environment"],
        "environment must be an explicit nonempty mapping",
    )
    _integer(p["seed"], "seed")
    if p.get("parent_run_id") is not None:
        _require("start_step" in p, "resume requires an explicit start_step")
    p.setdefault("start_step", 0)
    _integer(p["start_step"], "start_step")
    p.setdefault("parent_run_id", None)
    p.setdefault("parent_checkpoint_hash", None)
    _require(
        (p["parent_run_id"] is None) == (p["parent_checkpoint_hash"] is None),
        "resume needs both parent_run_id and parent_checkpoint_hash",
    )
    if p["parent_run_id"] is not None:
        p["parent_run_id"] = str(_path(p["parent_run_id"], run=True))
        _digest(p["parent_checkpoint_hash"], "parent_checkpoint_hash")
    else:
        _require(p["start_step"] == 0, "initial runs must start at zero")
    return p


def _metrics(value):
    _require(isinstance(value, list), "metrics must be a list")
    for metric in value:
        _require(
            isinstance(metric, dict)
            and {"name", "value", "domain", "denominator"} <= metric.keys(),
            "metrics require name, value, domain and denominator",
        )
        for key in ("name", "domain"):
            _text(metric[key], f"metric {key}")
        if metric["value"] is not None and metric["value"] != "infinity":
            try:
                finite = type(metric["value"]) in (int, float) and math.isfinite(metric["value"])
            except OverflowError:
                finite = False
            _require(
                finite,
                "metric value must be finite, null, or the string infinity",
            )
        if metric["denominator"] is not None:
            _number(metric["denominator"], "metric denominator")
        if metric["value"] is None or metric["denominator"] is None:
            _text(metric.get("missing_reason"), "metric missing_reason")


def _history(directory, run_id):
    names = []
    with os.scandir(directory) as entries:
        for entry in entries:
            names.append(entry.name)
            _require(len(names) <= MAX_EVENTS + 16, "run directory entry limit exceeded")
    metadata, root_hash, size = _read(directory, "run.json")
    _require(
        isinstance(metadata, dict)
        and set(metadata)
        == {
            "schema_version",
            "run_id",
            "created_at",
            "config",
            "config_sha256",
            "provenance",
            "lineage",
        },
        "invalid run metadata",
    )
    _require(
        type(metadata.get("schema_version")) is int
        and metadata["schema_version"] == 1
        and metadata.get("run_id") == run_id,
        "run identity or version mismatch",
    )
    _configuration(metadata["config"])
    _require(
        metadata.get("config_sha256") == _hash(metadata.get("config")),
        "configuration checksum mismatch",
    )
    p = _provenance(metadata.get("provenance"))
    _require(
        p == metadata["provenance"] and p["start_step"] <= metadata["config"]["max_steps"],
        "stored provenance is incomplete or inconsistent",
    )
    _require(
        metadata["lineage"]
        == {
            "run_id": run_id,
            "parent_run_id": p["parent_run_id"],
            "parent_checkpoint_hash": p["parent_checkpoint_hash"],
        },
        "stored lineage is inconsistent",
    )
    event_names = sorted(n for n in names if n.endswith(".json") and n != "run.json")
    _require(0 < len(event_names) <= MAX_EVENTS, "missing or excessive event history")
    _require(
        event_names == [f"{i:08d}.json" for i in range(len(event_names))],
        "event history has gaps or unexpected filenames",
    )
    _require(
        all(
            n in event_names or n in {"run.json", ".lock"} or n.startswith(".pending-")
            for n in names
        ),
        "unexpected run-directory entry",
    )
    events = []
    previous = root_hash
    for index, name in enumerate(event_names):
        event, digest, amount = _read(directory, name)
        size += amount
        _require(size <= MAX_RUN_BYTES, "run exceeds byte limit")
        _require(
            isinstance(event, dict) and isinstance(event.get("data"), dict), "invalid event payload"
        )
        _require(
            type(event.get("schema_version")) is int
            and event["schema_version"] == 1
            and type(event.get("sequence")) is int
            and event["sequence"] == index
            and event.get("event_id") == f"{Path(run_id).name}/{index:08d}"
            and event.get("run_id") == run_id
            and event.get("previous_sha256") == previous
            and event.get("metadata_sha256") == root_hash,
            "broken event hash chain or identity",
        )
        if index == 0:
            _require(
                event.get("status") == "planned" and event.get("data") == {},
                "history must begin with planned",
            )
        else:
            _validate_event(metadata, events, event.get("data"))
            _require(
                event.get("status") == event["data"].get("status", "running"),
                "stored event status mismatch",
            )
        expected_steps = event["data"].get("completed_steps", metadata["provenance"]["start_step"])
        _require(
            event.get("actual_steps") == expected_steps
            and event.get("steps_this_run")
            == expected_steps - metadata["provenance"]["start_step"],
            "stored event step counts mismatch",
        )
        _check_stored_clock(event, events)
        for key, value in {
            "experiment_id": p["experiment_id"],
            "protocol_id": p["protocol_id"],
            "protocol_hash": p["protocol_hash"],
            "source_commit": p["source_commit"],
            "source_hashes": p["source_hashes"],
            "config_sha256": metadata["config_sha256"],
            "manifest_sha256": p["manifest_hash"],
            "license_register_sha256": p["license_register_sha256"],
            "environment": p["environment"],
            "seed": p["seed"],
            "parent_run_id": p["parent_run_id"],
            "parent_checkpoint_hash": p["parent_checkpoint_hash"],
            "checkpoint_sha256": event["data"].get("checkpoint_hash"),
            "stop_reason": event["data"].get("stop_reason"),
            "metrics_with_domains_and_denominators": _event_metrics(event["data"]),
        }.items():
            _require(
                key in event and event[key] == value, f"stored event {key} disagrees with evidence"
            )
        events.append(event)
        previous = digest
    return metadata, events, root_hash, previous, size


def _check_stored_clock(event, events):
    clock = event.get("clock")
    _require(
        isinstance(clock, dict)
        and set(clock) == {"utc", "monotonic_ns", "process_cpu_ns", "clock_id", "process_id"},
        "invalid clock evidence",
    )
    for key in ("monotonic_ns", "process_cpu_ns"):
        _integer(clock[key], key)
    for key in ("utc", "clock_id", "process_id"):
        _text(clock[key], key)
    try:
        utc = datetime.fromisoformat(clock["utc"])
    except ValueError as error:
        raise TrackingError("invalid UTC timestamp") from error
    _require(
        utc.utcoffset() is not None
        and utc.utcoffset().total_seconds() == 0
        and event.get("recorded_at") == clock["utc"],
        "timestamps must be recorded in UTC",
    )
    if events and events[-1]["clock"]["clock_id"] == clock["clock_id"]:
        _require(
            clock["monotonic_ns"] >= events[-1]["clock"]["monotonic_ns"],
            "stored monotonic clock regressed",
        )
    first = next((e for e in events if e["status"] == "running"), None)
    began = first["clock"] if first else (clock if event["status"] == "running" else None)
    _require(
        event.get("started_at") == (began["utc"] if began else None),
        "stored start time is inconsistent",
    )
    _require(
        event.get("ended_at") == (clock["utc"] if event["status"] in _TERMINAL else None),
        "stored end time is inconsistent",
    )
    _require(isinstance(event.get("missing_measurements"), dict), "missing measurement reasons")
    for name, identity, field in (
        ("wall_seconds", "clock_id", "monotonic_ns"),
        ("process_cpu_seconds", "process_id", "process_cpu_ns"),
    ):
        expected = (
            (clock[field] - began[field]) / 1e9
            if began and began[identity] == clock[identity]
            else None
        )
        _require(name in event and event[name] == expected, f"stored {name} is inconsistent")
        if expected is None:
            _text(event.get("missing_measurements", {}).get(name), f"missing {name} reason")
        else:
            _number(expected, name)
    for name in ("peak_rss_bytes", "external_usage"):
        _require(name in event and event[name] is None, f"unmeasured {name} must stay null")
        _text(event.get("missing_measurements", {}).get(name), f"missing {name} reason")


def _event_metrics(data):
    metrics = list(data.get("metrics_with_domains_and_denominators", []))
    loss = data.get("loss")
    if loss is None and data.get("losses"):
        loss = data["losses"][-1]
    if loss is not None:
        metrics.append(
            {
                "name": "training_mse_pre_update",
                "value": loss,
                "step": data["completed_steps"],
                "domain": "unclipped linear RGB training tensor elements before the optimizer update",
                "denominator": None,
                "missing_reason": "A026 does not report the target element count; samples are not this denominator",
            }
        )
    return metrics


def _validate_event(metadata, events, data):
    _require(isinstance(data, dict), "event must be a mapping")
    previous = events[-1]
    status = data.get("status", "running")
    _require(isinstance(status, str), "status must be a string")
    _require(previous["status"] not in _TERMINAL, "a terminal run cannot be changed")
    start = metadata["provenance"]["start_step"]
    target = metadata["config"]["max_steps"]
    if data == {"status": "running"}:
        _require(previous["status"] == "planned", "running may be entered only once")
        return
    if status == "running":
        _require(previous["status"] == "running", "measurements require a running run")
        _require(
            set(data) in (_STEP_FIELDS, _STEP_FIELDS | {"status"}),
            "step event fields must match the engine callback",
        )
        step = _integer(data["completed_steps"], "completed_steps")
        _require(
            previous["actual_steps"] < step <= target, "steps must strictly advance within target"
        )
        _number(data["loss"], "loss")
        _integer(data["samples"], "samples", 1)
        _integer(data["accumulation_steps"], "accumulation_steps", 1)
    else:
        _require(status in _TERMINAL, "unsupported run status")
        _require(
            _RESULT_FIELDS <= data.keys() and not data.keys() - _RESULT_FIELDS - _RESULT_OPTIONAL,
            "terminal results must match the engine result contract",
        )
        _require(
            previous["status"] == "running" or status in {"blocked", "failed", "interrupted"},
            "completion requires a running run",
        )
        step = _integer(data["completed_steps"], "completed_steps")
        _integer(data["steps_this_run"], "steps_this_run")
        _require(
            previous["actual_steps"] <= step <= target and data["steps_this_run"] == step - start,
            "result step counts are inconsistent",
        )
        _require(
            isinstance(data["losses"], list) and len(data["losses"]) == step - start,
            "one finite loss is required for each actual optimizer update",
        )
        for loss in data["losses"]:
            _number(loss, "loss")
        _text(data["stop_reason"], "stop_reason")
        if previous["status"] == "planned":
            _require(
                step == start and data["elapsed_seconds"] == 0,
                "an unstarted run cannot claim optimizer updates or execution time",
            )
        if status == "completed":
            _require(
                step == target
                and data["stop_reason"] == "max_steps"
                and not data.get("optimizer_state_uncertain", False)
                and "error" not in data
                and "error_type" not in data,
                "completed requires the exact step target and max_steps reason",
            )
        for event in events:
            if "loss" in event["data"]:
                index = event["actual_steps"] - start - 1
                _require(
                    data["losses"][index] == event["data"]["loss"],
                    "terminal result contradicts an earlier immutable loss",
                )
        if "checkpoint_hash" in data:
            _digest(data["checkpoint_hash"], "checkpoint_hash")
        if "optimizer_state_uncertain" in data:
            _require(
                type(data["optimizer_state_uncertain"]) is bool,
                "optimizer_state_uncertain must be boolean",
            )
        if "metrics_with_domains_and_denominators" in data:
            _metrics(data["metrics_with_domains_and_denominators"])
    _number(data["elapsed_seconds"], "elapsed_seconds")
    prior_elapsed = previous["data"].get("elapsed_seconds", 0)
    _require(data["elapsed_seconds"] >= prior_elapsed, "engine elapsed time cannot decrease")


def _record(metadata, events, data, root_hash, previous_hash):
    now = _clock()
    status = "planned" if not events else data.get("status", "running")
    running = next((e for e in events if e["status"] == "running"), None)
    start_clock = running["clock"] if running else (now if status == "running" else None)
    reasons = {
        "peak_rss_bytes": "run-local peak RSS was not measured",
        "external_usage": "session tokens, outside compute and billing were not measured",
    }
    if "checkpoint_hash" not in data:
        reasons["checkpoint_sha256"] = "no checkpoint digest was supplied"
    wall = cpu = None
    if start_clock is None:
        reasons.update(
            wall_seconds="execution has not started",
            process_cpu_seconds="execution has not started",
        )
    else:
        if start_clock["clock_id"] == now["clock_id"]:
            wall = (now["monotonic_ns"] - start_clock["monotonic_ns"]) / 1e9
            _number(wall, "measured monotonic wall duration")
        else:
            reasons["wall_seconds"] = "monotonic clock identity changed; duration is unknown"
        if start_clock["process_id"] == now["process_id"]:
            cpu = (now["process_cpu_ns"] - start_clock["process_cpu_ns"]) / 1e9
            _number(cpu, "measured process CPU duration")
        else:
            reasons["process_cpu_seconds"] = (
                "writer process changed; whole-run CPU usage is unknown"
            )
    if events and events[-1]["clock"]["clock_id"] == now["clock_id"]:
        _require(
            now["monotonic_ns"] >= events[-1]["clock"]["monotonic_ns"], "monotonic clock regressed"
        )
    p = metadata["provenance"]
    step = data.get("completed_steps", p["start_step"])
    return {
        "schema_version": 1,
        "sequence": len(events),
        "event_id": f"{Path(metadata['run_id']).name}/{len(events):08d}",
        "run_id": metadata["run_id"],
        "status": status,
        "previous_sha256": previous_hash,
        "metadata_sha256": root_hash,
        "clock": now,
        "recorded_at": now["utc"],
        "started_at": start_clock["utc"] if start_clock else None,
        "ended_at": now["utc"] if status in _TERMINAL else None,
        "wall_seconds": wall,
        "process_cpu_seconds": cpu,
        "peak_rss_bytes": None,
        "external_usage": None,
        "missing_measurements": reasons,
        "actual_steps": step,
        "steps_this_run": step - p["start_step"],
        "experiment_id": p["experiment_id"],
        "protocol_id": p["protocol_id"],
        "protocol_hash": p["protocol_hash"],
        "source_commit": p["source_commit"],
        "source_hashes": p["source_hashes"],
        "config_sha256": metadata["config_sha256"],
        "manifest_sha256": p["manifest_hash"],
        "license_register_sha256": p["license_register_sha256"],
        "environment": p["environment"],
        "seed": p["seed"],
        "parent_run_id": p["parent_run_id"],
        "parent_checkpoint_hash": p["parent_checkpoint_hash"],
        "checkpoint_sha256": data.get("checkpoint_hash"),
        "metrics_with_domains_and_denominators": _event_metrics(data),
        "stop_reason": data.get("stop_reason"),
        "data": data,
    }


def start_run(config, provenance):
    """Create a planned run and return its absolute directory as persistent ID.

    ``tracking_dir`` is an optional local storage option removed before canonical
    configuration hashing. The other fields are exactly the seven A026 engine
    fields, with a nonnegative absolute ``max_steps``. No training is implied.
    """
    _require(isinstance(config, Mapping), "config must be a mapping")
    config = dict(config)
    root = _path(config.pop("tracking_dir", "experiments/runs"))
    config = _json(config)
    _configuration(config)
    p = _provenance(provenance)
    _require(p["start_step"] <= config["max_steps"], "start_step exceeds target")
    config_hash = _hash(config)
    if p["parent_run_id"] is not None:
        parent = read_run(p["parent_run_id"])
        prior, last = parent["metadata"], parent["events"][-1]
        _require(last["status"] in _TERMINAL, "resume requires a terminal parent run")
        _require(last["actual_steps"] == p["start_step"], "resume step disagrees with parent")
        _require(prior["config_sha256"] == config_hash, "resume configuration changed")
        for key in (
            "experiment_id",
            "protocol_id",
            "protocol_hash",
            "source_commit",
            "source_hashes",
            "manifest_hash",
            "license_register_sha256",
            "seed",
        ):
            _require(prior["provenance"][key] == p[key], f"resume {key} changed")
        _require(
            last["checkpoint_sha256"] == p["parent_checkpoint_hash"],
            "resume checkpoint differs from the parent's terminal checkpoint",
        )
    run_id = str(root / ("run-" + uuid.uuid4().hex))
    with _directory(root, create=True) as directory:
        os.mkdir(Path(run_id).name, mode=0o700, dir_fd=directory)
        os.fsync(directory)
    with _locked(run_id) as directory:
        metadata = {
            "schema_version": 1,
            "run_id": run_id,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "config": config,
            "config_sha256": config_hash,
            "provenance": p,
            "lineage": {
                "run_id": run_id,
                "parent_run_id": p["parent_run_id"],
                "parent_checkpoint_hash": p["parent_checkpoint_hash"],
            },
        }
        root_hash = _write(directory, "run.json", metadata)
        _write(directory, "00000000.json", _record(metadata, [], {}, root_hash, root_hash))
    return run_id


def append_event(run_id, event):
    """Append running, an A026 step callback, or a validated terminal result."""
    run_id = str(_path(run_id, run=True))
    data = _json(event)
    with _locked(run_id) as directory:
        metadata, events, root_hash, previous_hash, size = _history(directory, run_id)
        _require(len(events) < MAX_EVENTS, "event count limit reached")
        _validate_event(metadata, events, data)
        record = _record(metadata, events, data, root_hash, previous_hash)
        _require(
            size + len(_encode({"payload": record, "sha256": "0" * 64})) + 1 <= MAX_RUN_BYTES,
            "run byte limit reached",
        )
        _write(directory, f"{len(events):08d}.json", record)
        return record["event_id"]


def finish_run(run_id, result):
    """Append an engine terminal result; preserve final counts without a callback.

    A027's returned checksum can be supplied as ``checkpoint_hash``. Completion
    requires running state, the exact absolute target, max_steps stop reason,
    consistent per-invocation counts and losses, and agreement with prior events.
    """
    _require(
        isinstance(result, Mapping)
        and isinstance(result.get("status"), str)
        and result["status"] in _TERMINAL,
        "finish_run requires an explicit terminal result",
    )
    append_event(run_id, result)


def read_run(run_id):
    """Return verified detached copies of metadata/events under the writer lock."""
    run_id = str(_path(run_id, run=True))
    with _locked(run_id) as directory:
        metadata, events, _, _, _ = _history(directory, run_id)
        return {"metadata": metadata, "events": events}

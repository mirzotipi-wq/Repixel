"""Manifest-first acquisition of reviewed original local fixtures.

External dataset/weight acquisition is deliberately unavailable under the
accepted research contract. Validation never opens a file or network socket.
Acquisition is explicit, size/checksum bounded, and never extracts an archive.
"""

from collections.abc import Mapping
import hashlib
import os
from pathlib import Path, PurePosixPath
import re
import stat
import tarfile
import tempfile
from urllib.parse import unquote, urlsplit
import zipfile

MAX_ARTIFACT_BYTES = 64 * 1024 * 1024
MAX_EXPANDED_BYTES = 256 * 1024 * 1024
MAX_ARCHIVE_MEMBERS = 4096
_CHUNK_BYTES = 64 * 1024


class AcquisitionError(ValueError):
    """Invalid manifest, unavailable acquisition, or failed artifact integrity."""


def validate_acquisition(record):
    """Return normalized metadata without filesystem or network activity.

    ``source_uri`` is an absolute file URI or an HTTPS provenance URI. HTTPS
    records may be inspected but cannot be acquired. ``archive_format`` is
    ``none`` (default), ``zip``, or uncompressed ``tar``.
    """
    if not isinstance(record, Mapping):
        raise AcquisitionError("acquisition record must be a mapping")
    for field in (
        "artifact_id",
        "source_uri",
        "license_id",
        "attribution",
        "sha256",
        "split_id",
        "allowed_use_decision",
    ):
        if not isinstance(record.get(field), str) or not record[field].strip():
            raise AcquisitionError(f"nonempty {field} metadata is required")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", record["artifact_id"]):
        raise AcquisitionError("artifact_id must be a safe single filename")
    if not re.fullmatch(r"[A-Fa-f0-9]{64}", record["sha256"]):
        raise AcquisitionError("sha256 must contain 64 hexadecimal characters")
    size = record.get("byte_size")
    if type(size) is not int or not 0 <= size <= MAX_ARTIFACT_BYTES:
        raise AcquisitionError(f"byte_size must be an integer in [0, {MAX_ARTIFACT_BYTES}]")
    if record["allowed_use_decision"] not in {"blocked", "approved_original_synthetic"}:
        raise AcquisitionError("unknown allowed_use_decision")
    archive = record.get("archive_format", "none")
    if archive not in {"none", "zip", "tar"}:
        raise AcquisitionError("archive_format must be none, zip or uncompressed tar")
    try:
        uri = urlsplit(record["source_uri"])
    except ValueError as exc:
        raise AcquisitionError("invalid source_uri") from exc
    if uri.query or uri.fragment or "\x00" in record["source_uri"]:
        raise AcquisitionError("source_uri must not contain query, fragment or NUL")
    if uri.scheme == "file":
        source_path = unquote(uri.path)
        if uri.netloc not in {"", "localhost"} or not source_path.startswith("/"):
            raise AcquisitionError("file URI must identify an absolute local path")
        if "\x00" in source_path:
            raise AcquisitionError("source path contains NUL")
        source_kind = "local"
    elif uri.scheme == "https" and uri.hostname and not uri.username and not uri.password:
        source_path, source_kind = None, "external_blocked"
    else:
        raise AcquisitionError("source_uri must be a local file URI or HTTPS provenance URI")
    return {
        **record,
        "sha256": record["sha256"].lower(),
        "archive_format": archive,
        "source_kind": source_kind,
        "source_path": source_path,
    }


def _member_name(name, seen):
    if not name or "\\" in name or "\x00" in name or len(name.encode("utf-8")) > 4096:
        raise AcquisitionError("unsafe archive member name")
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts or ":" in name or path.as_posix() == ".":
        raise AcquisitionError(f"unsafe archive path: {name!r}")
    canonical = path.as_posix()
    if canonical in seen:
        raise AcquisitionError("duplicate normalized archive member")
    seen.add(canonical)


def _read_member(stream, expected):
    remaining = expected
    while remaining:
        data = stream.read(min(_CHUNK_BYTES, remaining))
        if not data:
            raise AcquisitionError("truncated archive member")
        remaining -= len(data)
    if stream.read(1):
        raise AcquisitionError("archive member exceeds declared size")


def _validate_archive(path, archive_format):
    """Inspect names, kinds, size bounds and member integrity; never extract."""
    if archive_format == "none":
        return
    seen, expanded = set(), 0
    try:
        if archive_format == "zip":
            with zipfile.ZipFile(path) as archive:
                members = archive.infolist()
                if len(members) > MAX_ARCHIVE_MEMBERS:
                    raise AcquisitionError("archive member count exceeds bound")
                for member in members:
                    _member_name(member.filename, seen)
                    kind = stat.S_IFMT(member.external_attr >> 16)
                    if kind not in {0, stat.S_IFREG, stat.S_IFDIR} or member.flag_bits & 1:
                        raise AcquisitionError(
                            "archive links, special files and encryption rejected"
                        )
                    expanded += member.file_size
                    if expanded > MAX_EXPANDED_BYTES:
                        raise AcquisitionError("archive expanded size exceeds bound")
                    if not member.is_dir():
                        with archive.open(member) as stream:
                            _read_member(stream, member.file_size)
        else:
            # Compression is unsupported here, bounding metadata parsing by
            # the already checked artifact size (including PAX/long headers).
            with tarfile.open(path, mode="r:") as archive:
                for count, member in enumerate(archive, 1):
                    if count > MAX_ARCHIVE_MEMBERS:
                        raise AcquisitionError("archive member count exceeds bound")
                    _member_name(member.name, seen)
                    if not (member.isfile() or member.isdir()):
                        raise AcquisitionError("archive links and special files rejected")
                    expanded += member.size
                    if expanded > MAX_EXPANDED_BYTES:
                        raise AcquisitionError("archive expanded size exceeds bound")
                    if member.isfile():
                        with archive.extractfile(member) as stream:
                            _read_member(stream, member.size)
    except (OSError, tarfile.TarError, zipfile.BadZipFile, NotImplementedError) as exc:
        raise AcquisitionError(f"invalid or unsupported archive: {exc}") from exc


def acquire(record, destination, *, opt_in=False):
    """Copy a verified original fixture to an explicitly selected new file.

    ``destination`` is a file path whose parent directory already exists.
    Existing files are never replaced. A temporary file is removed on failure;
    success publishes with an atomic no-clobber hard link on the same filesystem.
    All external records remain blocked, including when ``opt_in=True``.
    """
    manifest = validate_acquisition(record)
    if opt_in is not True:
        raise AcquisitionError("acquisition requires explicit opt_in=True")
    if manifest["allowed_use_decision"] != "approved_original_synthetic":
        raise AcquisitionError("artifact acquisition is blocked by its use decision")
    if manifest["source_kind"] != "local":
        raise AcquisitionError(
            "external acquisition is unavailable; asset-specific review required"
        )
    destination = Path(destination)
    if not destination.name or destination.is_symlink() or destination.exists():
        raise AcquisitionError("destination must be a new regular-file path")
    parent = destination.parent
    if not parent.is_dir() or parent.is_symlink():
        raise AcquisitionError("destination parent must be an existing nonsymlink directory")
    temporary = None
    source_fd = None
    try:
        source_fd = os.open(manifest["source_path"], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        source_stat = os.fstat(source_fd)
        if not stat.S_ISREG(source_stat.st_mode) or source_stat.st_size != manifest["byte_size"]:
            raise AcquisitionError("source must be a regular file with exact manifest byte_size")
        target_fd, temporary = tempfile.mkstemp(prefix=".repixel-acquire-", dir=parent)
        digest, copied = hashlib.sha256(), 0
        with os.fdopen(target_fd, "wb") as target:
            while True:
                chunk = os.read(source_fd, min(_CHUNK_BYTES, manifest["byte_size"] - copied + 1))
                if not chunk:
                    break
                copied += len(chunk)
                if copied > manifest["byte_size"]:
                    raise AcquisitionError("source grew beyond declared byte_size")
                digest.update(chunk)
                target.write(chunk)
            target.flush()
            os.fsync(target.fileno())
        if copied != manifest["byte_size"] or digest.hexdigest() != manifest["sha256"]:
            raise AcquisitionError("artifact checksum or byte_size mismatch")
        _validate_archive(temporary, manifest["archive_format"])
        os.link(temporary, destination, follow_symlinks=False)
        return destination
    except OSError as exc:
        raise AcquisitionError(f"local acquisition failed: {exc}") from exc
    finally:
        if source_fd is not None:
            os.close(source_fd)
        if temporary is not None:
            Path(temporary).unlink(missing_ok=True)

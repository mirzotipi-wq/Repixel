"""Original local fixtures exercise manifest and archive acquisition contracts."""

import hashlib
import io
from pathlib import Path
import stat
import tarfile
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from repixel.data.acquisition import AcquisitionError, acquire, validate_acquisition


class AcquisitionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "original.bin"
        self.source.write_bytes(b"RePixel original synthetic test fixture\n")
        self.destination = self.root / "acquired.bin"

    def record(self, source=None, **changes):
        source = source or self.source
        data = source.read_bytes()
        return {
            "artifact_id": "original-fixture-v1",
            "source_uri": source.as_uri(),
            "license_id": "Apache-2.0",
            "attribution": "Original RePixel test fixture",
            "sha256": hashlib.sha256(data).hexdigest(),
            "byte_size": len(data),
            "split_id": "train",
            "allowed_use_decision": "approved_original_synthetic",
            **changes,
        }

    def assert_rejected_without_output(self, record):
        with self.assertRaises(AcquisitionError):
            acquire(record, self.destination, opt_in=True)
        self.assertFalse(self.destination.exists())
        self.assertEqual(list(self.root.glob(".repixel-acquire-*")), [])

    def test_validation_is_pure_and_opt_in_has_no_io(self):
        record = self.record(source_uri="file:///definitely/absent/original.bin")
        with (
            patch("socket.create_connection", side_effect=AssertionError("network forbidden")),
            patch("urllib.request.urlopen", side_effect=AssertionError("network forbidden")),
            patch("os.open", side_effect=AssertionError("file I/O forbidden")),
        ):
            self.assertEqual(validate_acquisition(record)["source_kind"], "local")
            with self.assertRaisesRegex(AcquisitionError, "opt_in"):
                acquire(record, self.destination)

    def test_success_preserves_exact_bytes_and_source(self):
        self.assertEqual(acquire(self.record(), self.destination, opt_in=True), self.destination)
        self.assertEqual(self.destination.read_bytes(), self.source.read_bytes())
        self.assertEqual(list(self.root.glob(".repixel-acquire-*")), [])

    def test_missing_license_and_provenance_rejected(self):
        for field in (
            "license_id",
            "attribution",
            "source_uri",
            "sha256",
            "split_id",
            "artifact_id",
            "allowed_use_decision",
            "byte_size",
        ):
            with self.subTest(field=field):
                record = self.record()
                del record[field]
                self.assert_rejected_without_output(record)

    def test_checksum_and_size_mismatch_cleanup(self):
        self.assert_rejected_without_output(self.record(sha256="0" * 64))
        self.assert_rejected_without_output(self.record(byte_size=1))

    def test_record_types_and_size_bounds(self):
        for changes in (
            {"byte_size": True},
            {"byte_size": -1},
            {"byte_size": 2**40},
            {"sha256": "not-a-digest"},
            {"artifact_id": "../escape"},
            {"allowed_use_decision": "approved"},
            {"archive_format": "pickle"},
        ):
            with self.subTest(changes=changes):
                self.assert_rejected_without_output(self.record(**changes))

    def test_blocked_or_external_records_cannot_acquire(self):
        with patch("urllib.request.urlopen", side_effect=AssertionError("network forbidden")):
            self.assert_rejected_without_output(self.record(allowed_use_decision="blocked"))
            record = self.record(source_uri="https://example.invalid/fixture.bin")
            self.assertEqual(validate_acquisition(record)["source_kind"], "external_blocked")
            self.assert_rejected_without_output(record)

    def test_existing_destination_is_never_overwritten(self):
        self.destination.write_bytes(b"previous valid artifact")
        with self.assertRaises(AcquisitionError):
            acquire(self.record(), self.destination, opt_in=True)
        self.assertEqual(self.destination.read_bytes(), b"previous valid artifact")

    def test_source_symlink_and_special_file_are_rejected(self):
        link = self.root / "link.bin"
        link.symlink_to(self.source)
        self.assert_rejected_without_output(self.record(source_uri=link.as_uri()))
        import os

        fifo = self.root / "fifo"
        os.mkfifo(fifo)
        self.assert_rejected_without_output(self.record(source_uri=fifo.as_uri(), byte_size=0))

    def make_zip(self, name="images/fixture.bin", *, symlink=False):
        source = self.root / "fixture.zip"
        with zipfile.ZipFile(source, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            info = zipfile.ZipInfo(name)
            if symlink:
                info.create_system = 3
                info.external_attr = (stat.S_IFLNK | 0o777) << 16
            archive.writestr(info, b"original bytes")
        return source

    def test_valid_zip_is_validated_and_kept_unextracted(self):
        source = self.make_zip()
        acquire(self.record(source, archive_format="zip"), self.destination, opt_in=True)
        self.assertEqual(self.destination.read_bytes(), source.read_bytes())
        self.assertFalse((self.root / "images").exists())

    def test_zip_path_traversal_absolute_windows_and_links_rejected(self):
        for name in ("../outside", "/outside", "images/../../outside", "C:/outside", "x\\outside"):
            with self.subTest(name=name):
                self.assert_rejected_without_output(
                    self.record(self.make_zip(name), archive_format="zip")
                )
        self.assert_rejected_without_output(
            self.record(self.make_zip(symlink=True), archive_format="zip")
        )

    def test_archive_expansion_bound_rejected(self):
        source = self.make_zip()
        with patch("repixel.data.acquisition.MAX_EXPANDED_BYTES", 3):
            self.assert_rejected_without_output(self.record(source, archive_format="zip"))

    def test_tar_valid_and_unsafe_members(self):
        source = self.root / "fixture.tar"
        for name, kind in (
            ("images/fixture.bin", tarfile.REGTYPE),
            ("../outside", tarfile.REGTYPE),
            ("link", tarfile.SYMTYPE),
            ("device", tarfile.CHRTYPE),
        ):
            with self.subTest(name=name, kind=kind):
                with tarfile.open(source, "w") as archive:
                    info = tarfile.TarInfo(name)
                    info.type = kind
                    info.size = 3 if kind == tarfile.REGTYPE else 0
                    archive.addfile(info, io.BytesIO(b"abc") if info.size else None)
                record = self.record(source, archive_format="tar")
                if name == "images/fixture.bin":
                    acquire(record, self.destination, opt_in=True)
                    self.destination.unlink()
                else:
                    self.assert_rejected_without_output(record)

    def test_corrupt_archives_rejected_after_matching_outer_checksum(self):
        for archive in ("zip", "tar"):
            with self.subTest(archive=archive):
                self.assert_rejected_without_output(self.record(archive_format=archive))

    def test_empty_artifact_and_uppercase_digest(self):
        self.source.write_bytes(b"")
        record = self.record()
        record["sha256"] = record["sha256"].upper()
        acquire(record, self.destination, opt_in=True)
        self.assertEqual(self.destination.read_bytes(), b"")


if __name__ == "__main__":
    unittest.main()

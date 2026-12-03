"""Conformance for the host adapter for read-only physical floppy dumps."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from storage.backend.block_media import BlockMedia, ErrorCode, MediaError
from storage.backend.file_physical_floppy import FilePhysicalFloppy


class FilePhysicalFloppyTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.dump = self.root / "dump.img"
        self.data = b"a" * 512 + b"b" * 512
        self.dump.write_bytes(self.data)
        self.adapter = FilePhysicalFloppy()
        self.device: BlockMedia = self.adapter
        self.token = self.adapter.select_image(self.dump).generation

    def assert_code(self, code, operation, *args):
        with self.assertRaises(MediaError) as caught:
            operation(*args)
        self.assertIs(caught.exception.code, code)

    def test_read_only_snapshot_and_eject(self):
        self.assertEqual(self.device.capabilities.variant, "physical_floppy")
        self.assertEqual(self.device.capabilities.block_size, 512)
        self.assertFalse(self.device.capabilities.supports_write)
        self.assertFalse(self.device.capabilities.persistent)
        self.assertFalse(self.device.media().writable)
        self.assertEqual(self.device.media().block_count, 2)
        self.assertEqual(self.device.read(self.token, 1, 1), b"b" * 512)
        self.assert_code(ErrorCode.READ_ONLY, self.device.write, self.token, 0, b"x" * 512)
        self.device.flush(self.token)
        self.assertEqual(self.dump.read_bytes(), self.data)
        self.assertEqual(self.device.read(self.token, 0, 2), self.data)
        self.adapter.eject(self.token)
        self.assert_code(ErrorCode.NO_MEDIA, self.device.read, self.token, 0, 1)

    def test_failed_selection_preserves_current_snapshot(self):
        malformed = self.root / "malformed.img"
        malformed.write_bytes(b"x")
        self.assert_code(ErrorCode.INVALID_ARGUMENT, self.adapter.select_image, malformed)
        self.assert_code(ErrorCode.IO_ERROR, self.adapter.select_image, self.root / "missing.img")
        self.assertEqual(self.device.media().generation, self.token)
        self.assertEqual(self.device.read(self.token, 0, 2), self.data)
        self.dump.write_bytes(b"x" * 512)
        self.assertEqual(self.device.read(self.token, 0, 2), self.data)
        replacement = self.adapter.select_image(self.dump)
        self.assertGreater(replacement.generation, self.token)
        self.assert_code(ErrorCode.MEDIA_CHANGED, self.adapter.eject, self.token)
        self.assertEqual(self.device.read(replacement.generation, 0, 1), b"x" * 512)

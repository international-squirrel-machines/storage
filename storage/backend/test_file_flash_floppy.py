"""Conformance checks for file-backed flash-floppy images."""

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from storage.backend.block_media import BlockMedia, ErrorCode, MediaError
from storage.backend.file_flash_floppy import FileFlashFloppy


class FileFlashFloppyTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)
        self.image = self.directory / "floppy.img"
        self.first = b"a" * 512
        self.second = b"b" * 512
        self.updated = b"x" * 512
        self.original = self.first + self.second
        self.image.write_bytes(self.original)
        self.adapter = FileFlashFloppy()
        self.device: BlockMedia = self.adapter
        self.token = self.adapter.select_image(self.image).generation

    def assert_code(self, code, operation, *args):
        with self.assertRaises(MediaError) as caught:
            operation(*args)
        self.assertIs(caught.exception.code, code)

    def test_flush_persists_whole_blocks_on_reopen(self):
        self.assertTrue(self.device.capabilities.persistent)
        self.device.write(self.token, 1, self.updated)
        self.assertEqual(self.device.read(self.token, 0, 2), self.first + self.updated)
        self.assertEqual(self.image.read_bytes(), self.original)
        self.device.flush(self.token)
        self.adapter.eject(self.token)
        self.assertIsNone(self.device.media())
        fresh = FileFlashFloppy()
        token = fresh.select_image(self.image).generation
        self.assertEqual(fresh.read(token, 0, 2), self.first + self.updated)

    def test_failed_selection_preserves_media_and_dirty_selection_is_rejected(self):
        malformed = self.directory / "malformed.img"
        malformed.write_bytes(b"partial")
        self.assert_code(ErrorCode.INVALID_ARGUMENT, self.adapter.select_image, malformed)
        self.assert_code(ErrorCode.IO_ERROR, self.adapter.select_image, self.directory / "missing.img")
        with patch("storage.backend.image_file._open_image", side_effect=OSError("injected open failure")):
            self.assert_code(ErrorCode.IO_ERROR, self.adapter.select_image, self.image)
        self.assertEqual(self.device.media().generation, self.token)
        self.assertEqual(self.device.read(self.token, 0, 2), self.original)
        self.device.write(self.token, 0, self.updated)
        self.assert_code(ErrorCode.DIRTY_MEDIA, self.adapter.select_image, self.image)
        self.assert_code(ErrorCode.DIRTY_MEDIA, self.adapter.select_image, malformed)
        self.assert_code(ErrorCode.DIRTY_MEDIA, self.adapter.eject, self.token)
        self.assertEqual(self.device.media().generation, self.token)
        self.assertEqual(self.device.read(self.token, 0, 2), self.updated + self.second)
        self.device.flush(self.token)
        replacement = self.adapter.select_image(self.image)
        self.assertGreater(replacement.generation, self.token)
        self.assert_code(ErrorCode.MEDIA_CHANGED, self.device.read, self.token, 0, 1)
        self.assertEqual(self.device.read(replacement.generation, 0, 2), self.updated + self.second)

    def test_failed_commit_is_retryable(self):
        module = "storage.backend.file_flash_floppy.os"
        for operation in ("fsync", "replace"):
            with self.subTest(operation=operation):
                self.device.write(self.token, 0, self.updated)
                with patch(f"{module}.{operation}", side_effect=OSError("injected commit failure")):
                    self.assert_code(ErrorCode.IO_ERROR, self.device.flush, self.token)
                self.assertEqual(self.image.read_bytes(), self.original)
                self.assertEqual(list(self.directory.iterdir()), [self.image])
                self.assertEqual(self.device.media().generation, self.token)
                self.assertEqual(self.device.read(self.token, 0, 2), self.updated + self.second)
        self.device.flush(self.token)
        self.assertEqual(self.image.read_bytes(), self.updated + self.second)

    def test_write_protected_image_is_unchanged(self):
        media = self.adapter.select_image(self.image, write_protected=True)
        self.assertFalse(media.writable)
        self.assert_code(ErrorCode.READ_ONLY, self.device.write, media.generation, 0, self.updated)
        with patch("storage.backend.file_flash_floppy.os.replace") as replace:
            self.device.flush(media.generation)
        replace.assert_not_called()
        self.assertEqual(self.device.read(media.generation, 0, 2), self.original)
        self.assertEqual(self.image.read_bytes(), self.original)

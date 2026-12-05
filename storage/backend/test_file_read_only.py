"""Host conformance for read-only optical and ROM file images."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from storage.backend.block_media import BlockMedia, ErrorCode, MediaError
from storage.backend.file_read_only import FileOpticalMedia, FileRomCartridge


class ReadOnlyFileTests(unittest.TestCase):
    def assert_code(self, code, operation, *args):
        with self.assertRaises(MediaError) as caught:
            operation(*args)
        self.assertIs(caught.exception.code, code)

    def test_geometry_write_protection_and_snapshot(self):
        for adapter, size, variant in (
            (FileOpticalMedia(), 2048, "optical"),
            (FileRomCartridge(), 512, "rom_cartridge"),
            (FileRomCartridge(256), 256, "rom_cartridge"),
        ):
            with self.subTest(variant=variant, size=size), TemporaryDirectory() as directory:
                path = Path(directory) / "media.img"
                original = b"a" * size + b"b" * size
                replacement = b"c" * size
                path.write_bytes(original)
                device: BlockMedia = adapter
                caps = device.capabilities
                self.assertEqual((caps.variant, caps.block_size), (variant, size))
                self.assertFalse(caps.supports_write)
                self.assertFalse(caps.persistent)
                self.assertIsNone(device.media())

                media = adapter.select_image(path)
                token = media.generation
                self.assertEqual(media.block_count, 2)
                self.assertFalse(media.writable)
                self.assertEqual(device.read(token, 1, 1), b"b" * size)
                self.assert_code(ErrorCode.READ_ONLY, device.write, token, 0, replacement)
                device.flush(token)
                self.assertEqual(device.read(token, 0, 2), original)
                self.assertEqual(path.read_bytes(), original)

                path.write_bytes(replacement)
                self.assertEqual(device.read(token, 0, 2), original)
                current = adapter.select_image(path)
                self.assertGreater(current.generation, token)
                self.assert_code(ErrorCode.MEDIA_CHANGED, device.read, token, 0, 1)
                self.assert_code(ErrorCode.MEDIA_CHANGED, device.write, token, 0, replacement)
                self.assert_code(ErrorCode.MEDIA_CHANGED, device.flush, token)
                self.assert_code(ErrorCode.MEDIA_CHANGED, adapter.eject, token)
                self.assertEqual(device.read(current.generation, 0, 1), replacement)
                adapter.eject(current.generation)
                self.assertIsNone(device.media())
                self.assert_code(ErrorCode.NO_MEDIA, device.read, current.generation, 0, 1)

    def test_failed_selection_preserves_mounted_data(self):
        for adapter in (FileOpticalMedia(), FileRomCartridge(256)):
            with self.subTest(variant=adapter.capabilities.variant), TemporaryDirectory() as directory:
                root = Path(directory)
                size = adapter.capabilities.block_size
                original = b"a" * size + b"b" * size
                path = root / "media.img"
                path.write_bytes(original)
                media = adapter.select_image(path)
                malformed = root / "malformed.img"
                malformed.write_bytes(b"a" * (size + 1))
                empty = root / "empty.img"
                empty.touch()
                for failed, code in (
                    (malformed, ErrorCode.INVALID_ARGUMENT),
                    (empty, ErrorCode.INVALID_ARGUMENT),
                    (root, ErrorCode.INVALID_ARGUMENT),
                    (root / "absent.img", ErrorCode.IO_ERROR),
                ):
                    self.assert_code(code, adapter.select_image, failed)
                    self.assertEqual(adapter.media(), media)
                    self.assertEqual(adapter.read(media.generation, 0, 2), original)
                with patch("storage.backend.image_file._open_image", side_effect=OSError("injected open error")):
                    self.assert_code(ErrorCode.IO_ERROR, adapter.select_image, path)
                self.assertEqual(adapter.media(), media)
                self.assertEqual(adapter.read(media.generation, 0, 2), original)

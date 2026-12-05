from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from storage.backend.block_media import ErrorCode, MediaError
from storage.backend.file_flash_floppy import FileFlashFloppy
from storage.backend.image_file import load_block_image


class ImageFileTests(unittest.TestCase):
    def test_capacity_limit_keeps_current_mount(self):
        with TemporaryDirectory() as directory:
            image = Path(directory) / "disk.img"
            image.write_bytes(b"a" * 512)
            self.assertEqual(load_block_image(image, 512, max_bytes=512)[1], b"a" * 512)
            device = FileFlashFloppy()
            current = device.select_image(image)
            replacement = Path(directory) / "replacement.img"
            replacement.write_bytes(b"b" * 1024)
            with patch("storage.backend.file_flash_floppy.load_block_image",
                       side_effect=lambda path, size: load_block_image(path, size, max_bytes=512)):
                with self.assertRaises(MediaError) as error:
                    device.select_image(replacement)
            self.assertEqual(error.exception.code, ErrorCode.INVALID_ARGUMENT)
            self.assertEqual(device.media(), current)
            self.assertEqual(device.read(current.generation, 0, 1), b"a" * 512)

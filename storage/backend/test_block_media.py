"""Conformance cases for the four host-reference block-media adapters."""

import unittest

from storage.backend.block_media import (
    BlockMedia, ErrorCode, FlashFloppy, MediaError, OpticalMedia, PhysicalFloppy, RomCartridge,
)


class BlockMediaConformance(unittest.TestCase):
    adapters = (OpticalMedia, RomCartridge, PhysicalFloppy, FlashFloppy)

    def assert_code(self, code, operation, *args):
        with self.assertRaises(MediaError) as caught:
            operation(*args)
        self.assertIs(caught.exception.code, code)

    def test_lifecycle_and_geometry(self):
        for factory, expected in zip(
            self.adapters, (("optical", 2048), ("rom_cartridge", 512),
                            ("physical_floppy", 512), ("flash_floppy", 512)), strict=True
        ):
            with self.subTest(adapter=factory.__name__):
                adapter = factory()
                device: BlockMedia = adapter
                caps = device.capabilities
                self.assertEqual((caps.variant, caps.block_size), expected)
                self.assertFalse(caps.persistent)
                self.assertIsNone(device.media())
                self.assert_code(ErrorCode.NO_MEDIA, device.read, 1, 0, 1)
                self.assert_code(ErrorCode.NO_MEDIA, device.flush, 1)
                self.assert_code(ErrorCode.INVALID_ARGUMENT, adapter.mount, b"")
                self.assert_code(ErrorCode.INVALID_ARGUMENT, adapter.mount, b"partial")
                first = b"a" * caps.block_size
                second = b"b" * caps.block_size
                media = adapter.mount(first + second)
                token = media.generation
                self.assertEqual(device.media(), media)
                self.assertEqual(media.block_count, 2)
                self.assert_code(ErrorCode.MEDIA_PRESENT, adapter.mount, first)
                self.assertEqual(device.media(), media)
                self.assertEqual(device.read(token, 0, 2), first + second)
                self.assertEqual(device.read(token, 1, 1), second)
                self.assert_code(ErrorCode.OUT_OF_RANGE, device.read, token, 1, 2)
                for bad in (True, -1, 1.5, '1'):
                    self.assert_code(ErrorCode.INVALID_ARGUMENT, device.read, bad, 0, 1)
                    self.assert_code(ErrorCode.INVALID_ARGUMENT, device.read, token, bad, 1)
                    self.assert_code(ErrorCode.INVALID_ARGUMENT, device.read, token, 0, bad)
                self.assert_code(ErrorCode.INVALID_ARGUMENT, device.read, 0, 0, 1)
                self.assert_code(ErrorCode.INVALID_ARGUMENT, device.read, token, 0, 0)
                adapter.unmount(token)
                self.assertIsNone(adapter.media())
                self.assert_code(ErrorCode.NO_MEDIA, device.read, token, 0, 1)
                replacement = adapter.mount(second)
                self.assertGreater(replacement.generation, token)
                self.assert_code(ErrorCode.MEDIA_CHANGED, device.read, token, 0, 1)
                self.assert_code(ErrorCode.MEDIA_CHANGED, device.write, token, 0, first)
                self.assert_code(ErrorCode.MEDIA_CHANGED, device.flush, token)
                self.assert_code(ErrorCode.MEDIA_CHANGED, adapter.unmount, token)
                self.assertEqual(device.read(replacement.generation, 0, 1), second)

    def test_intrinsically_read_only_variants(self):
        for adapter in (OpticalMedia(), RomCartridge(256)):
            with self.subTest(adapter=adapter.capabilities.variant):
                device: BlockMedia = adapter
                block = bytes(device.capabilities.block_size)
                second = b'b' * device.capabilities.block_size
                media = adapter.mount(block + second)
                self.assertEqual(device.read(media.generation, 1, 1), second)
                self.assertFalse(adapter.capabilities.supports_write)
                self.assertFalse(media.writable)
                self.assert_code(ErrorCode.READ_ONLY, device.write, media.generation, 0, second)
                device.flush(media.generation)
                self.assertEqual(device.read(media.generation, 0, 2), block + second)

    def test_floppy_writes_and_protection(self):
        for factory in (PhysicalFloppy, FlashFloppy):
            with self.subTest(adapter=factory.__name__):
                adapter = factory()
                device: BlockMedia = adapter
                size = device.capabilities.block_size
                initial = b"a" * size
                updated = b"b" * size
                self.assertTrue(adapter.capabilities.supports_write)
                media = adapter.mount(initial * 2)
                self.assertTrue(media.writable)
                device.write(media.generation, 0, initial + updated)
                expected = initial + updated
                device.flush(media.generation)
                for payload in (b"", b"x", bytearray(updated)):
                    self.assert_code(ErrorCode.INVALID_ARGUMENT, device.write, media.generation, 0, payload)
                    self.assertEqual(device.read(media.generation, 0, 2), expected)
                self.assert_code(ErrorCode.OUT_OF_RANGE, device.write, media.generation, 1, updated * 2)
                self.assertEqual(device.read(media.generation, 0, 2), expected)
                image = adapter.unmount(media.generation)
                self.assertEqual(image, expected)
                protected = adapter.mount(image, write_protected=True)
                self.assertFalse(protected.writable)
                self.assert_code(ErrorCode.READ_ONLY, device.write, protected.generation, 0, updated)
                self.assertEqual(device.read(protected.generation, 0, 2), image)


if __name__ == "__main__":
    unittest.main()

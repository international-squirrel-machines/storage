"""Conformance cases for the four host-reference block-media adapters."""

import unittest

from block_media import ErrorCode, FlashFloppy, MediaError, OpticalMedia, PhysicalFloppy, RomCartridge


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
                caps = adapter.capabilities
                self.assertEqual((caps.variant, caps.block_size), expected)
                self.assertFalse(caps.persistent)
                self.assertIsNone(adapter.media())
                self.assert_code(ErrorCode.NO_MEDIA, adapter.read, 1, 0, 1)
                self.assert_code(ErrorCode.NO_MEDIA, adapter.flush, 1)
                self.assert_code(ErrorCode.INVALID_ARGUMENT, adapter.mount, b"")
                self.assert_code(ErrorCode.INVALID_ARGUMENT, adapter.mount, b"partial")
                first = b"a" * caps.block_size
                second = b"b" * caps.block_size
                media = adapter.mount(first + second)
                token = media.generation
                self.assertEqual(adapter.media(), media)
                self.assertEqual(media.block_count, 2)
                self.assert_code(ErrorCode.MEDIA_PRESENT, adapter.mount, first)
                self.assertEqual(adapter.read(token, 0, 2), first + second)
                self.assertEqual(adapter.read(token, 1, 1), second)
                self.assert_code(ErrorCode.OUT_OF_RANGE, adapter.read, token, 1, 2)
                self.assert_code(ErrorCode.INVALID_ARGUMENT, adapter.read, token, 0, 0)
                self.assert_code(ErrorCode.INVALID_ARGUMENT, adapter.read, token, True, 1)
                self.assertEqual(adapter.unmount(token), first + second)
                self.assertIsNone(adapter.media())
                self.assert_code(ErrorCode.NO_MEDIA, adapter.read, token, 0, 1)
                replacement = adapter.mount(second)
                self.assertGreater(replacement.generation, token)
                self.assert_code(ErrorCode.MEDIA_CHANGED, adapter.read, token, 0, 1)
                self.assert_code(ErrorCode.MEDIA_CHANGED, adapter.write, token, 0, first)
                self.assert_code(ErrorCode.MEDIA_CHANGED, adapter.flush, token)
                self.assert_code(ErrorCode.MEDIA_CHANGED, adapter.unmount, token)
                self.assertEqual(adapter.read(replacement.generation, 0, 1), second)

    def test_intrinsically_read_only_variants(self):
        for adapter in (OpticalMedia(), RomCartridge(256)):
            with self.subTest(adapter=adapter.capabilities.variant):
                block = bytes(adapter.capabilities.block_size)
                media = adapter.mount(block)
                self.assertFalse(adapter.capabilities.supports_write)
                self.assertFalse(media.writable)
                self.assert_code(ErrorCode.READ_ONLY, adapter.write, media.generation, 0, block)
                adapter.flush(media.generation)
                self.assertEqual(adapter.unmount(media.generation), block)

    def test_floppy_writes_and_protection(self):
        for factory in (PhysicalFloppy, FlashFloppy):
            with self.subTest(adapter=factory.__name__):
                adapter = factory()
                size = adapter.capabilities.block_size
                initial = b"a" * size
                updated = b"b" * size
                self.assertTrue(adapter.capabilities.supports_write)
                media = adapter.mount(initial * 2)
                self.assertTrue(media.writable)
                adapter.write(media.generation, 1, updated)
                adapter.flush(media.generation)
                self.assert_code(ErrorCode.INVALID_ARGUMENT, adapter.write, media.generation, 0, b"x")
                self.assert_code(ErrorCode.OUT_OF_RANGE, adapter.write, media.generation, 1, updated * 2)
                image = adapter.unmount(media.generation)
                self.assertEqual(image, initial + updated)
                protected = adapter.mount(image, write_protected=True)
                self.assertFalse(protected.writable)
                self.assert_code(ErrorCode.READ_ONLY, adapter.write, protected.generation, 0, updated)
                self.assertEqual(adapter.read(protected.generation, 0, 2), image)


if __name__ == "__main__":
    unittest.main()

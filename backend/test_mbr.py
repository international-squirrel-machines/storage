from struct import pack_into
import unittest

from storage.backend.block_media import ErrorCode, FlashFloppy, MediaError, RomCartridge
from storage.backend.mbr import MbrFormatError, read_mbr


def disk(*entries, size=512, signature=True):
    block = bytearray(size)
    for slot, type_code, start, count, boot in entries:
        offset = 446 + (slot - 1) * 16
        block[offset] = boot
        block[offset + 4] = type_code
        pack_into("<II", block, offset + 8, start, count)
    if signature:
        block[510:512] = b"\x55\xaa"
    return bytes(block) + bytes(size * 15)


class MbrTests(unittest.TestCase):
    def test_slot_order_and_extended_container(self):
        media = RomCartridge(4096)
        generation = media.mount(
            disk((1, 0x83, 8, 8, 0x80), (4, 0x0F, 1, 7, 0), size=4096)
        ).generation
        first, last = read_mbr(media, generation)
        self.assertEqual((first.slot, first.start_lba, first.block_count, first.bootable), (1, 8, 8, True))
        self.assertEqual((last.slot, last.start_lba, last.block_count, last.extended), (4, 1, 7, True))

    def test_rejects_invalid_layouts(self):
        for image, message in (
            (disk(signature=False), "signature"),
            (disk((2, 0x83, 15, 2, 0)), "exceeds"),
            (disk((2, 0x83, 0, 1, 0)), "exceeds"),
            (disk((1, 0x83, 1, 3, 0), (3, 0x83, 3, 3, 0)), "overlap"),
            (disk((1, 0xEE, 1, 15, 0)), "GPT"),
        ):
            with self.subTest(message=message):
                media = FlashFloppy()
                generation = media.mount(image).generation
                with self.assertRaisesRegex(MbrFormatError, message):
                    read_mbr(media, generation)

    def test_mounted_generation_errors_are_preserved(self):
        media = FlashFloppy()
        with self.assertRaises(MediaError) as caught:
            read_mbr(media, 1)
        self.assertEqual(caught.exception.code, ErrorCode.NO_MEDIA)
        generation = media.mount(disk()).generation
        self.assertEqual(read_mbr(media, generation), ())
        with self.assertRaises(MediaError) as caught:
            read_mbr(media, generation + 1)
        self.assertEqual(caught.exception.code, ErrorCode.MEDIA_CHANGED)


if __name__ == "__main__":
    unittest.main()

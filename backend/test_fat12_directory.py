from struct import pack_into
import unittest

from storage.backend.block_media import ErrorCode, MediaError, PhysicalFloppy
from storage.backend.fat12_directory import list_fat12_root


ROOT_LBA = 19
SECTOR = 512


def entry(name, attr=0x20, cluster=2, size=17):
    data = bytearray(32)
    data[:11] = name
    data[11] = attr
    pack_into("<HI", data, 26, cluster, size)
    return data


def image(slots):
    data = bytearray(2880 * SECTOR)
    pack_into("<HBHBHHBH", data, 11, SECTOR, 1, 1, 2, 17, 2880, 0xF0, 9)
    data[510:512] = b"\x55\xaa"
    for index, slot in slots.items():
        start = ROOT_LBA * SECTOR + index * 32
        data[start:start + 32] = slot
    return bytes(data)


class Fat12RootTests(unittest.TestCase):
    def test_short_entries_filter_metadata_and_stop_at_end(self):
        device = PhysicalFloppy()
        media = device.mount(image({
            0: entry(b"DISK       ", attr=0x08),
            1: entry(b"ALONGENTRY ", attr=0x0F),
            2: entry(b"\xe5ELETED TXT"),
            3: entry(b"README  TXT"),
            4: entry(b"FOLDER     ", attr=0x10, cluster=5, size=0),
            5: entry(b"\x05SCAPED BIN", cluster=6, size=42),
            7: entry(b"AFTER   TXT"),
        }))
        files = list_fat12_root(device, media.generation)
        self.assertEqual([item.name for item in files], ["README.TXT", "FOLDER", "\u03c3SCAPED.BIN"])
        self.assertEqual((files[0].first_cluster, files[0].size_bytes), (2, 17))
        self.assertTrue(files[1].is_directory)

    def test_reads_second_sector_but_never_scans_root_padding(self):
        deleted = entry(b"\xe5ELETED TXT")
        device = PhysicalFloppy()
        media = device.mount(image({
            **dict.fromkeys(range(16), deleted),
            16: entry(b"LAST    BIN"),
            17: entry(b"PADDING BIN"),
        }))
        self.assertEqual([item.name for item in list_fat12_root(device, media.generation)],
                         ["LAST.BIN"])

    def test_detects_media_replacement_between_boot_and_root_reads(self):
        replacement = image({0: entry(b"NEW     TXT")})

        class ReplacingFloppy(PhysicalFloppy):
            def read(self, generation, lba, count):
                data = super().read(generation, lba, count)
                if lba == 0:
                    self.unmount(generation)
                    self.mount(replacement)
                return data

        device = ReplacingFloppy()
        media = device.mount(image({}))
        with self.assertRaises(MediaError) as changed:
            list_fat12_root(device, media.generation)
        self.assertIs(changed.exception.code, ErrorCode.MEDIA_CHANGED)

    def test_propagates_generation_errors_and_rejects_short_root_reads(self):
        class ShortRootRead(PhysicalFloppy):
            def read(self, generation, lba, count):
                data = super().read(generation, lba, count)
                return data[:-1] if lba == ROOT_LBA else data

        device = ShortRootRead()
        media = device.mount(image({}))
        with self.assertRaises(MediaError) as stale:
            list_fat12_root(device, media.generation + 1)
        self.assertIs(stale.exception.code, ErrorCode.MEDIA_CHANGED)
        with self.assertRaises(MediaError) as short:
            list_fat12_root(device, media.generation)
        self.assertIs(short.exception.code, ErrorCode.IO_ERROR)


if __name__ == "__main__":
    unittest.main()

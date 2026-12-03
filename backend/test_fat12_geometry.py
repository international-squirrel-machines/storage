from struct import pack_into
import unittest

from storage.backend.block_media import ErrorCode, MediaError, PhysicalFloppy
from storage.backend.fat12_geometry import Fat12FormatError, inspect_fat12_geometry


def floppy(*, size=512, cluster=1, total=2880, fat=9, signature=True):
    boot = bytearray(512)
    pack_into("<HBHBHHBH", boot, 11, size, cluster, 1, 2, 224, total, 0xF0, fat)
    boot[54:62] = b"FAT16   "  # The type label is advisory.
    if signature:
        boot[510:512] = b"\x55\xaa"
    return bytes(boot) + bytes(512 * (max(total, 2880) - 1))


class Fat12GeometryTests(unittest.TestCase):
    def test_uses_cluster_count_and_calculates_volume_relative_ranges(self):
        adapter = PhysicalFloppy()
        generation = adapter.mount(floppy()).generation
        geometry = inspect_fat12_geometry(adapter, generation)
        self.assertEqual((geometry.bytes_per_sector, geometry.fat_count, geometry.sectors_per_fat), (512, 2, 9))
        self.assertEqual((geometry.root_start_lba, geometry.root_sectors, geometry.data_start_lba), (19, 14, 33))
        self.assertEqual((geometry.total_sectors, geometry.data_clusters), (2880, 2847))

    def test_rejects_bad_signature_geometry_truncation_and_non_fat12_count(self):
        for image, message in (
            (floppy(signature=False), "signature"),
            (floppy(size=1024), "bytes per sector"),
            (floppy(cluster=3), "sectors per cluster"),
            (floppy()[:-512], "available sectors"),
            (floppy(fat=1), "space for all"),
            (floppy(total=4200, fat=13), "cluster count"),
        ):
            with self.subTest(message=message):
                adapter = PhysicalFloppy()
                generation = adapter.mount(image).generation
                with self.assertRaisesRegex(Fat12FormatError, message):
                    inspect_fat12_geometry(adapter, generation)

    def test_cluster_size_compatibility_boundary(self):
        adapter = PhysicalFloppy()
        generation = adapter.mount(floppy(cluster=64)).generation
        self.assertEqual(inspect_fat12_geometry(adapter, generation).sectors_per_cluster, 64)

        oversized = PhysicalFloppy()
        generation = oversized.mount(floppy(cluster=128)).generation
        with self.assertRaisesRegex(Fat12FormatError, "32 KiB"):
            inspect_fat12_geometry(oversized, generation)

    def test_preserves_lifecycle_error_codes(self):
        adapter = PhysicalFloppy()
        with self.assertRaises(MediaError) as caught:
            inspect_fat12_geometry(adapter, 1)
        self.assertEqual(caught.exception.code, ErrorCode.NO_MEDIA)
        generation = adapter.mount(floppy()).generation
        with self.assertRaises(MediaError) as caught:
            inspect_fat12_geometry(adapter, generation + 1)
        self.assertEqual(caught.exception.code, ErrorCode.MEDIA_CHANGED)


if __name__ == "__main__":
    unittest.main()


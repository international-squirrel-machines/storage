import unittest

from storage.backend.block_media import OpticalMedia
from storage.backend.iso_volume import IsoVolume, IsoVolumeError, inspect_iso_volume


def image(*, count=48, copies_agree=True, terminates=True, intervening=None):
    sectors = bytearray(24 * 2048)
    sectors[16 * 2048:16 * 2048 + 7] = b"\x00CD001\x01"
    descriptor = memoryview(sectors)[17 * 2048:18 * 2048]
    descriptor[:7] = b"\x01CD001\x01"
    descriptor[40:72] = b"SQUIRREL_ROM".ljust(32, b" ")
    descriptor[80:84] = count.to_bytes(4, "little")
    descriptor[84:88] = (count if copies_agree else count + 1).to_bytes(4, "big")
    descriptor[128:132] = b"\x00\x04\x04\x00"
    first_end = 18
    if intervening is not None:
        sectors[first_end * 2048:first_end * 2048 + 7] = intervening
        first_end += 1
    for lba in range(first_end, 24):
        kind = 255 if terminates else 2
        sectors[lba * 2048:lba * 2048 + 7] = bytes([kind]) + b"CD001\x01"
    return bytes(sectors)


class IsoVolumeTests(unittest.TestCase):
    def test_reads_primary_after_boot_descriptor(self):
        media = OpticalMedia()
        generation = media.mount(image()).generation
        self.assertEqual(inspect_iso_volume(media, generation), IsoVolume("SQUIRREL_ROM", 1024, 48, 17))

    def test_skips_an_enhanced_descriptor_between_primary_and_terminator(self):
        media = OpticalMedia()
        generation = media.mount(image(intervening=b"\x02CD001\x02")).generation
        self.assertEqual(inspect_iso_volume(media, generation), IsoVolume("SQUIRREL_ROM", 1024, 48, 17))

    def test_rejects_invalid_descriptor_identifier_and_version(self):
        for header, message in (
            (b"\x02BADID\x02", "identifier at sector 18"),
            (b"\xffCD001\x02", "version at sector 18"),
            (b"\x02CD001\x03", "version at sector 18"),
        ):
            with self.subTest(header=header):
                media = OpticalMedia()
                generation = media.mount(image(intervening=header)).generation
                with self.assertRaisesRegex(IsoVolumeError, message):
                    inspect_iso_volume(media, generation)

    def test_rejects_conflicting_out_of_range_and_unterminated_descriptors(self):
        for data, message in (
            (image(copies_agree=False), "copies disagree"),
            (image(count=49), "geometry"),
            (image(count=36), "excludes"),
            (image(terminates=False), "terminator"),
        ):
            with self.subTest(message=message):
                media = OpticalMedia()
                generation = media.mount(data).generation
                with self.assertRaisesRegex(IsoVolumeError, message):
                    inspect_iso_volume(media, generation)


if __name__ == "__main__":
    unittest.main()

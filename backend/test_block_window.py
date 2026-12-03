import unittest

from storage.backend.block_media import ErrorCode, FlashFloppy, MediaError, RomCartridge
from storage.backend.block_window import BlockWindow


class BlockWindowTests(unittest.TestCase):
    def test_local_lbas_and_boundary_protection(self):
        source = FlashFloppy()
        original = b"".join(bytes((i,)) * 512 for i in range(4))
        generation = source.mount(original).generation
        window = BlockWindow(source, generation, 1, 2)

        self.assertEqual(window.media().block_count, 2)
        self.assertEqual(window.read(generation, 0, 2), original[512:1536])
        with self.assertRaises(MediaError) as caught:
            window.write(generation, 1, b"x" * 1024)
        self.assertEqual(caught.exception.code, ErrorCode.OUT_OF_RANGE)
        self.assertEqual(source.read(generation, 0, 4), original)
        window.write(generation, 1, b"y" * 512)
        window.flush(generation)
        self.assertEqual(source.read(generation, 0, 4), original[:1024] + b"y" * 512 + original[1536:])

    def test_window_does_not_follow_replacement_media(self):
        source = RomCartridge()
        generation = source.mount(b"x" * 512).generation
        window = BlockWindow(source, generation, 0, 1)
        with self.assertRaises(MediaError) as caught:
            window.write(generation, 0, b"y" * 512)
        self.assertEqual(caught.exception.code, ErrorCode.READ_ONLY)
        source.unmount(generation)
        self.assertIsNone(window.media())
        with self.assertRaises(MediaError) as caught:
            window.read(generation, 0, 1)
        self.assertEqual(caught.exception.code, ErrorCode.NO_MEDIA)
        replacement = source.mount(b"z" * 512).generation
        self.assertIsNone(window.media())
        for token in (generation, replacement):
            with self.assertRaises(MediaError) as caught:
                window.read(token, 0, 1)
            self.assertEqual(caught.exception.code, ErrorCode.MEDIA_CHANGED)


if __name__ == "__main__":
    unittest.main()

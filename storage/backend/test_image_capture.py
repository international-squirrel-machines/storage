"""Host tests for transport-independent image capture."""

from hashlib import sha256
from io import BytesIO
import unittest
from unittest.mock import Mock, patch

from storage.backend.block_media import ErrorCode, MediaError, RomCartridge
from storage.backend.image_capture import capture_image


class ImageCaptureTests(unittest.TestCase):
    def setUp(self):
        self.device = RomCartridge(4)
        self.image = b"aaaabbbbcccc"
        self.token = self.device.mount(self.image).generation

    def assert_code(self, code, operation, *args, **kwargs):
        with self.assertRaises(MediaError) as caught:
            operation(*args, **kwargs)
        self.assertIs(caught.exception.code, code)

    def test_copy_and_digest_include_the_final_short_chunk(self):
        sink = BytesIO()
        with patch.object(self.device, "read", wraps=self.device.read) as read:
            result = capture_image(self.device, self.token, sink, chunk_blocks=2)
        self.assertEqual([call.args for call in read.call_args_list], [(self.token, 0, 2), (self.token, 2, 1)])
        self.assertEqual(sink.getvalue(), self.image)
        self.assertEqual((result.generation, result.block_size, result.block_count), (self.token, 4, 3))
        self.assertEqual(result.sha256, sha256(self.image).hexdigest())
        self.assertEqual(capture_image(self.device, self.token), result)

    def test_stale_mount_and_invalid_chunk_never_write(self):
        sink = BytesIO()
        self.assert_code(ErrorCode.INVALID_ARGUMENT, capture_image, self.device, self.token, sink, chunk_blocks=True)
        self.device.unmount(self.token)
        self.assert_code(ErrorCode.NO_MEDIA, capture_image, self.device, self.token, sink)
        self.device.mount(self.image)
        self.assert_code(ErrorCode.MEDIA_CHANGED, capture_image, self.device, self.token, sink)
        self.assertEqual(sink.getvalue(), b"")

    def test_short_read_or_short_sink_write_is_an_io_error(self):
        sink = Mock(spec=BytesIO)
        with patch.object(self.device, "read", return_value=b"short"):
            self.assert_code(ErrorCode.IO_ERROR, capture_image, self.device, self.token, sink)
            sink.write.assert_not_called()
        sink.write.return_value = 1
        self.assert_code(ErrorCode.IO_ERROR, capture_image, self.device, self.token, sink)

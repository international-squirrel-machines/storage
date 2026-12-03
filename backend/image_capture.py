"""Stream logical media blocks into a caller-owned sink or a SHA-256 digest."""

from dataclasses import dataclass
from hashlib import sha256
from typing import BinaryIO

from storage.backend.block_media import BlockMedia, ErrorCode, MediaError


@dataclass(frozen=True)
class ImageCapture:
    generation: int
    block_size: int
    block_count: int
    sha256: str


def capture_image(
    device: BlockMedia, generation: int, sink: BinaryIO | None = None, *, chunk_blocks: int = 64
) -> ImageCapture:
    """Capture the current logical image in LBA order. Caller owns the sink."""
    if type(generation) is not int or generation <= 0:
        raise MediaError(ErrorCode.INVALID_ARGUMENT, "generation must be a positive integer")
    if type(chunk_blocks) is not int or chunk_blocks <= 0:
        raise MediaError(ErrorCode.INVALID_ARGUMENT, "chunk_blocks must be a positive integer")
    media = device.media()
    if media is None:
        raise MediaError(ErrorCode.NO_MEDIA, "no media to capture")
    if media.generation != generation:
        raise MediaError(ErrorCode.MEDIA_CHANGED, "generation belongs to a different mount")

    block_size = device.capabilities.block_size
    digest = sha256()
    for lba in range(0, media.block_count, chunk_blocks):
        count = min(chunk_blocks, media.block_count - lba)
        data = device.read(generation, lba, count)
        if len(data) != count * block_size:
            raise MediaError(ErrorCode.IO_ERROR, "adapter returned an incomplete block read")
        if sink is not None:
            try:
                written = sink.write(data)
            except OSError as error:
                raise MediaError(ErrorCode.IO_ERROR, f"cannot write image: {error}") from error
            if written != len(data):
                raise MediaError(ErrorCode.IO_ERROR, "image sink accepted an incomplete write")
        digest.update(data)

    return ImageCapture(generation, block_size, media.block_count, digest.hexdigest())

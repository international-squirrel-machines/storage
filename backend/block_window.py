"""Generation-bound access to a contiguous range of logical blocks."""

from storage.backend.block_media import BlockMedia, Capabilities, ErrorCode, Media, MediaError


class BlockWindow:
    """Present an extent as a device, with local LBA 0 at its first backing block.

    All access remains bound to the backing generation selected at creation.
    This view never mounts, ejects, or selects media on the backing adapter.
    """

    def __init__(self, source: BlockMedia, generation: int, start_lba: int, count: int):
        self._source = source
        self._generation = generation
        current = self._current(generation)
        self._translated(start_lba, count, current.block_count, 0)
        self._start_lba = start_lba
        self._count = count

    @property
    def capabilities(self) -> Capabilities:
        return self._source.capabilities

    def media(self) -> Media | None:
        current = self._source.media()
        if current is None or current.generation != self._generation:
            return None
        return Media(current.generation, self._count, current.writable)

    def read(self, generation: int, lba: int, count: int) -> bytes:
        self._current(generation)
        target = self._translated(lba, count, self._count, self._start_lba)
        return self._source.read(generation, target, count)

    def write(self, generation: int, lba: int, data: bytes) -> None:
        self._current(generation)
        size = self.capabilities.block_size
        if not isinstance(data, bytes) or not data or len(data) % size:
            raise MediaError(ErrorCode.INVALID_ARGUMENT, "write requires whole logical blocks")
        target = self._translated(lba, len(data) // size, self._count, self._start_lba)
        self._source.write(generation, target, data)

    def flush(self, generation: int) -> None:
        self._current(generation)
        self._source.flush(generation)

    def _current(self, generation: int) -> Media:
        if type(generation) is not int or generation <= 0:
            raise MediaError(ErrorCode.INVALID_ARGUMENT, "generation must be a positive integer")
        current = self._source.media()
        if current is None:
            raise MediaError(ErrorCode.NO_MEDIA, "the backing device has no media")
        if generation != self._generation or current.generation != self._generation:
            raise MediaError(ErrorCode.MEDIA_CHANGED, "the backing generation changed")
        return current

    @staticmethod
    def _translated(lba: int, count: int, limit: int, base: int) -> int:
        if type(lba) is not int or lba < 0 or type(count) is not int or count <= 0:
            raise MediaError(ErrorCode.INVALID_ARGUMENT, "LBA must be nonnegative and count positive")
        if lba + count > limit:
            raise MediaError(ErrorCode.OUT_OF_RANGE, "request exceeds the available block extent")
        return base + lba

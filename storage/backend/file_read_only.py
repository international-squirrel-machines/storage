"""Host file snapshots for cooked optical data and programmed ROM cartridges."""

from pathlib import Path

from storage.backend.block_media import Capabilities, Media, OpticalMedia, RomCartridge
from storage.backend.image_file import MAX_IMAGE_BYTES, MAX_OPTICAL_IMAGE_BYTES, load_block_image


class _ReadOnlyImage:
    def __init__(self, blocks: OpticalMedia | RomCartridge, max_bytes: int = MAX_IMAGE_BYTES):
        self._blocks = blocks
        self._max_bytes = max_bytes

    @property
    def capabilities(self) -> Capabilities:
        return self._blocks.capabilities

    def media(self) -> Media | None:
        return self._blocks.media()

    def select_image(self, path: Path) -> Media:
        _, image = load_block_image(path, self.capabilities.block_size, max_bytes=self._max_bytes)
        current = self.media()
        if current is not None:
            self._blocks.unmount(current.generation)
        return self._blocks.mount(image)

    def eject(self, generation: int) -> None:
        self._blocks.unmount(generation)

    def read(self, generation: int, lba: int, count: int) -> bytes:
        return self._blocks.read(generation, lba, count)

    def write(self, generation: int, lba: int, data: bytes) -> None:
        self._blocks.write(generation, lba, data)

    def flush(self, generation: int) -> None:
        self._blocks.flush(generation)


class FileOpticalMedia(_ReadOnlyImage):
    """A snapshot of a cooked optical data-sector image."""

    def __init__(self):
        super().__init__(OpticalMedia(), MAX_OPTICAL_IMAGE_BYTES)


class FileRomCartridge(_ReadOnlyImage):
    """A snapshot of a programmed ROM image with configurable block geometry."""

    def __init__(self, block_size: int = 512):
        super().__init__(RomCartridge(block_size))

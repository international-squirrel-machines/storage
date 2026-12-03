"""Read-only host snapshots of raw physical-floppy dumps."""

from pathlib import Path

from storage.backend.block_media import Media, MemoryAdapter
from storage.backend.image_file import load_block_image


class FilePhysicalFloppy(MemoryAdapter):
    """Expose a physical disk dump as fixed 512-byte logical sectors."""

    def __init__(self):
        super().__init__("physical_floppy", 512, supports_write=False)

    def select_image(self, path: Path | str) -> Media:
        """Snapshot a regular file. Leave the current mount intact on load failure."""
        _, data = load_block_image(path, self.capabilities.block_size)
        current = self.media()
        if current is not None:
            self.unmount(current.generation)
        return self.mount(data)

    def eject(self, generation: int) -> None:
        self.unmount(generation)

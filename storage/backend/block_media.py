"""Host reference for the ISM storage block-media interface."""

from dataclasses import dataclass
from enum import Enum
from typing import Protocol


class ErrorCode(str, Enum):
    NO_MEDIA = "no_media"
    MEDIA_PRESENT = "media_present"
    MEDIA_CHANGED = "media_changed"
    INVALID_ARGUMENT = "invalid_argument"
    OUT_OF_RANGE = "out_of_range"
    READ_ONLY = "read_only"
    IO_ERROR = "io_error"
    DIRTY_MEDIA = "dirty_media"


class MediaError(Exception):
    def __init__(self, code: ErrorCode, message: str):
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class Capabilities:
    variant: str
    block_size: int
    supports_write: bool
    persistent: bool


@dataclass(frozen=True)
class Media:
    generation: int
    block_count: int
    writable: bool


class BlockMedia(Protocol):
    @property
    def capabilities(self) -> Capabilities: ...

    def media(self) -> Media | None: ...
    def read(self, generation: int, lba: int, count: int) -> bytes: ...
    def write(self, generation: int, lba: int, data: bytes) -> None: ...
    def flush(self, generation: int) -> None: ...


class MemoryAdapter:
    """Synchronous reference transport with private buffers for writable media."""

    def __init__(self, variant: str, block_size: int, supports_write: bool):
        if type(block_size) is not int or block_size <= 0:
            raise MediaError(ErrorCode.INVALID_ARGUMENT, "block size must be a positive integer")
        self._capabilities = Capabilities(variant, block_size, supports_write, persistent=False)
        self._image: bytes | bytearray = b""
        self._media: Media | None = None
        self._generation = 0

    @property
    def capabilities(self) -> Capabilities:
        return self._capabilities

    def media(self) -> Media | None:
        return self._media

    def mount(self, image: bytes, *, write_protected: bool = False) -> Media:
        if self._media is not None:
            raise MediaError(ErrorCode.MEDIA_PRESENT, "unmount the current image first")
        block_size = self.capabilities.block_size
        if (not isinstance(image, bytes) or not image or len(image) % block_size
                or type(write_protected) is not bool):
            raise MediaError(ErrorCode.INVALID_ARGUMENT, "mount requires whole blocks and a boolean protection flag")
        writable = self.capabilities.supports_write and not write_protected
        self._image = bytearray(image) if writable else image
        self._generation += 1
        self._media = Media(self._generation, len(image) // block_size, writable)
        return self._media

    def unmount(self, generation: int) -> bytes:
        self._current(generation)
        image = bytes(self._image)
        self._media = None
        self._image = b""
        return image

    def _current(self, generation: int) -> Media:
        if type(generation) is not int or generation <= 0:
            raise MediaError(ErrorCode.INVALID_ARGUMENT, "generation must be a positive integer")
        current = self._media
        if current is None:
            raise MediaError(ErrorCode.NO_MEDIA, "no image is mounted")
        if generation != current.generation:
            raise MediaError(ErrorCode.MEDIA_CHANGED, "generation belongs to a different mount")
        return current

    def _span(self, media: Media, lba: int, count: int) -> slice:
        if type(lba) is not int or lba < 0 or type(count) is not int or count <= 0:
            raise MediaError(ErrorCode.INVALID_ARGUMENT, "LBA must be nonnegative and count must be positive")
        if lba + count > media.block_count:
            raise MediaError(ErrorCode.OUT_OF_RANGE, "block request exceeds media capacity")
        size = self.capabilities.block_size
        return slice(lba * size, (lba + count) * size)

    def read(self, generation: int, lba: int, count: int) -> bytes:
        return bytes(self._image[self._span(self._current(generation), lba, count)])

    def write(self, generation: int, lba: int, data: bytes) -> None:
        media = self._current(generation)
        size = self.capabilities.block_size
        if not isinstance(data, bytes) or not data or len(data) % size:
            raise MediaError(ErrorCode.INVALID_ARGUMENT, "write requires a nonempty whole-block payload")
        span = self._span(media, lba, len(data) // size)
        if not media.writable:
            raise MediaError(ErrorCode.READ_ONLY, "mounted media is read-only")
        assert isinstance(self._image, bytearray)
        self._image[span] = data

    def flush(self, generation: int) -> None:
        self._current(generation)


class OpticalMedia(MemoryAdapter):
    """Cooked optical data sectors. Raw sectors, audio and sessions are outside this view."""

    def __init__(self):
        super().__init__("optical", 2048, supports_write=False)


class RomCartridge(MemoryAdapter):
    """Read-only cartridge view with an adapter-selected logical block size."""

    def __init__(self, block_size: int = 512):
        super().__init__("rom_cartridge", block_size, supports_write=False)


class PhysicalFloppy(MemoryAdapter):
    """Logical sectors of a disk image. Mount can model a write-protected disk."""

    def __init__(self):
        super().__init__("physical_floppy", 512, supports_write=True)


class FlashFloppy(MemoryAdapter):
    """Logical sectors of the currently selected emulated floppy image."""

    def __init__(self):
        super().__init__("flash_floppy", 512, supports_write=True)

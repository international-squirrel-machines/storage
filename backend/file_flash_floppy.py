"""File-backed flash-floppy images for the host block-media backend."""

from dataclasses import replace
import os
from pathlib import Path
import stat
from tempfile import NamedTemporaryFile

from storage.backend.block_media import Capabilities, ErrorCode, FlashFloppy, Media, MediaError


class FileFlashFloppy:
    """One exclusively managed raw image with buffered whole-block writes."""

    def __init__(self):
        self._blocks = FlashFloppy()
        self._capabilities = replace(self._blocks.capabilities, persistent=True)
        self._path: Path | None = None
        self._dirty = False

    @property
    def capabilities(self) -> Capabilities:
        return self._capabilities

    def media(self) -> Media | None:
        return self._blocks.media()

    def select_image(self, path: Path, *, write_protected: bool = False) -> Media:
        self._require_clean()
        if type(write_protected) is not bool:
            raise MediaError(ErrorCode.INVALID_ARGUMENT, "write protection must be a boolean")
        try:
            resolved = Path(path).resolve(strict=True)
            if not stat.S_ISREG(resolved.stat().st_mode):
                raise MediaError(ErrorCode.INVALID_ARGUMENT, "image must be a regular file")
            image = resolved.read_bytes()
        except (TypeError, ValueError) as error:
            raise MediaError(ErrorCode.INVALID_ARGUMENT, "invalid image path") from error
        except (OSError, RuntimeError) as error:
            raise MediaError(ErrorCode.IO_ERROR, f"cannot open image: {error}") from error
        if not image or len(image) % self.capabilities.block_size:
            raise MediaError(ErrorCode.INVALID_ARGUMENT, "image must contain whole floppy blocks")

        current = self.media()
        if current is not None:
            self._blocks.unmount(current.generation)
        mounted = self._blocks.mount(image, write_protected=write_protected)
        self._path = resolved
        return mounted

    def eject(self, generation: int) -> None:
        self._blocks.flush(generation)
        self._require_clean()
        self._blocks.unmount(generation)
        self._path = None

    def read(self, generation: int, lba: int, count: int) -> bytes:
        return self._blocks.read(generation, lba, count)

    def write(self, generation: int, lba: int, data: bytes) -> None:
        self._blocks.write(generation, lba, data)
        self._dirty = True

    def flush(self, generation: int) -> None:
        self._blocks.flush(generation)
        if not self._dirty:
            return
        current = self.media()
        path = self._path
        assert current is not None and path is not None
        payload = self._blocks.read(generation, 0, current.block_count)
        temporary = None
        try:
            mode = stat.S_IMODE(path.stat().st_mode)
            with NamedTemporaryFile(dir=path.parent, prefix=".ism-floppy-", delete=False) as output:
                temporary = Path(output.name)
                output.write(payload)
                output.flush()
                temporary.chmod(mode)
                os.fsync(output.fileno())
            os.replace(temporary, path)
        except OSError as error:
            if temporary is not None:
                try:
                    temporary.unlink(missing_ok=True)
                except OSError:
                    pass
            raise MediaError(ErrorCode.IO_ERROR, f"cannot commit image: {error}") from error
        self._dirty = False

    def _require_clean(self) -> None:
        if self._dirty:
            raise MediaError(ErrorCode.DIRTY_MEDIA, "flush pending image writes first")

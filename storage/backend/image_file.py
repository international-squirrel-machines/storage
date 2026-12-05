"""Shared host file validation for raw block images."""

import os
from pathlib import Path
import stat

from storage.backend.block_media import ErrorCode, MediaError

MAX_IMAGE_BYTES = 64 * 1024 * 1024
MAX_OPTICAL_IMAGE_BYTES = 1024 * 1024 * 1024


def _open_image(path, flags):
    return os.open(path, flags | getattr(os, "O_NONBLOCK", 0))


def load_block_image(path: Path, block_size: int, *, max_bytes: int = MAX_IMAGE_BYTES) -> tuple[Path, bytes]:
    """Resolve and read an existing regular file containing whole blocks."""
    try:
        resolved = Path(path).resolve(strict=True)
        if not stat.S_ISREG(resolved.stat().st_mode):
            raise MediaError(ErrorCode.INVALID_ARGUMENT, "image must be a regular file")
        with open(resolved, "rb", opener=_open_image) as source:
            info = os.fstat(source.fileno())
            if not stat.S_ISREG(info.st_mode):
                raise MediaError(ErrorCode.INVALID_ARGUMENT, "image must be a regular file")
            if info.st_size > max_bytes:
                raise MediaError(ErrorCode.INVALID_ARGUMENT, f"image exceeds {max_bytes} bytes")
            if not info.st_size or info.st_size % block_size:
                raise MediaError(ErrorCode.INVALID_ARGUMENT, "image must contain whole logical blocks")
            image = source.read(info.st_size + 1)
            if len(image) != info.st_size:
                raise MediaError(ErrorCode.IO_ERROR, "image size changed while reading")
    except (TypeError, ValueError) as error:
        raise MediaError(ErrorCode.INVALID_ARGUMENT, "invalid image path") from error
    except (OSError, RuntimeError) as error:
        raise MediaError(ErrorCode.IO_ERROR, f"cannot open image: {error}") from error
    return resolved, image

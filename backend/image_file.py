"""Shared host file validation for raw block images."""

from pathlib import Path
import stat

from storage.backend.block_media import ErrorCode, MediaError


def load_block_image(path: Path, block_size: int) -> tuple[Path, bytes]:
    """Resolve and read an existing regular file containing whole blocks."""
    try:
        resolved = Path(path).resolve(strict=True)
        if not stat.S_ISREG(resolved.stat().st_mode):
            raise MediaError(ErrorCode.INVALID_ARGUMENT, "image must be a regular file")
        image = resolved.read_bytes()
    except (TypeError, ValueError) as error:
        raise MediaError(ErrorCode.INVALID_ARGUMENT, "invalid image path") from error
    except (OSError, RuntimeError) as error:
        raise MediaError(ErrorCode.IO_ERROR, f"cannot open image: {error}") from error
    if not image or len(image) % block_size:
        raise MediaError(ErrorCode.INVALID_ARGUMENT, "image must contain whole logical blocks")
    return resolved, image

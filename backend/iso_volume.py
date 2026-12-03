"""Read primary ISO 9660 volume metadata from cooked optical sectors."""

from dataclasses import dataclass

from storage.backend.block_media import BlockMedia, ErrorCode, MediaError

SECTOR_BYTES = 2048
FIRST_DESCRIPTOR = 16
MAX_DESCRIPTORS = 128


class IsoVolumeError(ValueError):
    """No supported primary volume descriptor set was found."""


@dataclass(frozen=True)
class IsoVolume:
    identifier: str
    logical_block_size: int
    logical_block_count: int
    descriptor_lba: int


def _both_endian(field: bytes) -> int:
    half = len(field) // 2
    little = int.from_bytes(field[:half], "little")
    if little != int.from_bytes(field[half:], "big"):
        raise IsoVolumeError("the descriptor's byte-order copies disagree")
    return little


def inspect_iso_volume(source: BlockMedia, generation: int) -> IsoVolume:
    """Return the first primary volume descriptor from a terminated descriptor set."""
    if type(generation) is not int or generation <= 0:
        raise MediaError(ErrorCode.INVALID_ARGUMENT, "generation must be a positive integer")
    media = source.media()
    if media is None:
        raise MediaError(ErrorCode.NO_MEDIA, "no image is mounted")
    if generation != media.generation:
        raise MediaError(ErrorCode.MEDIA_CHANGED, "generation belongs to a different mount")
    if source.capabilities.block_size != SECTOR_BYTES:
        raise IsoVolumeError("ISO inspection requires cooked 2048-byte sectors")

    volume = None
    limit = min(media.block_count, FIRST_DESCRIPTOR + MAX_DESCRIPTORS)
    for lba in range(FIRST_DESCRIPTOR, limit):
        sector = source.read(generation, lba, 1)
        if not isinstance(sector, bytes) or len(sector) != SECTOR_BYTES:
            raise MediaError(ErrorCode.IO_ERROR, "the adapter did not return a full sector")
        kind, version = sector[0], sector[6]
        if sector[1:6] != b"CD001":
            raise IsoVolumeError(f"invalid volume descriptor identifier at sector {lba}")
        if kind == 2 and version == 2:
            # ECMA-119 §9.5.3 enhanced descriptors define an alternate tree.
            continue
        if version != 1:
            raise IsoVolumeError(f"invalid volume descriptor version at sector {lba}")
        if kind == 255:
            if volume is None:
                raise IsoVolumeError("the descriptor set has no primary volume")
            if (lba + 1) * SECTOR_BYTES > volume.logical_block_count * volume.logical_block_size:
                raise IsoVolumeError("volume size excludes its descriptor set")
            return volume
        if kind != 1 or volume is not None:
            continue
        count = _both_endian(sector[80:88])
        size = _both_endian(sector[128:132])
        if size not in (512, 1024, 2048) or count == 0 or count * size > media.block_count * SECTOR_BYTES:
            raise IsoVolumeError("the declared logical volume geometry is invalid")
        try:
            identifier = sector[40:72].decode("ascii").rstrip(" ")
        except UnicodeDecodeError as error:
            raise IsoVolumeError("the primary volume identifier is not ASCII") from error
        volume = IsoVolume(identifier, size, count, lba)
    raise IsoVolumeError("no volume descriptor terminator within the image and scan limit")

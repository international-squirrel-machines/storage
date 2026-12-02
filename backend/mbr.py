"""Inspect primary MBR partition extents without mutating the medium."""

from dataclasses import dataclass
from struct import unpack_from

from storage.backend.block_media import BlockMedia, ErrorCode, MediaError


class MbrFormatError(ValueError):
    """The selected medium does not contain a supported primary legacy MBR."""


@dataclass(frozen=True)
class MbrPartition:
    slot: int
    type_code: int
    start_lba: int
    block_count: int
    bootable: bool

    @property
    def extended(self) -> bool:
        return self.type_code in (0x05, 0x0F, 0x85)


def read_mbr(source: BlockMedia, generation: int) -> tuple[MbrPartition, ...]:
    """Return populated entries in slot order, including extended containers."""
    if type(generation) is not int or generation <= 0:
        raise MediaError(ErrorCode.INVALID_ARGUMENT, "generation must be a positive integer")
    media = source.media()
    if media is None:
        raise MediaError(ErrorCode.NO_MEDIA, "no image is mounted")
    if media.generation != generation:
        raise MediaError(ErrorCode.MEDIA_CHANGED, "generation belongs to a different mount")
    size = source.capabilities.block_size
    if size < 512:
        raise MbrFormatError("the logical block is too small for an MBR")
    block = source.read(generation, 0, 1)
    if not isinstance(block, bytes) or len(block) != size:
        raise MediaError(ErrorCode.IO_ERROR, "the adapter did not return a full logical block")
    if block[510:512] != b"\x55\xaa":
        raise MbrFormatError("the legacy MBR signature is missing")

    partitions = []
    for slot in range(1, 5):
        offset = 446 + (slot - 1) * 16
        type_code = block[offset + 4]
        start, count = unpack_from("<II", block, offset + 8)
        if type_code == 0xEE:
            raise MbrFormatError("protective or hybrid GPT MBR is outside this reader's scope")
        if type_code == 0 or count == 0:
            continue
        if start == 0 or start + count > media.block_count:
            raise MbrFormatError(f"partition slot {slot} exceeds the data blocks")
        partitions.append(MbrPartition(slot, type_code, start, count, block[offset] == 0x80))

    ordered = sorted(partitions, key=lambda partition: partition.start_lba)
    for left, right in zip(ordered, ordered[1:]):
        if left.start_lba + left.block_count > right.start_lba:
            raise MbrFormatError(f"partition slots {left.slot} and {right.slot} overlap")
    return tuple(partitions)

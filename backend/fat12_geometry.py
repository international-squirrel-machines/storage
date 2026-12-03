"""Inspect the logical geometry of a DOS-style FAT12 boot sector."""

from dataclasses import dataclass
from struct import unpack_from

from storage.backend.block_media import BlockMedia, ErrorCode, MediaError


class Fat12FormatError(ValueError):
    """The medium does not have a supported FAT12 BPB geometry."""


@dataclass(frozen=True)
class Fat12Geometry:
    bytes_per_sector: int
    sectors_per_cluster: int
    reserved_sectors: int
    sectors_per_fat: int
    fat_count: int
    root_entries: int
    root_start_lba: int
    root_sectors: int
    data_start_lba: int
    total_sectors: int
    data_clusters: int


def inspect_fat12_geometry(source: BlockMedia, generation: int) -> Fat12Geometry:
    """Return volume-relative sector ranges and the FAT12 cluster count."""
    if type(generation) is not int or generation <= 0:
        raise MediaError(ErrorCode.INVALID_ARGUMENT, "generation must be a positive integer")
    media = source.media()
    if media is None:
        raise MediaError(ErrorCode.NO_MEDIA, "no image is mounted")
    if media.generation != generation:
        raise MediaError(ErrorCode.MEDIA_CHANGED, "generation belongs to a different mount")

    block_size = source.capabilities.block_size
    if block_size not in (512, 1024, 2048, 4096):
        raise Fat12FormatError("unsupported logical sector size")
    sector = source.read(generation, 0, 1)
    if not isinstance(sector, bytes) or len(sector) != block_size:
        raise MediaError(ErrorCode.IO_ERROR, "the adapter did not return a full logical sector")
    if sector[510:512] != b"\x55\xaa":
        raise Fat12FormatError("the boot-sector signature is missing")

    size, cluster, reserved, fats, entries, small_total, _, fat_sectors = unpack_from(
        "<HBHBHHBH", sector, 11
    )
    if size != block_size:
        raise Fat12FormatError("BPB bytes per sector differ from the adapter block size")
    if cluster not in (1, 2, 4, 8, 16, 32, 64, 128):
        raise Fat12FormatError("invalid sectors per cluster")
    if size * cluster > 32 * 1024:
        raise Fat12FormatError("cluster size exceeds the 32 KiB FAT compatibility limit")
    if not reserved or not fats or not entries or not fat_sectors:
        raise Fat12FormatError("FAT12 requires nonempty reserved, FAT, and root regions")

    total = small_total or unpack_from("<I", sector, 32)[0]
    root_start = reserved + fats * fat_sectors
    root_sectors = (entries * 32 + size - 1) // size
    data_start = root_start + root_sectors
    if not data_start < total <= media.block_count:
        raise Fat12FormatError("the BPB volume or its metadata exceeds the available sectors")
    clusters = (total - data_start) // cluster
    if not 0 < clusters < 4085:
        raise Fat12FormatError("the data cluster count is outside the FAT12 range")
    # FAT12 packs two 12-bit entries into three bytes, including entries 0 and 1.
    fat_bytes = ((clusters + 2) * 3 + 1) // 2
    if fat_bytes > fat_sectors * size:
        raise Fat12FormatError("the FAT does not have space for all data clusters")
    return Fat12Geometry(
        size, cluster, reserved, fat_sectors, fats, entries, root_start,
        root_sectors, data_start, total, clusters,
    )


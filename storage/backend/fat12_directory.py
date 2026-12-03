"""Read DOS short entries from the fixed FAT12 root directory."""

from dataclasses import dataclass
from struct import unpack_from

from storage.backend.block_media import BlockMedia, ErrorCode, MediaError
from storage.backend.fat12_geometry import inspect_fat12_geometry


_ENTRY_BYTES = 32
_END_OF_DIRECTORY = 0x00
_DELETED_ENTRY = 0xE5
_ESCAPED_FIRST_BYTE = 0x05
_VOLUME_ID = 0x08
_DIRECTORY = 0x10


@dataclass(frozen=True)
class Fat12RootEntry:
    name: str
    attributes: int
    first_cluster: int
    size_bytes: int

    @property
    def is_directory(self) -> bool:
        return bool(self.attributes & _DIRECTORY)


def list_fat12_root(source: BlockMedia, generation: int) -> tuple[Fat12RootEntry, ...]:
    """Return live short entries in root-directory order without following FAT chains."""
    geometry = inspect_fat12_geometry(source, generation)
    entries = []
    remaining = geometry.root_entries

    for lba in range(geometry.root_start_lba, geometry.data_start_lba):
        sector = source.read(generation, lba, 1)
        if not isinstance(sector, bytes) or len(sector) != geometry.bytes_per_sector:
            raise MediaError(ErrorCode.IO_ERROR, "the adapter did not return a full root sector")
        count = min(remaining, len(sector) // _ENTRY_BYTES)
        for offset in range(0, count * _ENTRY_BYTES, _ENTRY_BYTES):
            entry = sector[offset:offset + _ENTRY_BYTES]
            first, attributes = entry[0], entry[11]
            if first == _END_OF_DIRECTORY:
                return tuple(entries)
            # VFAT long-name slots also carry the volume-ID bit.
            if first == _DELETED_ENTRY or attributes & _VOLUME_ID:
                continue

            short_name = entry[:11]
            if first == _ESCAPED_FIRST_BYTE:
                short_name = bytes([_DELETED_ENTRY]) + short_name[1:]
            stem = short_name[:8].rstrip(b" ").decode("cp437")
            extension = short_name[8:].rstrip(b" ").decode("cp437")
            name = f"{stem}.{extension}" if extension else stem
            cluster, size = unpack_from("<HI", entry, 26)
            entries.append(Fat12RootEntry(name, attributes, cluster, size))
        remaining -= count

    return tuple(entries)

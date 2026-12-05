# Shared block-media backend

Squirrel-ROM and Squirrel-Floppy expose the same logical block interface. A caller uses `BlockMedia` for discovery and I/O. A variant adapter handles its underlying media and maps transport failures to `MediaError`. The Python implementation is a synchronous host reference with no external dependencies.

| Adapter | Logical view | Write policy |
|---|---|---|
| OpticalMedia / FileOpticalMedia | 2,048-byte cooked data sectors | Read-only. Audio, raw sectors and session selection are outside the block view. |
| RomCartridge / FileRomCartridge | Programmed ROM. The adapter selects the block size, defaulting to 512 bytes in the reference. | Read-only. Programming the cartridge is outside the block view. |
| PhysicalFloppy | 512-byte logical sectors in the reference. The future adapter maps geometry and media changes. | Writable when the mounted disk allows it. A physical write-protect signal belongs in the future adapter. |
| FlashFloppy / FileFlashFloppy | One selected raw floppy image exposed as 512-byte logical sectors. | Writable when the selected image allows it. FileFlashFloppy commits buffered writes to a host image file. |

## Capabilities and lifecycle

- `capabilities` reports the variant, logical block size, write support, and whether it supports committing accepted writes to backing storage. A persistent source alone does not imply this capability. `media()` returns the block count, effective write permission and mount generation, or `None` when empty.
- An adapter publishes a new positive generation each time it presents media. The caller supplies that generation for every read, write, and flush. After removal, I/O reports `no_media`. After a replacement, a stale generation reports `media_changed`. Generations are scoped to one adapter instance.
- `read(generation, lba, count)` returns exactly the requested whole blocks. `write(generation, lba, data)` accepts nonempty whole blocks. LBAs are zero-based. A request crossing the last block fails before writing. `flush(generation)` validates the current medium. A writable persistent adapter must commit pending writes to backing storage or report an error. On read-only media, flush only validates the generation. Each adapter documents what its backing store guarantees after an interruption.
- Reference-only `mount(image, write_protected=False)` copies a nonempty aligned byte image. `unmount(generation)` returns the resulting bytes and empties the adapter. Reference writes are visible immediately in memory. Flush does not make them durable. Replacement uses unmount followed by mount. Future adapters can discover inserts or select images through their own control surfaces while exposing the same block I/O.
- Calls are synchronous and intended for one serialized caller. Checks and writes in the reference have no partial effect on failure. A transport error on a future adapter can have partial physical effects and must be reported to the caller.

## Errors

| Code | Meaning |
|---|---|
| `no_media` | There is no medium for a valid generation argument. |
| `media_present` | An image is already mounted. |
| `media_changed` | The generation does not match the currently presented medium. |
| `invalid_argument` | The generation, block coordinates, protection flag or byte alignment is invalid. |
| `out_of_range` | A well-formed block request exceeds capacity. |
| `read_only` | A valid write targets media with writes disabled. |
| `io_error` | The backing store or transport failed. |
| `dirty_media` | Pending file-image writes must be flushed before selecting or ejecting media. |

From the repository root, run the host conformance tests with Python 3.10 or later.

```sh
python -m unittest discover -s storage/backend -v
```

## Read-only optical and ROM images

`FileOpticalMedia` selects an image of cooked 2,048-byte optical data sectors. `FileRomCartridge` selects an already programmed ROM image with 512-byte blocks by default or an explicitly supplied logical block size. In both cases `select_image(path)` snapshots the file. Select it again to see external changes. `eject(generation)` removes the mounted snapshot.

An image must be a nonempty regular file containing whole logical blocks. The host snapshot limit is 1 GiB for cooked optical images and 64 MiB for ROM cartridges, physical-floppy dumps, and flash-floppy images. Empty, misaligned, or oversized images report `invalid_argument`. Missing or unreadable images, or files whose size changes during the read, report `io_error`. A failed selection leaves the mounted image and its generation intact. Both adapters report read-only media and no persistence capability. A valid write reports `read_only`, and flush validates the generation without touching the backing file.

## File-backed flash-floppy images

`FileFlashFloppy.select_image(path, write_protected=False)` selects an existing, nonempty raw image whose size is a multiple of 512 bytes. A clean selection can be replaced directly. A failed selection preserves the previous media and generation. Relative paths and symlinks are resolved at selection, and writes target the resolved regular file. The caller must have exclusive access to the image and its directory entry while it is mounted.

Writes update the in-memory image. Until `flush(generation)` succeeds, the adapter refuses to eject or select another image, including the same path. A dirty flush writes a same-directory temporary file, preserves the original mode bits where supported, synchronizes the temporary file, and replaces the image. An I/O failure before replacement leaves the selected image and buffered changes available for retry. Clean and read-only flushes leave the file untouched.

Successful flush makes the data available to a fresh opener. The adapter does not synchronize the parent directory or promise recovery from power loss. Filesystem metadata beyond mode bits is outside this contract.

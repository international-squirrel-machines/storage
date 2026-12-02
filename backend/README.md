# Shared block-media backend

Squirrel-ROM and Squirrel-Floppy expose the same logical block interface. A caller uses `BlockMedia` for discovery and I/O. A variant adapter handles its underlying media and maps transport failures to `MediaError`. The Python implementation is a synchronous host reference with no external dependencies.

| Adapter | Logical view | Write policy |
|---|---|---|
| OpticalMedia | 2,048-byte cooked data sectors | Read-only. Audio, raw sectors and session selection are outside the block view. |
| RomCartridge | Programmed ROM. The adapter selects the block size, defaulting to 512 bytes in the reference. | Read-only. Programming the cartridge is outside the block view. |
| PhysicalFloppy | 512-byte logical sectors in the reference. The future adapter maps geometry and media changes. | Writable when the mounted disk allows it. A physical write-protect signal belongs in the future adapter. |
| FlashFloppy | One selected floppy image, exposed as 512-byte logical sectors in the reference. | Writable when the selected image allows it. A future flash adapter owns image selection and durable flush. |

## Capabilities and lifecycle

- `capabilities` reports the variant, logical block size, write support, and whether the backend offers persistence. `media()` returns the block count, effective write permission and mount generation, or `None` when empty.
- An adapter publishes a new positive generation each time it presents media. The caller supplies that generation for every read, write, and flush. After removal, I/O reports `no_media`. After a replacement, a stale generation reports `media_changed`. Generations are scoped to one adapter instance.
- `read(generation, lba, count)` returns exactly the requested whole blocks. `write(generation, lba, data)` accepts nonempty whole blocks. LBAs are zero-based. A request crossing the last block fails before writing. `flush(generation)` validates the current medium. A persistent adapter must complete pending writes to its backing store or report an error.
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
| `io_error` | An underlying transport failed. Reserved for real adapters. |

From the repository root, run the host conformance tests with Python 3.10 or later.

```sh
python -m unittest discover -s storage/backend -v
```

# ISM Storage

Range of storage devices for the ISM stack.

## Variants

| Variant | Directory | Status |
|---------|-----------|--------|
| Flash cards | `storage/flash-cards/` | fab-ready reader · [#52](https://github.com/squirelworks/international-squirrel-machines/issues/52) |
| Thumb drives | `storage/thumbdrives/` | fab-ready stick · [#53](https://github.com/squirelworks/international-squirrel-machines/issues/53) |
| NVMe | `storage/nvme/` | fab-ready M.2 carrier · [#54](https://github.com/squirelworks/international-squirrel-machines/issues/54) |
| IDE | `storage/ide/` | fab-ready PATA carrier · [#55](https://github.com/squirelworks/international-squirrel-machines/issues/55) |
| SCSI | `storage/scsi/` | fab-ready carrier · [#56](https://github.com/squirelworks/international-squirrel-machines/issues/56) |
| SATA | `storage/sata/` | fab-ready carrier (this PR) · [#57](https://github.com/squirelworks/international-squirrel-machines/issues/57) |
| Squirrel-ROM | `storage/squirrel-rom/` | Host reference · [#58](https://github.com/squirelworks/international-squirrel-machines/issues/58) |
| Squirrel-floppy | `storage/squirrel-floppy/` | Host reference · [#59](https://github.com/squirelworks/international-squirrel-machines/issues/59) |

Squirrel-ROM and Squirrel-floppy share the [block-media backend](backend/README.md) across four adapters.

Docs: `docs/build-vs-wrap.md`, `docs/spec-access.md`. Umbrella [#49](https://github.com/squirelworks/international-squirrel-machines/issues/49).

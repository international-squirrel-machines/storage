# ISM Storage

Range of storage devices for the ISM stack. Device trees (`kicad/`, `fab/`, `firmware/`, `shell/`, …) live at the repository root. The `storage.backend` Python package remains under [`storage/backend/`](storage/backend/README.md).

## Variants

| Variant | Directory | Status |
|---------|-----------|--------|
| Flash cards | [`flash-cards/`](flash-cards/) | fab-ready reader · [#52](https://github.com/squirelworks/international-squirrel-machines/issues/52) |
| Thumb drives | [`thumbdrives/`](thumbdrives/) | fab-ready stick · [#53](https://github.com/squirelworks/international-squirrel-machines/issues/53) |
| NVMe | [`nvme/`](nvme/) | fab-ready M.2 carrier · [#54](https://github.com/squirelworks/international-squirrel-machines/issues/54) |
| IDE | [`ide/`](ide/) | fab-ready PATA carrier · [#55](https://github.com/squirelworks/international-squirrel-machines/issues/55) |
| SCSI | [`scsi/`](scsi/) | fab-ready carrier · [#56](https://github.com/squirelworks/international-squirrel-machines/issues/56) |
| SATA | [`sata/`](sata/) | fab-ready carrier · [#57](https://github.com/squirelworks/international-squirrel-machines/issues/57) |
| Squirrel-ROM | [`squirrel-rom/`](squirrel-rom/) | Host reference · [#58](https://github.com/squirelworks/international-squirrel-machines/issues/58) |
| Squirrel-floppy | [`squirrel-floppy/`](squirrel-floppy/) | Host reference · [#59](https://github.com/squirelworks/international-squirrel-machines/issues/59) |

Regenerate a board with its device generator after checking out shared deps at `common/` (ism-kicad-library) and `scripts/` (ism-hardware-build-tools) so `ism_hw` resolves `REPO_ROOT` correctly, for example:

```sh
git clone https://github.com/international-squirrel-machines/ism-kicad-library common
git clone https://github.com/international-squirrel-machines/ism-hardware-build-tools scripts
PYTHONPATH=scripts python3 sata/scripts/build_sata.py
```

## Host tests

```sh
python -m unittest discover -s storage/backend -v
```

GitHub Actions runs backend tests and device output parity. Earlier issues and pull requests are in the [original ISM repository](https://github.com/squirelworks/international-squirrel-machines).

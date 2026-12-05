# ISM Storage

Range of storage devices for the ISM stack. Device trees (`kicad/`, `fab/`, `firmware/`, `shell/`, …) live at the repository root. The `storage.backend` Python package remains under [`storage/backend/`](storage/backend/README.md).

## Variants

| Variant | Directory | Status |
|---------|-----------|--------|
| Flash cards | [`flash-cards/`](flash-cards/) | fab-ready reader |
| Thumb drives | [`thumbdrives/`](thumbdrives/) | fab-ready stick |
| NVMe | [`nvme/`](nvme/) | fab-ready M.2 carrier |
| IDE | [`ide/`](ide/) | fab-ready PATA carrier |
| SCSI | [`scsi/`](scsi/) | fab-ready carrier |
| SATA | [`sata/`](sata/) | fab-ready carrier |
| Squirrel-ROM | [`squirrel-rom/`](squirrel-rom/) | Host reference |
| Squirrel-floppy | [`squirrel-floppy/`](squirrel-floppy/) | Host reference |

## Shared pins

Pin shared deps at the repository root so `ism_hw` resolves `REPO_ROOT` correctly:

```sh
git clone https://github.com/international-squirrel-machines/ism-kicad-library common
git -C common checkout 75ca79338607d014f96ca0aa0fdbeac130050ae1
git clone https://github.com/international-squirrel-machines/ism-hardware-build-tools scripts
git -C scripts checkout 216a0a96ed203a681fcf0889f58972a7cb231aa1
```

`common/` is gitignored; check out `ism-kicad-library` there (symlink its tree as `common/` if you clone elsewhere). `scripts/` is gitignored; check out `ism-hardware-build-tools` there.

Canonical board generators live in build-tools. Regenerate with:

```sh
PYTHONPATH=scripts python3 scripts/build_ide.py
PYTHONPATH=scripts python3 scripts/build_sata.py
PYTHONPATH=scripts python3 scripts/build_scsi.py
PYTHONPATH=scripts python3 scripts/build_nvme.py
PYTHONPATH=scripts python3 scripts/build_flash_cards.py
PYTHONPATH=scripts python3 scripts/build_thumbdrives.py
```

SATA uses `ISM:ISM_SATA7` from the pinned KiCad library (no vendored `SATA.pretty`).

> Pin note: `216a0a9` is the green tip of [ism-hardware-build-tools#6](https://github.com/international-squirrel-machines/ism-hardware-build-tools/pull/6) (flat-layout storage generators). After Sarah merges #6, prefer the merge commit on `main` if it differs.

## Host tests

```sh
python -m unittest discover -s storage/backend -v
```

GitHub Actions runs backend conformance on pull requests.

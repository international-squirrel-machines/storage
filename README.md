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
git -C common checkout 03ef1296e7b5082cb1ba091fed146666599f1cbb
git clone https://github.com/international-squirrel-machines/ism-hardware-build-tools scripts
git -C scripts checkout c3c0c61636a2f96c0ee50e68ff98bfe933381b8f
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

## CI

GitHub Actions on pull requests:

- [`storage-backend.yml`](.github/workflows/storage-backend.yml) — host `storage.backend` conformance
- [`storage-cad.yml`](.github/workflows/storage-cad.yml) — regenerate each KiCad tree against pinned library + build-tools
- [`cad-verify.yml`](.github/workflows/cad-verify.yml) / [`device-projects.yml`](.github/workflows/device-projects.yml) — `ism-cad-verifier` as `tools/` with `discover_projects` / `ci_check_project`
- [`firmware.yml`](.github/workflows/firmware.yml) — Pico UF2 builds for `thumbdrives`, `flash-cards`, `ide`, `nvme`, `scsi`, `sata`

## Host tests

```sh
python -m unittest discover -s storage/backend -v
```

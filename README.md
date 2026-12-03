# ISM Storage

This repository contains the [ISM storage devices and shared block-media backend](storage/README.md). The `storage/` directory preserves the Python import path `storage.backend` and the original device layout.

## Host tests

Run the storage backend tests with Python 3.10 or later.

```sh
python -m unittest discover -s storage/backend -v
```

GitHub Actions runs these tests for backend changes. The check covers host conformance only. KiCad regeneration and board validation still depend on the original repository's shared `common/kicad` libraries, `scripts/ism_hw` tooling, and device generators. Firmware cross-builds and physical device validation remain separate.

Earlier issues and pull requests are in the [original ISM repository](https://github.com/squirelworks/international-squirrel-machines).

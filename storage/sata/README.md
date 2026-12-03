# ISM SATA

SATA carrier for commodity drives. Original International Squirrel Machines design.

The [SATA parity workflow](../../.github/workflows/sata-device-parity.yml) checks firmware, CAD and fabrication exports, and shell outputs separately. It builds the archived source and this checkout with the same toolchain and uploads both sets of outputs.

The carrier owns the SATA7 [symbol](kicad/SATA.kicad_sym), [footprint](kicad/SATA.pretty/ISM_SATA7.kicad_mod), and [generator](scripts/build_sata.py). The RP2040 module still comes from the pinned ISM KiCad library. The workflow records the exact shared library, build helper, Pico SDK, and KiCad container revisions. CAD comparison allows for the project-local SATA library name and generated metadata. Mechanical comparison allows STL facet ordering differences. The source STEP exports are placeholders.

## Layout

| Block | Notes |
|-------|--------|
| Host | USB-C (`J1`) bring-up |
| MCU | RP2040 module (`U1`) — DET / ACT |
| SATA | `ISM_SATA7` (`J2`) — GNDs wired; A/B pairs stubbed |
| Power | `J3` 1×4 drive +5V/GND (+12V external) |
| Shell | Carrier + lid |

## Fab ordering

1. `/usr/bin/python3 storage/sata/scripts/build_sata.py`
2. Upload `storage/sata/fab/ism-sata-gerbers.zip`
3. SMT: CPL + `BOM.csv`
4. `cd storage/sata/shell && ./export.sh`

### Off-board BOM

- Commodity 2.5"/3.5" SATA drive
- M2 screws (4×)
- Optional external +12V for 3.5" spindles

## Flash

```bash
cd storage/sata/firmware
mkdir -p build && cd build && cmake .. && make -j
# copy ism_sata.uf2 to RPI-RP2
```

VID/PID **0x1209 / 0x001E**.

## Steve interface

See `interfaces/sata.yaml`.

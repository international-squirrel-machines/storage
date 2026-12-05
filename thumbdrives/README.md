# ISM Thumb Drives

USB stick board wrapping commodity SPI NOR flash. The firmware currently provides USB bring-up and a flash startup check; USB mass storage is tracked in #225. Original International Squirrel Machines design.

Generate: `PYTHONPATH=scripts python3 scripts/build_thumbdrives.py` — **ERC 0 / DRC 0**.

## Layout

| Block | Notes |
|-------|--------|
| Host | USB-C (`J1`) bring-up |
| MCU | RP2040 module (`U1`) — SPI master / MSC controller |
| Media | Winbond **W25Q32JVSS** SOIC-8 (`U3`, LCSC **C82307**) |
| Shell | Stick body + end cap |

## Fab ordering

1. `PYTHONPATH=scripts python3 scripts/build_thumbdrives.py`
2. Upload `thumbdrives/fab/ism-thumbdrives-gerbers.zip`
3. SMT: CPL + `BOM.csv`
4. `cd thumbdrives/shell && ./export.sh`

### Off-board BOM

- M2 screws (4×)

## Flash

```bash
cd thumbdrives/firmware
mkdir -p build && cd build && cmake .. && make -j
# copy ism_thumbdrives.uf2 to RPI-RP2
```

VID/PID **0x1209 / 0x001A**.

## Steve interface

See `interfaces/thumbdrives.yaml`. At boot the firmware reads the W25Q32JV JEDEC ID. A short pulse each second means the expected ID (`EF 40 16`) was read. A steady LED means the check failed. USB bring-up continues in either case.

## Related

- [#53](https://github.com/squirelworks/international-squirrel-machines/issues/53) · umbrella [#49](https://github.com/squirelworks/international-squirrel-machines/issues/49)
- Follow-ups: [#225](https://github.com/squirelworks/international-squirrel-machines/issues/225)

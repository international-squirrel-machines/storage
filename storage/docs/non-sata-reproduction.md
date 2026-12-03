# Non-SATA storage reproduction

Flash Cards, IDE, NVMe, SCSI, and Thumbdrives were imported from [squirelworks/international-squirrel-machines at `98f5c515602d6a5f3428cb543b7c2596f46ca887`](https://github.com/squirelworks/international-squirrel-machines/tree/98f5c515602d6a5f3428cb543b7c2596f46ca887/storage). The destination `main` before these checks is `44e5010879326200b859105a4996c6f462c3ec9a`. All five tracked device subtrees matched the source before adding the generators and workflow.

In GitHub Actions, **Non-SATA storage device parity** records both checkout revisions and uploads both sets of results as `non-sata-storage-cad-parity`, `non-sata-storage-firmware-parity`, and `non-sata-storage-mechanical-parity`. Each job checks all five variants. The workflow pins the ISM hardware build tools, ISM KiCad library, and Pico SDK by exact commit.

- CAD runs in the official KiCad 8.0.9 container pinned by digest. The shared build-tools helper normalizes stock symbol pin-token whitespace for both builds. The check runs each device generator, compares ERC and DRC reports, and verifies the Gerber, drill, BOM, and placement exports.
- Firmware compares UF2 bytes from successive clean builds using the same paths and Pico SDK defaults.
- Mechanical runs each existing OpenSCAD exporter and compares STL and STEP outputs. The original STEP exports are approximate scaffolds containing the origin point. The STL files contain the generated enclosure geometry.

The source IDE and SCSI boards stub their parallel data buses. Source NVMe PCIe and bridge ASIC integration remain follow-up work. This check preserves the source behavior and tests output reproducibility.

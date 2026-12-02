# Storage range — build vs wrap

| Variant | Decision | ISM-original hardware |
|---------|----------|------------------------|
| Flash cards | **Wrap** | microSD reader |
| Thumb drives | **Wrap** | USB-MSC stick board + shell |
| NVMe | **Wrap** | M.2 Key-M carrier / enclosure |
| IDE | **Wrap** | PATA carrier + enclosure |
| SCSI | **Wrap** | SCSI carrier + enclosure |
| SATA | **Wrap** | SATA carrier + enclosure (this PR) |
| Squirrel-ROM | **Both variants** | [Optical media and ROM cartridge adapters](../squirrel-rom/README.md) |
| Squirrel-Floppy | **Both variants** | [Physical floppy and flash-backed emulation adapters](../squirrel-floppy/README.md) |

See research plan C2 on [#49](https://github.com/squirelworks/international-squirrel-machines/issues/49).

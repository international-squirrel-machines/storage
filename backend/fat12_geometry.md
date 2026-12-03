# Inspect FAT12 volume geometry

`inspect_fat12_geometry(source, generation)` reads LBA 0 through a mounted `BlockMedia`. Pass a floppy image or a view that starts at the FAT volume's boot sector. Returned offsets are relative to that volume. The probe checks the DOS boot signature, BIOS Parameter Block sector and cluster geometry, mounted capacity, and whether each FAT can encode the declared clusters. The inspector limits clusters to 32 KiB for FAT compatibility. FAT12 detection uses the computed cluster count. The advisory filesystem name is ignored.

Invalid geometry raises `Fat12FormatError`. Ejection, replacement, and read failures retain the block backend's `MediaError` contract. This is a single-sector geometry probe. It does not read allocation tables or directories, verify stored files, repair media, or operate a physical drive.

[Microsoft FAT filesystem specification, version 1.03](https://cscie92.dce.harvard.edu/fall2025/Microsoft%20Extensible%20Firmware%20Initiative%20FAT32%20File%20System%20Specification%2C%20Version%201.03%2C%2020001206.pdf)


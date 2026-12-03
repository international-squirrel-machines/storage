# Inspect FAT12 root directory entries

Call `list_fat12_root(source, generation)` on a mounted `BlockMedia` view that starts at the FAT12 boot sector. The function validates the boot geometry, then reads the fixed root directory one sector at a time. It stops at the first end marker or the declared root-entry count.

The result lists live files and directories in disk order, with their short names, attributes, starting cluster, and stored file size. It skips deleted slots, volume labels, and VFAT long-name metadata. Short names use CP437 by convention. Images written with a different OEM code page may display different characters. The reader preserves the short-name case stored on disk and ignores case flags.

The scanner does not walk subdirectories or cluster chains, reconstruct long names, extract files, or validate file contents. Cluster and size fields are reported as stored. I/O and generation errors follow the block-media contract. The adapter receives only read operations.

[Microsoft FAT filesystem specification, directory entries](https://cscie92.dce.harvard.edu/fall2025/Microsoft%20Extensible%20Firmware%20Initiative%20FAT32%20File%20System%20Specification%2C%20Version%201.03%2C%2020001206.pdf#page=23)

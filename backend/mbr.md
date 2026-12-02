# Legacy MBR inspection

`read_mbr(source, generation)` reads the four primary slots from LBA 0 of a mounted `BlockMedia`. It returns occupied slots in table order, with their type, starting LBA, and length measured in the adapter's logical blocks. A primary extended partition is reported as a container. The reader leaves it to the caller to interpret the filesystem or traverse any extended records.

A malformed signature, overlap, out-of-range entry, or protective GPT entry raises `MbrFormatError`. Mount and read failures retain the block backend's `MediaError` contract. The function performs read-only inspection of known legacy-partitioned inputs.

[UEFI specification, legacy MBR layout](https://uefi.org/specs/UEFI/2.11/05_GUID_Partition_Table_Format.html#legacy-master-boot-record-mbr)

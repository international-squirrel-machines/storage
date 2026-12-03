# Inspect a cooked optical image

`inspect_iso_volume(source, generation)` reads ISO 9660 primary volume metadata through a mounted `BlockMedia` exposing 2,048-byte cooked sectors. It returns the primary identifier, filesystem logical geometry, and source descriptor sector. Inspect an optical mount before choosing a filesystem reader or comparing a captured volume with its original.

The reader checks the volume descriptor signature and terminator, both recorded byte orders, and the declared size against the selected media. It examines at most 128 descriptor sectors. Version 2 enhanced descriptors are skipped while looking for the terminator. The reader does not mount filesystems or interpret alternate directory trees, audio, raw tracks, or sessions.

[ECMA-119, volume descriptor layout](https://ecma-international.org/publications-and-standards/standards/ecma-119/)

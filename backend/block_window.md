# Block windows

`BlockWindow(source, generation, start_lba, count)` exposes part of a mounted `BlockMedia` through the same interface. A caller can pass a known partition or other extent to a filesystem implementation while keeping both the partition table and adjacent extents outside its logical address range. A window uses the backing logical block size and write privileges. Its flush commits any pending work on the backing device, with that adapter's existing flush guarantees.

Capture the current generation from `source.media()` before creating the window. If the backing medium is ejected or replaced, discard the old window and build a new one from the new generation. A window has no lifecycle controls of its own.

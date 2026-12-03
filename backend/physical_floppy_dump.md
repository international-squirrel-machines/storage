# Physical floppy dump adapter

`FilePhysicalFloppy` lets host tools inspect an existing raw dump from a physical disk through the shared `BlockMedia` interface. An image is a nonempty regular file containing whole 512-byte sectors. Capacity comes from file size. This adapter works on logical sectors, without interpreting track layouts, filesystem contents, or flux recordings.

`select_image(path)` snapshots the dump. Further file changes appear after reselection. Invalid geometry and filesystem failures retain the current mount. A successful replacement gives callers a new generation. Valid write requests fail with `read_only`, and flush validates the generation without touching the file.

```python
from storage.backend.file_physical_floppy import FilePhysicalFloppy

device = FilePhysicalFloppy()
media = device.select_image("floppy.img")
first_sector = device.read(media.generation, 0, 1)
device.eject(media.generation)
```

The existing in-memory `PhysicalFloppy` remains available for modelling writable disks and write-protection behavior. Direct drive access would require a separate transport and compatibility work.

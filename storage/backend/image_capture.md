# Logical image capture

Use `capture_image(device, generation)` for a SHA-256 digest of the mounted logical blocks. Pass an open binary sink as the third argument to copy those same bytes and compute the digest in one pass. `chunk_blocks` sets the maximum number of blocks requested per read and defaults to 64. The returned record also identifies the generation, block size, and block count.

The device only needs the shared `BlockMedia` interface. Capture reads the currently visible logical data, including buffered writes if the adapter exposes them. It neither flushes media nor changes the mount. The caller owns the destination, including its position, closing, and durability. Discard a partial destination after an exception. Short reads and short or failed sink writes report `io_error`. A stale generation or a transport-specific read failure propagates from the mounted adapter.

```python
from storage.backend.file_read_only import FileRomCartridge
from storage.backend.image_capture import capture_image

device = FileRomCartridge()
media = device.select_image("cartridge.img")
with open("cartridge-copy.img", "xb") as destination:
    captured = capture_image(device, media.generation, destination)
print(captured.sha256)
```

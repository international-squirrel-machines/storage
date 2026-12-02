# Squirrel-Floppy

[#59](https://github.com/squirelworks/international-squirrel-machines/issues/59) covers both physical media and disk-image emulation behind the [shared block-media backend](../backend/README.md).

- **Physical 3.5-inch disk reader.** Wrap a donor drive in an ISM enclosure and use a controller and host connection matched to the drive. This preserves access to real media. It depends on donor supply, donor dimensions, and verification of the disk formats the controller can actually read.
- **Flash-backed drive emulator.** Design a 3.5-inch-bay unit that presents an agreed legacy drive interface to the host and uses flash-backed disk images. This removes the donor mechanism and shifts technical risk to timing, host compatibility, image selection, and write behavior.

The in-memory adapters model physical write protection and the currently selected emulated image. Reference hosts and supported formats are still needed for device transport work. Validate the physical version with known-good media and a read-back comparison. Validate the emulator with a known disk image on the reference host and check that any writes survive a power cycle if writes are in scope.

See the [storage umbrella research brief](https://github.com/squirelworks/international-squirrel-machines/issues/49) and [ECMA-147](https://ecma-international.org/publications-and-standards/standards/ecma-147/).

# Squirrel-ROM

Product definition is open under [#58](https://github.com/squirelworks/international-squirrel-machines/issues/58). The two options serve different users.

- **USB optical drive enclosure.** Wrap a donor CD-ROM drive in an ISM enclosure. Capacity follows the supported disc format, and the host sees the optical device through a compatible USB bridge. This is the shorter route if Squirrel-ROM is meant to read existing optical discs. It depends on a selected donor mechanism, compatible bridge, and measured mounting and power requirements.
- **Parallel ROM cartridge reader.** Build a keyed cartridge and USB reader around a selected parallel ROM family. Capacity follows the chosen part and address width. This gives ISM its own cartridge format and requires more work on the connector, voltage compatibility, read path, and host integration. The initial scope would read programmed media.

Confirm the intended media and host interface before freezing the enclosure or PCB. For the optical option, verify disc enumeration and an image read against a known-good disc. For the cartridge option, compare a complete read against a reference image and verify the missing-cartridge response.

See the [storage umbrella research brief](https://github.com/squirelworks/international-squirrel-machines/issues/49) and [ECMA-130](https://ecma-international.org/publications-and-standards/standards/ecma-130/).

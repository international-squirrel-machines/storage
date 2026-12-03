# Squirrel-ROM

[#58](https://github.com/squirelworks/international-squirrel-machines/issues/58) covers two read-only variants behind the [shared block-media backend](../backend/README.md).

- **USB optical drive enclosure.** Wrap a donor CD-ROM drive in an ISM enclosure. Capacity follows the supported disc format, and the host sees the optical device through a compatible USB bridge. The adapter exposes cooked data sectors from existing optical discs. It depends on a selected donor mechanism, compatible bridge, and measured mounting and power requirements.
- **Parallel ROM cartridge reader.** Build a keyed cartridge and USB reader around a selected parallel ROM family. Capacity follows the chosen part and address width. This gives ISM its own cartridge format and requires more work on the connector, voltage compatibility, read path, and host integration. The initial scope would read programmed media.

The in-memory optical and cartridge adapters are the first increment. Device transport selection and physical validation are future work. For optical transport, verify disc enumeration and an image read against a known-good disc. For cartridge transport, compare a complete read against a reference image and verify the missing-cartridge response.

See the [storage umbrella research brief](https://github.com/squirelworks/international-squirrel-machines/issues/49) and [ECMA-130](https://ecma-international.org/publications-and-standards/standards/ecma-130/).

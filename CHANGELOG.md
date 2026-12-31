# Changelog

## 0.2.0 — 2026-12-31

- Added one packet contract page per opcode and direction: 185 S2C + 123 C2S.
- Added compact `opcode / field` schemas to every page and a consolidated
  `docs/packets/SCHEMAS.md`.
- Extracted 237 C++/Delphi reference layouts and 41 nested types covering 99
  catalog codes.
- Extracted direct handler reads for 176 defined handlers; 133 S2C pages have
  observed reads.
- Decompiled the current client with Ghidra 12.2 and compared dispatcher cases
  and direct handler reads with the primary build.
- Added English documentation, documentation index, licenses and contribution
  policies.
- Removed local paths, C source files and C code examples from the published
  tree.

## 0.1.0 — 2026-12-30

- Initial protocol atlas: 270 opcodes, S2C/C2S catalogs, transport and pipeline
  guides, reviewed formats, CLI and tests.

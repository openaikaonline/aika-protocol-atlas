# AIKA Protocol Atlas

[![CI](https://github.com/openaikaonline/aika-protocol-atlas/actions/workflows/ci.yml/badge.svg)](https://github.com/openaikaonline/aika-protocol-atlas/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![License: MIT OR Apache-2.0](https://img.shields.io/badge/license-MIT%20OR%20Apache--2.0-blue.svg)](LICENSE-MIT)
[![Data: Markdown + JSON](https://img.shields.io/badge/data-Markdown%20%2B%20JSON-2f6f4e.svg)](docs/INDEX.md)

> **Unofficial project.** Not affiliated with, endorsed by, or sponsored by the
> game's publisher or developers. Game names are trademarks of their owners.

An evidence-based protocol atlas for the AIKA Online client: **270 opcodes**,
**308 packet pages**, field layouts, sizes, directions, handlers, sender
functions, raw offset reads and documented confidence levels.

> **No game assets or binaries included.** This repository contains **zero**
> game executables, DLLs, decompiled C source, key tables, textures, meshes or
> other copyrighted data. It is intended for education, preservation and
> interoperability. Anti-cheat, protection bypasses and cracks are out of scope.

## What this project answers

For each opcode and direction:

1. **Where is it used?** S2C dispatch route/handler or C2S sender functions.
2. **What is the size?** Proven total, reference total, or observed lower bound.
3. **What does the body look like?** Compact text schema, detailed template,
   field table, nested structures and raw handler reads.
4. **How strong is the evidence?** Client-proven, partial, reference-only or
   unmapped — never hidden behind a confident-sounding field name.

The project turns static analysis into a reviewable data set and Markdown
documentation that can be rebuilt and verified with a small Python CLI.

## Highlights

| Area | Result |
| --- | --- |
| Opcodes cataloged | **270** unique codes |
| Client receive paths (S2C) | **185**: 140 main switch, 42 pre-filter, 3 dedicated/login |
| Client send paths (C2S) | **123** across 300 proven send sites |
| Bidirectional codes | **38** |
| Individual packet pages | **308**: 185 S2C + 123 C2S |
| Reviewed payload formats | **8**, plus the shared frame |
| Extracted reference layouts | **237** (54 C++, 183 Delphi) covering 99 catalog codes |
| S2C pages with direct handler reads | **133** |
| Pages still without body or reads | **143** (explicit gaps, not empty bodies) |
| Current-build reanalysis | Same 140 dispatcher cases and identical direct reads for 176 defined handlers |

The detailed breakdown is in the [packet index](docs/packets/README.md) and
[sources and method](docs/05-SOURCES-AND-METHOD.md).

## Quick start

Requirements: Python 3.11 or newer. No third-party packages.

```powershell
python tools\atlas.py verify
python tools\atlas.py build
python tools\atlas.py list --direction s2c --route main_switch
python tools\atlas.py list --with-format
python tools\atlas.py show 0x0f86
python tools\atlas.py show 3974 --json
python tools\atlas.py format chat-0f86-s2c
```

`verify` checks the catalog counts, format invariants, generated documents and
all 308 packet pages. `build` regenerates:

- `docs/S2C.md`, `docs/C2S.md`, `docs/FORMATS.md`;
- `docs/packets/README.md`, `docs/packets/SCHEMAS.md` and 308 packet pages.

Run the tests with:

```powershell
python -m unittest discover -s tests -v
```

## Packet contracts

Every packet page contains a compact, C-free block in this form:

```text
opcode 0x0F86
direction s2c
size 168 bytes
body 156 bytes
field 0x0C ChatType - u8
field 0x0D Unknown13 - u8
field 0x0E SubType - u16
field 0x10 Reserved10 - bytes(4)
field 0x14 Color - u32
field 0x18 Nickname - string(16)
field 0x28 Message - string(128)
```

Another example — the 16-byte C2S login request:

```text
opcode 0x0086
direction c2s
size 16 bytes
body 4 bytes
field 0x0C AccountRef - u32
```

Conventions:

- offsets are absolute in the decrypted packet; the common 12-byte header is not
  repeated in each field list;
- `field <offset> <name> - <type>` is the compact field syntax;
- `string(N)` means N bytes of fixed-size text, `bytes(N)` a reserved block;
- `size unknown (at least N bytes)` is a lower bound from observed reads, not a
  total size;
- evidence labels in the detailed pages are `client`, `reference`,
  `client+reference` and `derived`.

Start at the [packet index](docs/packets/README.md), browse all
[compact schemas](docs/packets/SCHEMAS.md), or open a complete example such as
[chat 0x0F86](docs/packets/s2c/0x0f86.md).

## Evidence model

The project keeps three questions separate: direction, name and layout.

| Layer | Meaning | Current coverage |
| --- | --- | --- |
| Reviewed template | Field-level evidence from client and/or a named reference | 8 payload formats |
| Reference layout | C++ or Delphi server structure; a hypothesis until checked | 57 pages |
| Direct handler reads | Offsets accessed directly by the S2C handler, no invented names | 133 pages |
| Unmapped | No layout or read found yet; documented as a gap | 143 pages |

Reference sources sometimes disagree. Those conflicts are preserved. Examples:

- `0x0082`: C++ has 28 bytes, Delphi has 25;
- `0x0603`: a Delphi alias points to a 336-byte character-list packet while C++
  has a 28-byte character-delete packet;
- `0x0108`: the reference has 24 bytes, but the client reads up to 40 bytes;
- `0x0F86`: the client reads a subtype WORD at `+0xE` where the reference layout
  has reserved bytes.

Reference names such as `T*Packet` and `TSend*` are hypotheses, not symbols
exported by the client. `CONFIRMED-STATIC(dispatch)` means an opcode reaches a
handler; it does not mean the whole packet is understood.

## Current-build comparison

The primary analysis build has SHA-256
`6C4721273C1387319E31F9B74D7314C66CA017C100173DD5EE34C5CA993CD1B1`. A second
client executable, current at analysis time, has a different hash. It was
decompiled with **Ghidra 12.2 headless** (`ExportDecompiled.java`) and compared
with the primary build. The committed report in
[`data/build_comparison.json`](data/build_comparison.json) shows:

- dispatcher `FUN_004bfc40`: **140 cases** in both builds, with equal case sets;
- **176 handlers** with a direct definition: same handler symbols;
- **176 handlers** with **identical direct accesses** (offset, size, type, use);
- no differences in the compared layer.

This reduces uncertainty about dispatch and direct access. It does not prove
that every payload, delegated function or game rule is identical. No game
executable is redistributed here.

## Documentation

The full documentation hub is [docs/INDEX.md](docs/INDEX.md).

| Document | Purpose |
| --- | --- |
| [Getting started](docs/00-GETTING-STARTED.md) | Protocol basics, examples and study path |
| [Transport](docs/01-TRANSPORT.md) | Stream, header, transform, checksum and limits |
| [S2C dispatch](docs/02-S2C-DISPATCH.md) | Receive pipeline, routes and handler selection |
| [C2S sending](docs/03-C2S-SEND.md) | Send pipeline, opcode proof and C2S caveats |
| [Glossary](docs/04-GLOSSARY.md) | Terms used by the project |
| [Sources and method](docs/05-SOURCES-AND-METHOD.md) | Provenance, evidence rules, conflicts and limits |
| [Roadmap](docs/06-ROADMAP.md) | Remaining work and validation priorities |
| [Packet index](docs/packets/README.md) | One-page-per-packet index with coverage |
| [Compact schemas](docs/packets/SCHEMAS.md) | All packet contracts in short `field` syntax |
| [Known formats](docs/FORMATS.md) | Reviewed layouts and per-field evidence |
| [S2C catalog](docs/S2C.md) · [C2S catalog](docs/C2S.md) | Complete code tables and plain-text maps |

## Data snapshots

| File | Contents |
| --- | --- |
| [`data/opcodes.json`](data/opcodes.json) | 270 opcodes with direction evidence, handlers, senders and counts |
| [`data/formats.json`](data/formats.json) | 8 reviewed payload formats plus the common frame |
| [`data/client_reads.json`](data/client_reads.json) | Direct offset reads for build `6c472127` |
| [`data/client_reads_cf0a413c.json`](data/client_reads_cf0a413c.json) | Direct offset reads for the current decompiled build |
| [`data/reference_structs.json`](data/reference_structs.json) | 237 C++/Delphi reference layouts and 41 nested types |
| [`data/build_comparison.json`](data/build_comparison.json) | Dispatcher and handler-read comparison report |
| [`data/sources.json`](data/sources.json) | Provenance, artifact names and hashes |

No local paths, machine names, credentials or game files are included.

## Repository layout

```text
.
├── README.md
├── LICENSE-MIT, LICENSE-APACHE
├── CONTRIBUTING.md, SECURITY.md, CODE_OF_CONDUCT.md
├── data/                  JSON snapshots (catalog, formats, reads, references)
├── docs/                  Manuals, indexes and generated references
│   └── packets/           308 packet pages + index + compact schemas
├── tools/                 Standard-library Python generators and validators
└── tests/                 Offline tests over committed snapshots
```

## Relation to sibling projects

- **[aika-toolkit](https://github.com/openaikaonline/aika-toolkit)** inspects
  and converts client assets (textures, meshes, animations, tables, maps). It is
  not a network protocol decoder; this atlas covers the protocol layer.
- **[aika-runtime](https://github.com/openaikaonline/aika-runtime)** provides an
  in-process runtime, Lua sandbox and Winsock observation. Its `net.send` /
  `net.recv` events expose the opcode and the **payload after the 12-byte
  header**, capped at 4096 bytes. The runtime is the natural path for future
  dynamic validation, but in-game validation of that subsystem remains pending
  upstream.

Runtime conversion formula: `lua_index = packet_offset - 0x0C + 1`. See
[getting started](docs/00-GETTING-STARTED.md) (section 7) and the
magic-prefix caveat in
[sources and method](docs/05-SOURCES-AND-METHOD.md) (section 7).

## Regenerating from source

The committed snapshots are enough for a normal docs build. Optional extractors
take explicit input paths and do not assume a personal workspace layout:

```powershell
python tools\extract_client_reads.py --source path\to\AIKA.c
python tools\extract_reference_structs.py --cpp-dir path\to\GameServer --delphi-src path\to\Src
python tools\compare_builds.py --old-decomp path\to\old\AIKA.c --current-decomp path\to\current\AIKA.c --current-exe path\to\AIKA.exe
```

After updating data, run `python tools\atlas.py build`,
`python tools\atlas.py verify`, and the test suite. See
[sources and method](docs/05-SOURCES-AND-METHOD.md) (section 8).

## Contributing and security

Contributions are welcome if they add evidence, correct data or improve the
generators. Do not submit game files, decompiled source, key tables, local paths
or cheat/bypass material. Read [CONTRIBUTING.md](CONTRIBUTING.md) and
[SECURITY.md](SECURITY.md). Community participation follows the
[Code of Conduct](CODE_OF_CONDUCT.md).

## License

Dual-licensed under either of:

- [MIT License](LICENSE-MIT)
- [Apache License 2.0](LICENSE-APACHE)

at your option. Game names and any referenced third-party projects remain the
property of their respective owners.

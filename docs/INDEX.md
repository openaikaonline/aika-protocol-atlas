# Documentation index

## Start here

| Document | Purpose |
| --- | --- |
| [Getting started](00-GETTING-STARTED.md) | Packets, S2C/C2S, a login example, field schemas and a study path |
| [Transport](01-TRANSPORT.md) | TCP stream, magic prefix, 12-byte header, transform and checksum |
| [S2C dispatch](02-S2C-DISPATCH.md) | How the client receives, validates, decrypts and dispatches a packet |
| [C2S sending](03-C2S-SEND.md) | How the client builds, frames and sends messages |
| [Glossary](04-GLOSSARY.md) | Terms used throughout the project |
| [Sources and method](05-SOURCES-AND-METHOD.md) | Evidence, build comparison, divergences and limitations |
| [Roadmap](06-ROADMAP.md) | Remaining work and validation priorities |

## Packet reference

| Document | Purpose |
| --- | --- |
| [Individual packet pages](packets/README.md) | Index of all 308 pages: 185 S2C + 123 C2S |
| [Compact schemas](packets/SCHEMAS.md) | Every packet in `opcode / direction / size / field` form |
| [Known packet formats](FORMATS.md) | Reviewed field layouts with evidence per offset |
| [S2C catalog](S2C.md) | 185 receive codes, handlers and a plain-text dispatch map |
| [C2S catalog](C2S.md) | 123 send codes, sender functions and a plain-text send map |

Packet pages are available in two directories:

- [`packets/s2c/`](packets/s2c/) — server-to-client contracts;
- [`packets/c2s/`](packets/c2s/) — client-to-server contracts.

A bidirectional opcode has one page in each directory because the two directions
can describe different packets with the same number.

## Data snapshots

| File | Contents |
| --- | --- |
| [`opcodes.json`](../data/opcodes.json) | 270 opcodes with direction evidence, handlers, senders and counts |
| [`formats.json`](../data/formats.json) | Reviewed field layouts and evidence per field |
| [`client_reads.json`](../data/client_reads.json) | Direct message-offset reads extracted from 176 handlers (build `6c472127`) |
| [`client_reads_cf0a413c.json`](../data/client_reads_cf0a413c.json) | The same extraction for the current decompiled build |
| [`reference_structs.json`](../data/reference_structs.json) | Extracted C++ and Delphi reference layouts and nested types |
| [`build_comparison.json`](../data/build_comparison.json) | Comparison of the two decompiled builds |
| [`sources.json`](../data/sources.json) | Source registry, hashes and provenance |

## Tools

| File | Purpose |
| --- | --- |
| [`atlas.py`](../tools/atlas.py) | Query the catalog, validate data and regenerate catalog/format docs |
| [`build_packets.py`](../tools/build_packets.py) | Generate the 308 packet pages, packet index and compact schemas |
| [`extract_client_reads.py`](../tools/extract_client_reads.py) | Extract direct message-offset accesses from a Ghidra `AIKA.c` |
| [`extract_reference_structs.py`](../tools/extract_reference_structs.py) | Extract reference layouts from supplied C++ and Delphi source trees |
| [`compare_builds.py`](../tools/compare_builds.py) | Compare dispatcher cases and handler reads between two decompiled builds |

## Licenses and project policies

- [MIT license](../LICENSE-MIT)
- [Apache License 2.0](../LICENSE-APACHE)
- [Contributing](../CONTRIBUTING.md)
- [Security policy](../SECURITY.md)
- [Code of conduct](../CODE_OF_CONDUCT.md)
- [Project README](../README.md)

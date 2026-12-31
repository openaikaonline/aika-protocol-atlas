# Sources, method and limits

## 1. Scope

For the decompiled build `6c472127`, the project answers:

- which codes the client receives (S2C), sends (C2S), or both;
- which route/handler or sender function each code has;
- how each opcode and direction looks as a page: quick facts, size, header,
  fields and template;
- which payload formats can be described, and with what confidence.

For the current decompiled build `cf0a413c`, the project compares the dispatcher
and direct handler reads at the layer described in section 3.

This is not a server emulator, not a modified client, and it does not execute
game functions. The base evidence is **static**. No game executables, assets,
dumps or key tables are distributed in this repository.

## 2. Sources used

| Source | Kind | Use |
| --- | --- | --- |
| Decompiled client, build `6c472127` | Primary static analysis | Dispatch map, handlers, senders, direct offset reads |
| Decompiled client, current build `cf0a413c` | Primary static analysis | Comparison of dispatcher cases and direct handler reads |
| Reconciled opcode catalog | Derived static analysis | Snapshot in `data/opcodes.json`; 270 final entries |
| Community C++ reference server (`cpp-aspnet`) | Reference server | Names, types and packed layout sizes; not client proof |
| Community Delphi reference server (`delphi-clean`) | Reference server | Field and type data for 184 code records; not client proof |
| `aika-runtime` | Related project | Independent Rust codec, stream decoder and instrumentation |
| `aika-toolkit` | Related project | Asset conversion; not used as a protocol source |

`data/sources.json` records the source registry and hashes. Key artifact hashes:

| Artifact | SHA-256 |
| --- | --- |
| Analyzed `AIKA.exe` (build `6c472127`) | `6c4721273c1387319e31f9b74d7314c66ca017c100173dd5ee34c5ca993cd1b1` |
| `AIKA.c` decompiled from `6c472127` | `71e2fbf298159d906751add25cc59d253f9f7bf924553912eb79511151046840` |
| Current `AIKA.exe` | `cf0a413c0f70ef7b0e9a9be536547e25c545dc2a9c2d057d75782c05010a3316` |
| Current `AIKA.c` decompiled | `30733069e86231164480a25fd2ef63a6ba5e35a5687fec3f24af8bb9c81e286d` |
| Reconciled input catalog | `8d122d444c71d71078ffc6bdc2bedeb081aeacb9286439f2f0cfa1a1114137f3` |
| C++ reference `Packets.h` | `d394db90ae9a51733922771a4b71c8e370c74ebd8b9c69d857a2450af443a6f0` |
| Delphi reference `Packets.pas` | `ddf5b1057129c105889f452b81d4c5c8e7d4d617efadb9687da62d5a0fffbc05` |

## 3. Reanalysis of the current client with Ghidra

The original analysis build is `6C472127...`. The current client has a different
hash. During version 0.2 the current executable was decompiled with **Ghidra
12.2-20261016 headless**, using `analyzeHeadless.bat` and the
`ExportDecompiled.java` script. The export completed with 9,933 functions and no
script failures.

Comparison data in `data/build_comparison.json`:

- the game dispatcher is still `FUN_004bfc40` and has the **same 140 cases** as
  the analyzed build;
- the **176 S2C opcodes** whose handler has a direct definition in the
  decompiled source use the **same handler symbols** in both builds;
- direct accesses extracted from those 176 handlers are **identical** in both
  builds (same offsets, sizes, types and use);
- two opcodes (`0x0F60` and `0x0F7E`) still have no direct handler definition
  captured by the extractor.

This is strong evidence that switch numbering, handler selection and direct
accesses did not change between builds. It does **not prove** that every payload,
delegated function or game rule is the same. The executable and backup hashes
still differ from `6C472127...`, and the current decompiled output is about
254 KB larger. Real capture and semantic validation remain pending.

## 4. Count reconciliation

Two catalog versions exist in the source workspace:

- a root catalog artifact with **284** entries;
- the final reconciled catalog with **270** entries.

The atlas uses the final reconciled set, which includes `counts`,
`receive_dispatch_sites`, `send_site_count`, `send_functions` and
`send_evidence_lines`. The 284-entry version was not mixed in.

Final counts checked by `tools/atlas.py verify`:

```text
140 main switch (140 handlers)
+ 42 pre-filter (35 direct handlers)
+  1 extra 0x0132
+  2 login 0x0082/0x0086
= 185 S2C

123 C2S (300 sites with opcode in 193 functions)

185 + 123 - 38 bidirectional = 270 unique opcodes
```

The catalog found 503 send sites in total; 203 did not have an opcode extracted
with the same evidence.

## 5. Evidence layers

The catalog keeps the classification from the original analysis:

- `CONFIRMED-STATIC(dispatch)`: proven S2C dispatch in the client;
- `CONFIRMED-STATIC(send-structure)`: proven send site with opcode;
- `CONFIRMED-STATIC(dispatch+send)`: both;
- reference names: always hypotheses.

In reviewed formats, each field has its own source:

- `client`: offset/size read in the decompiled client;
- `reference`: comes from a reference server and needs client confirmation;
- `client+reference`: both agree on the offset (the name can still come from the
  reference);
- `derived`: arithmetic completion, such as padding to close a DWORD.

Packet pages keep independent layers:

1. **reviewed template** (`data/formats.json`): 8 payloads with evidence per
   field — seven with client evidence, including partial `0x0108` and `0x0082`,
   and one reference-only (`0x031D`);
2. **reference layout** (`data/reference_structs.json`): 237 layouts extracted
   from C++ (54) and Delphi (183), covering 99 catalog codes across 57 pages;
3. **direct handler reads** (`data/client_reads.json`): offsets accessed
   directly through the last message parameter of 176 defined handlers; 133 S2C
   pages have at least one read. The extractor does not assign field names;
4. **unmapped remainder**: 143 pages currently have no template, reference or
   direct read for the body.

Reference field names preserve the spelling from their source project. The
C++ records are largely English; some Delphi record fields and local names are
Portuguese. They are data identifiers, not documentation language.

Reference conflicts stay visible. For example:

- `0x0082`: C++ has 28 bytes and Delphi has 25; C++ is used as the primary
  reference and the page shows the divergence;
- `0x0603`: the Delphi alias points to `TSendToCharListPacket` (336 bytes),
  while C++ has `PacketCharacterDelete` (28 bytes); the alias is treated as
  suspicious and C++ is primary;
- `0x0108`: the reference has 24 bytes, but the client reads up to 40 bytes; the
  page warns that the reference does not cover the observed payload;
- `0x0F86` (chat): the client reads a byte at `+0xC` and a WORD at `+0xE`; the
  reference uses a WORD enum at `+0xC` and reserved bytes where the client reads
  the subtype. The reviewed layout follows the client and records the conflict.

Other examples:

- `0x0086` has a C2S login send and S2C error handling; the roles differ;
- `0x0301` has an S2C handler in the client while the C++ reference treats it as
  C2S movement. The direction semantics were not forced.

## 6. Not yet validated

- Real traffic capture or breakpoints in the client. All evidence is static.
- Confirmation that complete payloads and delegated functions are identical in
  the current build. Dispatch and direct reads were compared, but the executable
  hash differs.
- Layout for most codes: 143 pages have no mapped body or direct read. Only 8
  payloads have a reviewed template and 57 pages have some reference layout.
- The direct-read extractor only records accesses written directly in the
  handler. Copy loops, helpers called with a pointer and indirect reads can be
  missing.
- Business meaning of opcodes. Reference names are hypotheses.
- Complete semantics of `Index` and `Time`.
- In-game validation of the `aika-runtime` network subsystem.
- The 512-byte transform table is not distributed here; the runtime has a
  default and supports an external table.

## 7. Runtime integration

`aika-runtime` is the most direct path to future validation:

1. the IAT hook observes `WSOCK32!recv`, `send`, `connect` and `closesocket`;
2. the stream decoder reassembles and decrypts frames;
3. each frame produces `net.recv` or `net.send`;
4. in Lua, `event.opcode` is `Code`; `event.data` is the **payload after the
   header** (capped at 4096 bytes); `event.size` is the size of `data`;
5. the development module `network-monitor` already logs these events.

Convert an absolute atlas offset to a Lua index in `event.data`:

```text
lua_index = packet_offset - 0x0C + 1
```

**Found caveat:** in `crates/aika-runtime/src/instrumentation/network.rs`, the
`recv` decoder is created with `new_without_magic`, while the `send` decoder
expects magic. The comments in `src/net/stream.rs` describe the directions in
the opposite way, and unit tests cover both modes separately. Because in-game
validation is pending, a real capture can fail on the first frame or lose
alignment depending on direction. This is an integration item, not a
reinterpretation of the protocol. The atlas follows the client parser described
in [Transport](01-TRANSPORT.md).

## 8. Regenerating

The committed data is enough for normal docs builds:

```powershell
python tools\atlas.py build
python tools\atlas.py verify
python -m unittest discover -s tests -v
```

The extractors take explicit input paths, so they do not depend on a personal
workspace layout:

```powershell
python tools\extract_client_reads.py --source path\to\AIKA.c
python tools\extract_client_reads.py --source path\to\current\AIKA.c --out data\client_reads_cf0a413c.json
python tools\extract_reference_structs.py --cpp-dir path\to\GameServer --delphi-src path\to\Src
python tools\compare_builds.py --old-decomp path\to\AIKA_6c472127.c --current-decomp path\to\AIKA_cf0a413c.c --current-exe path\to\AIKA.exe
```

When changing the build or counts, update `data/sources.json`, the expectations
in `tools/atlas.py`, and `expected_count` in `tools/build_packets.py`; then
rebuild, verify and read the generated diff.

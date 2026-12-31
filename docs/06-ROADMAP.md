# Technical roadmap

## Delivered in version 0.2

- Normalized catalog of 270 opcodes with observed direction, route/handler,
  senders and classification.
- Explicit reconciliation of catalog versions (284 in the root artifact, 270 in
  the final reconciled artifact).
- Transport, S2C pipeline, C2S pipeline and glossary guides in English.
- Generated S2C/C2S catalogs with plain-text dispatch and send maps.
- 308 individual packet pages: one per opcode and direction, including quick
  facts, size, header, compact schema, detailed template, fields, observed
  handler reads and reference layers. No C source is rendered.
- 8 reviewed payload formats with evidence per field, plus 237 extracted
  reference layouts (54 C++, 183 Delphi) covering 99 catalog codes.
- 133 S2C pages with direct handler reads; raw access offsets are preserved
  without inventing field names.
- Ghidra 12.2 decompilation of the current client and a comparison showing the
  same 140 dispatcher cases and identical direct reads for 176 defined handlers.
- Python CLI, data validation, generated-document verification and a test suite.

## Definition of "mapped" for a packet

A payload format enters `data/formats.json` as `full` or `partial` only when:

1. the direction has dispatch or send evidence in the client;
2. the handler/sender was inspected in the decompiled client;
3. every documented offset has a source and type;
4. total size is known, or the lack of it is explicitly marked as partial;
5. reference evidence used for names or sizes is separated from client
   evidence;
6. the generator validates fields and regenerates the documentation.

## Priorities

### P0 — confirm payloads in the current build

The dispatcher and direct accesses were compared between `6c472127` and
`cf0a413c`, but the executable hash differs and the extraction does not cover
indirect calls. The next step is to inspect the 143 pages without a mapped body
or direct read and turn the raw reads into named, evidence-backed fields.

### P1 — validate capture with the runtime

- Confirm, in a development build, the direction of the magic prefix expected by
  the runtime's `recv` and `send` decoders.
- Capture login and the first game packets; compare opcodes and sizes with the
  catalog.
- Convert the first bytes of `event.data` using `offset - 0x0C`.
- Use loopback captures only as a second view; payloads on the wire are
  transformed.

### P2 — high-value formats

Suggested order for opening handlers in the client and comparing with the
reference data:

1. `0x0082` — close the names of `NationHypothesis`, `ResultCode` and `Value19`.
2. `0x0086` — separate the C2S login request from the S2C error path.
3. `0x0301` and `0x0302` — movement and attack: direction/layout divergence with
   the reference server.
4. `0x0101`, `0x0102`, `0x0103` — entity removal, damage and health/mana.
5. `0x0112`, `0x010D`, `0x010F` — NPC options and effects.
6. `0x031D`, `0x0313`, `0x0314` — use, buy and sell item (C2S).
7. `0x0108` — discover the meaning of the extra fields and the real total size.
8. `0x0F86` — confirm the subtype at `+0xE` and string-length limits.

### P3 — improve extraction

The direct-access extractor already feeds the packet pages. The next gain is to
follow helper calls, copy loops and pointer reads that the current extractor
misses — for example `0x0102`, whose handler delegates reading to another
function, and C2S codes whose send buffer is built by helpers.

## Non-goals

- anti-cheat, packer or protection bypass;
- cheating, bots or fraud;
- modifying the original client;
- redistributing executables, assets, dumps or game keys;
- claiming that a reference name is official without client evidence.

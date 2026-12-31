# C2S sending: how the client builds and sends packets

In this atlas, C2S means a send site whose opcode was statically resolved from
the client. The final catalog has 123 C2S opcodes, with 300 proven send sites in
193 functions. The analysis found 503 sites in total; 203 did not have an opcode
value extracted with the same confidence.

## 1. Main chain

```text
game/UI handler
   |
   |  builds a message in a local buffer
   |  Size@0, Index@4, Code@6, Time@8, payload@12
   v
FUN_0040a270   send wrapper
   |
   v
FUN_00464ee0   framing, ChkSum/Key, transform, copy into the output buffer
   |
   v
FUN_00465150   send loop, partial send and WSAEWOULDBLOCK handling
   |
   v
WSOCK32!send
```

There are also direct calls to `FUN_00464ee0` without the wrapper, for example
the login packet `0x0086` in `FUN_005a6880`. That is why the catalog records
sender functions and evidence lines, not only "who called the wrapper".

## 2. How a send opcode was proven

The static method combines two observations:

1. a call site of `FUN_0040a270` or `FUN_00464ee0` exists;
2. in the lines immediately before it, a write places the opcode in the header
   at `buf+6` — for example combining the opcode with `DAT_0323db80`, a
   constant in `0xNN0000` form, or a direct write of the opcode word.

The final catalog counts 300 sites with an opcode proven by this offset
arithmetic. The earlier heuristic based on textual proximity is not used as the
official count.

## 3. Example: login `0x0086`

On the login connection the client prepares a 16-byte message:

| Offset | Size | Field | Meaning |
| ---: | ---: | --- | --- |
| 0x0C | 4 | `AccountRef` | Client value at `DAT_0319a0cc`; exact account/index meaning is descriptive |

Before framing it sets `Size=0x10`, `Index=0`, `Code=0x0086` and `Time=0`.
Framing overwrites `Time` with the local timer, writes checksum/key and
transforms the words from offset 4. The compact schema is:

```text
opcode 0x0086
direction c2s
size 16 bytes
body 4 bytes
field 0x0C AccountRef - u32
```

The same `0x0086` also appears as S2C in the login dispatcher, with a different
role. The catalog marks it bidirectional to record both pieces of evidence, not
to say they are the same message. See
[the 0x0086 C2S page](packets/c2s/0x0086.md).

## 4. Example: use item `0x031D`

The catalog lists 20 send sites for `0x031D` across 13 functions, including
`FUN_004d97e0`, `FUN_004d9a90` and `FUN_005c7460`. That confirms the C2S
direction.

The 24-byte layout with `TypeSlot`, `Slot` and `Type1` comes from the C++
reference `PacketUseItem`. It stays `reference-only` because the client send
block has not been matched field by field. See
[the 0x031D C2S page](packets/c2s/0x031d.md).

## 5. Care when interpreting direction

Catalog directions are **client-usage evidence**. A code can appear in both
directions because:

- the same number has different roles on different connections, as `0x0086`;
- the client has both receive handling and a send site for the same kind of
  message;
- a reference server can use the same number with another meaning.

`0x0301` is a reminder: the catalog classifies it as S2C because handler
`FUN_0049ec60` exists, while the C++ reference server treats `0x0301` as
incoming C2S movement. The atlas keeps the evidence instead of forcing semantic
agreement; dynamic validation remains the next step.

## 6. Where to look

- [C2S catalog](C2S.md) — all 123 codes, site counts, sender functions and a
plain-text send map;
- [compact schemas](packets/SCHEMAS.md) — one short block per C2S packet;
- [individual packet pages](packets/README.md) — one page per C2S opcode;
- `data/opcodes.json` — fields `send_site_count`, `send_functions` and
`send_evidence_lines` for every opcode;
- [roadmap](06-ROADMAP.md) — how an opaque sender becomes a documented format.

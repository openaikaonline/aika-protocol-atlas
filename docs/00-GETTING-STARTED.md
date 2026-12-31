# Getting started: how to read the AIKA protocol atlas

This guide gives the minimum needed to use the atlas. The goal is to take any
opcode in the catalog and answer: who handles or sends it, what is the size,
which bytes are which, and how strong is the evidence for each claim?

## 1. What a packet looks like

The client and server communicate over **TCP**. TCP is a continuous byte stream:
one read can contain half a message, one message or several messages. The AIKA
protocol solves this with a **frame** that starts with the total message size.

At the start of the game connection stream there is a 4-byte magic prefix.
After it come the frames:

```text
+========+==========+=====+=====+=======+=======+========+==================+
| Size   | ChkSum   | Key |     | Index | Code  | Time   | Payload          |
| u16    | u8       | u8  |     | u16   | u16   | u32    | Size - 12 bytes  |
+========+==========+=====+=====+=======+=======+========+==================+
 0x00     0x02       0x03         0x04    0x06    0x08     0x0C
```

- **Size** — total frame size including the 12-byte header. It is the first
  field read and the only one that is always plaintext together with `ChkSum`
  and `Key`.
- **ChkSum** — checksum byte calculated by the wire transform.
- **Key** — selects a row of the transform table. The client avoids repeating
  the previous key.
- **Index** — session/entity index. Its exact semantics are probable, not fully
  proven.
- **Code** — the 16-bit **opcode**. This is the number in the dispatch map.
- **Time** — sender timestamp. Millisecond units are probable.
- **Payload** — message data starting at `0x0C`.

All integers are **little-endian**: the least significant byte comes first. For
example, `86 00` in `Code` is `0x0086`.

See [Transport](01-TRANSPORT.md) for the transform and checksum details.

## 2. S2C and C2S are directions observed in the client

The catalog looks at the **client**:

| Term | Meaning in this atlas | Evidence used |
| --- | --- | --- |
| **S2C** | Server to client; the client **receives** and dispatches | A dispatch entry leads to a handler |
| **C2S** | Client to server; the client **sends** | A send site with a resolved opcode exists |

This is evidence of **observed use**, not a promise of exclusivity. The same
number can have both roles. `0x0086` is the clearest example:

- **C2S, login**: a 16-byte message built by the client;
- **S2C, login**: the dispatcher treats it as an error/disconnect and reads no
  payload.

The catalog also records `0x0301` (movement) as S2C because the client has a
handler for it, while a reference server treats `0x0301` as a C2S movement
packet. The atlas does not resolve that by choosing the nicer interpretation; it
keeps the divergence for capture or deeper analysis. See
[sources and method](05-SOURCES-AND-METHOD.md).

## 3. A sample packet: C2S login `0x0086`

The sender is `FUN_005a6880`. Before framing it builds a 16-byte message with
`Size=0x10`, `Code=0x0086`, `Index=0`, `Time=0` and a DWORD payload. Framing then
overwrites `Time` with the sender timer. After decrypting, the logical values
are:

```text
10 00 | ?? ?? | 00 00 | 86 00 | ?? ?? ?? ?? | 78 56 34 12
Size    Chk/Key   Index   Code     Time          AccountRef (u32)
```

The diagram shows values **after decryption**. On the wire, `ChkSum` and `Key`
hold generated values and bytes `4..15` are transformed. The client parser
decrypts before passing the packet to the dispatcher.

Compact schema for this packet:

```text
opcode 0x0086
direction c2s
size 16 bytes
body 4 bytes
field 0x0C AccountRef - u32
```

The complete page is [0x0086 C2S](packets/c2s/0x0086.md).

## 4. The dispatch map

After receiving and decrypting a packet, the game dispatcher reads the opcode at
`msg+6` and selects a handler. The readable index in the generated catalogs
looks like this:

```text
# Main switch: FUN_004bfc40
0x0107 -> FUN_004a7a60
0x0108 -> FUN_004a9780
0x0F86 -> FUN_004a0440
```

The real dispatcher has **140 cases** in the main switch at `FUN_004bfc40`.
Another 42 codes are in a pre-filter and 3 are handled by dedicated dispatchers,
for 185 S2C codes total. The generated [S2C catalog](S2C.md) contains the table
and plain-text map for every route; the [C2S catalog](C2S.md) does the same for
send codes.

## 5. How to read reference names

Names such as `TSendCurrentLevel`, `TMovementPacket` or `TUseItemPacket` come
from cross-referencing community server projects. They are useful for research,
but they are not exported by the client and can be wrong for a particular build.
Separate:

1. **what the client does** — has a dispatch case, reads an offset, sends 16
   bytes;
2. **the suggested name** from a reference;
3. **the interpretation** — "this is probably level".

The atlas uses `confirmed-static`, `partial`, `reference-only` and `UNKNOWN`
labels so the difference stays visible. `CONFIRMED-STATIC(dispatch)` only means
"this opcode reaches a handler"; it does not mean the name or whole payload is
known.

## 6. Where the payload format is

The header is shared. The payload is specific to each opcode. There are two
places to look:

- the [compact schemas](packets/SCHEMAS.md) list every packet in the form
  `field 0x18 Nickname - string(16)`;
- the [individual packet pages](packets/README.md) add tables, evidence, raw
  handler reads and reference alternatives.

Offsets are always counted from the start of the decrypted packet (offset zero),
not from the payload. A field at `0x18` is byte 12 of the payload.

Current coverage is layered:

| Layer | Meaning |
| --- | --- |
| Reviewed template | 8 payload formats with evidence per field; strongest layer |
| Reference layout | C++ or Delphi server structures; hypothesis until checked in the client |
| Raw handler reads | Offsets accessed by the S2C handler, without field names |
| Not mapped | No format, reference or direct read for the body yet |

A missing body is recorded as a gap, not as an empty payload. See
[sources and method](05-SOURCES-AND-METHOD.md) for the exact coverage.

## 7. Using the runtime

The sibling `aika-runtime` provides `net.send` and `net.recv` events with
`opcode`, `size` and `data` fields. In a Lua event, **`event.data` is the payload
after the 12-byte header**, capped at 4096 bytes. The atlas uses offsets in the
whole packet, so:

```text
packet_offset = 0x0C + index_in_data
lua_index_1_based = packet_offset - 0x0C + 1
```

The `AccountRef` at `0x0C` is therefore bytes 1..4 of `event.data`. The runtime
is an observation tool, not an automatic field decoder. Read the magic-prefix
caveat in [sources and method](05-SOURCES-AND-METHOD.md) before trusting a
capture.

## 8. Suggested study path

1. Read this guide and [Transport](01-TRANSPORT.md).
2. Run `python tools/atlas.py show 0x0f86` and compare it with
   [the chat page](packets/s2c/0x0f86.md).
3. Read [the S2C pipeline](02-S2C-DISPATCH.md) and locate the handler in a local
   decompiled client.
4. Read [the C2S pipeline](03-C2S-SEND.md) and locate a sender, for example
   `0x0086`.
5. Use `python tools/atlas.py list --with-format` to see reviewed formats and
   choose an unmapped handler.
6. Only then move to a real capture with the runtime, on a development copy.

## 9. Out of scope

The project does not provide protection bypasses, anti-cheat bypasses, cheats,
fraud, or client modification. Its purpose is protocol education, preservation
and interoperability with legitimate compatible servers.

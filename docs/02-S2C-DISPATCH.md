# S2C dispatch: how the client receives and selects a handler

In this atlas, S2C means the client has receive handling for an opcode. The 185
S2C codes come from dispatch routes in the client, not from packet names in a
server implementation.

## 1. Main chain

Names below are functions from the decompiled client build `6c472127`:

```text
WSOCK32!recv
   |
   v
FUN_00464bf0   reads socket bytes into the context buffer
   |
   v
FUN_0040a340   loop: asks the parser for a frame and dispatches it
   |
   v
FUN_00464c30   checks magic, reassembles, validates size, decrypts, validates checksum
   |
   v
game dispatcher
   |
   +--> FUN_0058bdd0   pre-filter for 42 opcodes
   |
   +--> FUN_004bfc40   main switch for 140 opcodes
   |
   +--> FUN_004cad30   dedicated handling for 0x0132
   |
   +--> login dispatcher FUN_005a9810   opcodes 0x0082 and 0x0086
```

The login dispatcher and the game dispatcher use different connection contexts:
login is on TCP 8831 and the game connection is on TCP 8822. In the client, the
login dispatcher closes the connection after response `0x0082` and treats
`0x0086` as an error/disconnect.

## 2. S2C routes

| Route | Entry function | Codes | Meaning |
| --- | --- | ---: | --- |
| Main switch | `FUN_004bfc40` | 140 | Opcode is handled by a case in the central dispatch map |
| Pre-filter | `FUN_0058bdd0` | 42 | Opcodes evaluated before the main switch; 35 have a direct handler, 7 have no direct handler in the catalog |
| Extra dispatch | `FUN_004cad30` | 1 | `0x0132`, outside the main switch |
| Login | `FUN_005a9810` | 2 | `0x0082` (response) and `0x0086` (error/disconnect) |

Total: `140 + 42 + 1 + 2 = 185`. The pre-filter and main switch do not overlap in
the final data. The catalog counts 140 handlers for 140 main-switch cases; the
pre-filter has 35 handlers and 7 cases without a direct handler.

## 3. How a case was proven

The method is deliberately conservative:

1. The opcode is read from `msg+6` in the dispatcher.
2. The value appears as a case label in the dispatch map (for example `0x107`).
3. The case block calls a handler named `FUN_xxxxxxxx`, which is recorded in the
   catalog.
4. The handler is inspected for payload offsets and access types.

Reference names such as `T*Packet` are never used to decide direction. They are
recorded only as a "reference name (hypothesis)".

The generated [S2C catalog](S2C.md) contains every route and a plain-text map in
the form:

```text
# Main switch: FUN_004bfc40
0x0107 -> FUN_004a7a60
0x0108 -> FUN_004a9780
0x0F86 -> FUN_004a0440
```

The real control flow is a compiled switch split across several blocks in the
decompiled function. The map above is a readable index, not a literal copy of
the binary function and not a C source listing.

## 4. Reading a handler

Start with a simple handler, `FUN_004a7a60` (opcode `0x0107`). In the
decompiled client it reads:

- `+0x04` (Index from the header);
- 120 bytes starting at `+0x0C` (60 skill WORDs);
- `+0x84` (skill points).

The reference layout `PacketCharacterSkillsLevel` is exactly
12 + 120 + 2 + 2 = 136 bytes. That lets the page label the format as
`client+reference`. See [the 0x0107 page](packets/s2c/0x0107.md).

The handler `FUN_004a9780` (`0x0108`) also reads fields at `+0x18`, `+0x20` and
`+0x24` that do not exist in the 24-byte reference `PacketCharacterLevel`. The
page records the matching prefix and marks the rest partial, instead of forcing
the reference layout to explain the client. See
[the 0x0108 page](packets/s2c/0x0108.md).

## 5. Limits of the evidence

`CONFIRMED-STATIC(dispatch)` proves that an opcode has a receive path. It does
not prove:

- the business meaning of the packet;
- that the whole payload has been mapped;
- that a reference server uses the same layout;
- that the opcode never appears in the opposite direction.

Those distinctions remain visible in the catalog columns and in every packet
page. See [compact schemas](packets/SCHEMAS.md) for the current field-level
content.

## 6. What is still missing

Most of the 185 S2C codes have an identified handler, but not a named payload
layout. The remaining work is to inspect each handler and delegated helper for
offsets, size, type and read conditions. The [roadmap](06-ROADMAP.md) lists the
next targets.

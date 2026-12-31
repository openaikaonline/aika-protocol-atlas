# Glossary

**C2S** — client to server. In this atlas, it means the client has a send site
for that opcode.

**ChkSum** — checksum byte at header offset 2. It is calculated from the
difference between the sums of the words after and before the transform.

**Code / opcode** — 16-bit integer at header offset 6. It is the value used by
the dispatcher and dispatch map.

**Cross-reference** — comparison with an external project. In this project,
`T*Packet` / `TSend*` names come from community servers and are hypotheses.

**Decoded client** — the decompiled representation of a binary used for static
analysis. This repository does not redistribute it.

**Dispatcher** — function that receives the decrypted frame, reads the opcode
and routes it to a handler or another dispatcher.

**Framing** — turning a logical message into a stream frame: filling `Size`,
`ChkSum`, `Key`, transforming the words and placing it in the send buffer.

**Frame** — one complete wire message: header plus payload. `Size` is its total
length.

**Handler** — function that handles an S2C opcode after dispatch. In the
decompiled client it is named `FUN_00xxxxxx`.

**Header** — the first 12 bytes of every frame.

**Index** — 16-bit field at offset 4. The hypothesis is a session/entity index;
the client also uses it in C2S frames.

**Magic** — the 4-byte prefix `0x1F11F311` at the start of the game stream.

**Payload** — bytes after the 12-byte header. This is the opcode-specific part.

**Pre-filter** — function `FUN_0058bdd0`, which evaluates 42 opcodes before the
main switch.

**PROBABLE / hypothesis** — interpretation compatible with the evidence but not
directly proven. Reference names and some semantics belong here.

**Reference layout** — a packet structure extracted from a community server
project. It is not proof about the client and can diverge.

**S2C** — server to client. In this atlas, it means the client has a receive
path for the opcode.

**Send site** — point in client code that calls the send routine and has an
opcode associated in a verifiable way.

**Stream** — continuous sequence of bytes on a TCP connection. It does not
preserve message boundaries.

**Transform** — reversible operation over 32-bit words using a 512-byte table.
It is not TLS or authenticated encryption.

**UNKNOWN** — not enough evidence yet. A missing format means "not mapped", not
"empty payload".

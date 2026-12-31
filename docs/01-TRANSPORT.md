# Transport: stream, frame, transform and checksum

This is the layer shared by every packet. It was reconstructed from the
decompiled client and independently confirmed by the Rust codec in
`aika-runtime` and by a community reference server.

## 1. Two levels: stream and frame

TCP delivers bytes. The AIKA protocol works on two levels:

```text
game connection stream
  MAGIC (4 bytes) | FRAME 1 | FRAME 2 | FRAME 3 | ...
                    Size=...  Size=...
```

- **MAGIC** — `0x1F11F311`, wire bytes `11 F3 11 1F`.
- **FRAME** — starts with `Size` and occupies exactly `Size` bytes.
- One read can contain zero, one or several frames. The parser keeps a buffer
  and cursor and processes frames while a complete one is available.

The client writes the magic when it starts the game connection, and the game
parser verifies it at the start of the stream. The runtime still needs in-game
validation for its receive side; see the note at the end of this page.

## 2. The 12-byte header

| Offset | Size | Type | Field | Notes |
| --- | ---: | --- | --- | --- |
| 0x00 | 2 | u16 | `Size` | Total frame size including the header |
| 0x02 | 1 | u8 | `ChkSum` | Calculated by the wire transform |
| 0x03 | 1 | u8 | `Key` | Transform table selector |
| 0x04 | 2 | u16 | `Index` | Session/entity; exact meaning probable |
| 0x06 | 2 | u16 | `Code` | Opcode |
| 0x08 | 4 | u32 | `Time` | Sender timestamp; likely milliseconds |
| 0x0C | ... | bytes | `Payload` | Opcode-specific data |

Observed limits:

- receive: `0x000C <= Size <= 0x6000` (12 to 24576 bytes);
- send: `0x000C <= Size <= 0x5FFF` (12 to 24575 bytes);
- the runtime requires a size divisible by 4 to transform whole 32-bit words.
  Every reviewed format in this atlas is a multiple of 4. The inspected client
  receive path does not show an explicit remainder check, which is a difference
  in strictness between client and runtime.

`Size` is never encrypted. Without it, a receiver could not delimit a frame
before knowing the key. The transform starts at the 32-bit word at offset 4;
the first word (offsets 0..3) stays intact.

## 3. Transform: a positional byte transform, not TLS

The wire format uses a **512-byte table**. It is not distributed in this
repository; `aika-runtime` contains a default table and also accepts an external
one. For the algorithm, call the table `T`.

```text
Key   = header[3]
pos   = T[Key * 2]
words = Size / 4

for i = 1 .. words - 1:
    k = T[(pos & 0xFF) * 2 + 1]
    w = little-endian u32 at offset 4*i

    decrypt:
        i % 4 == 0 -> w = w - (k * 4)
        i % 4 == 1 -> w = w + (k >> 1)
        i % 4 == 2 -> w = w - (k * 2)
        i % 4 == 3 -> w = w + (k >> 2)

    pos = pos + 1
```

All operations are 32-bit with wraparound. Encryption applies the inverse:

```text
i % 4 == 0 -> w = w + (k * 4)
i % 4 == 1 -> w = w - (k >> 1)
i % 4 == 2 -> w = w + (k * 2)
i % 4 == 3 -> w = w - (k >> 2)
```

The table can be seen as two bytes per position: a starting index (`T[Key*2]`)
and one displacement byte (`T[pos*2+1]`). `pos` advances for each 32-bit word.

This is reversible **obfuscation**, not strong encryption. There is no
cryptographic authentication; the checksum detects errors and is computed over
the transformed words.

## 4. Checksum

Framing sums the 32-bit words **before** and **after** the transform:

```text
ChkSum = (sum_after - sum_before) & 0xFF
```

On receive, the parser performs the equivalent calculation and reports an
error if the byte does not match. The sum covers words starting at offset 4, not
the first four bytes. `Key` and `ChkSum` are written by framing; they are not
free values supplied by a handler.

Other receive checks:

- wrong magic: error 2;
- `Size` outside range: error 2, state reset;
- checksum mismatch: error 1;
- repeated key compared with the previous frame: error 4.

The sender avoids repeating the key before writing the frame. The checksum does
not replace magic/size validation.

## 5. What happens after decryption

After decrypting in place, the parser returns a pointer to the start of the
frame. The dispatcher reads `Code` at `msg+6` and passes the same packet to the
handler. Handlers use absolute offsets `msg + N`, with `N >= 0x0C` for payload.
That is why the tables in [formats](FORMATS.md) and every packet page use
absolute packet offsets.

Quick reference:

| Field | Packet offset | Example |
| --- | ---: | --- |
| `Size` | 0x00 | `0x0010` for login C2S |
| `Code` | 0x06 | `0x0086` |
| payload `AccountRef` of 0x0086 | 0x0C | 16 bytes total |
| payload `Skills[0]` of 0x0107 | 0x0C | 136 bytes total |
| payload `ResultCode` of 0x0082 | 0x18 | partial, 28-byte reference |

## 6. Confidence and divergences

| Claim | Client | Runtime | Reference server | Status |
| --- | --- | --- | --- | --- |
| Game magic `0x1F11F311` | writes and checks | codec has the constant | not used on login | confirmed by static client analysis |
| 12-byte header | yes | yes | yes | confirmed |
| 32-bit word transform | yes | independent implementation | yes | confirmed |
| Checksum `(after - before) & 0xFF` | yes | yes | compatible implementation | confirmed |
| Magic on runtime receive | client checks | `recv` decoder is created without magic; `send` decoder expects it | — | **pending in-game validation** |

The runtime code initializes its decoders that way in
`crates/aika-runtime/src/instrumentation/network.rs`; the constructor comments
in `src/net/stream.rs` describe the directions differently, and the unit tests
cover both modes separately. The runtime documentation itself says in-game
validation is pending. Do not treat the current configuration as a protocol
correction; validate it before trusting a capture.

Detailed sources and hashes are in [sources and method](05-SOURCES-AND-METHOD.md).

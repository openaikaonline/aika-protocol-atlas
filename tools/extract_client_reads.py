#!/usr/bin/env python3
"""Extract direct message-offset reads from S2C handlers of the decompiled client.

This is a conservative static extractor: it only records accesses written as
`*(type *)(msg + offset)` or `(type *)(msg + offset)` inside the handler
function. It does not invent names or claim that every access is a complete
field. The goal is to show the raw skeleton a human can map to a layout.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]

TYPE_MAP: dict[str, tuple[int, str]] = {
    "byte": (1, "u8"),
    "uchar": (1, "u8"),
    "undefined1": (1, "u8"),
    "char": (1, "char"),
    "bool": (1, "bool"),
    "short": (2, "i16"),
    "ushort": (2, "u16"),
    "undefined2": (2, "u16"),
    "word": (2, "u16"),
    "int": (4, "i32"),
    "uint": (4, "u32"),
    "undefined4": (4, "u32"),
    "long": (4, "i32"),
    "float": (4, "f32"),
    "undefined8": (8, "u64"),
    "double": (8, "f64"),
    "code": (4, "ptr"),
}

FUNC_RE = re.compile(
    r"^(?:[A-Za-z_]\w*)\s+(?:(?:__thiscall|__fastcall|__cdecl|__stdcall)\s+)?"
    r"(FUN_[0-9a-fA-F]+)\s*\(([^;{}]*)\)\s*$",
    re.MULTILINE,
)


def line_number(text: str, position: int) -> int:
    return text.count("\n", 0, position) + 1


def matching_brace(text: str, open_index: int) -> int | None:
    depth = 0
    for index in range(open_index, len(text)):
        if text[index] == "{":
            depth += 1
        elif text[index] == "}":
            depth -= 1
            if depth == 0:
                return index
    return None


def param_name(params: str) -> str | None:
    params = params.strip()
    if not params or params == "void":
        return None
    last = params.rsplit(",", 1)[-1].strip()
    match = re.search(r"([A-Za-z_]\w*)\s*$", last)
    return match.group(1) if match else None


def normalize_cast(raw: str) -> str:
    text = re.sub(r"\s+", " ", raw).strip()
    text = text.replace(" *", "").replace("*", "")
    # Remove const and struct qualifiers.
    text = re.sub(r"\b(const|struct|volatile)\b", "", text).strip()
    return text


def find_function_bodies(text: str) -> dict[str, dict[str, Any]]:
    functions: dict[str, dict[str, Any]] = {}
    for match in FUNC_RE.finditer(text):
        name = match.group(1)
        params = match.group(2)
        # The opening brace follows the signature after optional whitespace.
        tail = text[match.end() :]
        brace = re.match(r"\s*\{", tail)
        if not brace:
            continue
        open_index = match.end() + brace.end() - 1
        close_index = matching_brace(text, open_index)
        if close_index is None:
            continue
        functions[name] = {
            "params": params,
            "msg_param": param_name(params),
            "body": text[open_index : close_index + 1],
            "body_start_line": line_number(text, open_index),
            "signature_line": line_number(text, match.start()),
        }
    return functions


def extract_observations(body: str, msg_param: str, body_start_line: int) -> list[dict[str, Any]]:
    found: dict[tuple[int, int, str], dict[str, Any]] = {}
    escaped = re.escape(msg_param)
    offset_expr = r"(0x[0-9a-fA-F]+|\d+)"

    # Dereferenced read: *(ushort *)(param_2 + 0xc)
    deref = re.compile(
        r"\*\s*\(\s*([^()]*?)\s*\*\s*\)\s*\(\s*"
        + escaped
        + r"\s*\+\s*"
        + offset_expr
        + r"\s*\)"
    )
    for match in deref.finditer(body):
        raw_cast = match.group(1)
        code = normalize_cast(raw_cast)
        if code not in TYPE_MAP:
            continue
        offset = int(match.group(2), 0)
        if not 0x0C <= offset < 0x6000:
            continue
        size, display = TYPE_MAP[code]
        info = found.setdefault(
            (offset, size, display),
            {
                "offset": offset,
                "size": size,
                "type": display,
                "access": "deref",
                "lines": [],
            },
        )
        info["lines"].append(body_start_line + body.count("\n", 0, match.start()))

    # Pointer/cast use: (char *)(param_2 + 0x28). This captures a sub-array or
    # string start, but not a dereferenced scalar (already captured above).
    pointer = re.compile(
        r"(?<!\*)(?:[A-Za-z_]\w*\s+)?\(\s*([A-Za-z_]\w*)\s*\*\s*\)\s*\(\s*"
        + escaped
        + r"\s*\+\s*"
        + offset_expr
        + r"\s*\)"
    )
    for match in pointer.finditer(body):
        before = body[max(0, match.start() - 2) : match.start()]
        if "*" in before:
            continue
        code = normalize_cast(match.group(1))
        if code not in TYPE_MAP:
            continue
        offset = int(match.group(2), 0)
        if not 0x0C <= offset < 0x6000:
            continue
        size, display = TYPE_MAP[code]
        key = (offset, size, display)
        info = found.setdefault(
            key,
            {
                "offset": offset,
                "size": size,
                "type": display,
                "access": "pointer",
                "lines": [],
            },
        )
        info["lines"].append(body_start_line + body.count("\n", 0, match.start()))

    result = []
    for info in sorted(found.values(), key=lambda item: (item["offset"], item["size"], item["type"])):
        result.append(
            {
                "offset": info["offset"],
                "size": info["size"],
                "type": info["type"],
                "access": info["access"],
                "lines": sorted(set(info["lines"])),
            }
        )
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="Ghidra-decompiled AIKA.c")
    parser.add_argument("--out", type=Path, default=ROOT / "data" / "client_reads.json")
    args = parser.parse_args()

    text = args.source.read_text(encoding="utf-8", errors="replace")
    functions = find_function_bodies(text)
    catalog = json.loads((ROOT / "data" / "opcodes.json").read_text(encoding="utf-8-sig"))

    reads: dict[str, Any] = {}
    missing_handlers: list[dict[str, str]] = []
    for opcode in catalog["opcodes"]:
        site = str(opcode.get("receive_dispatch_sites") or "")
        if not site:
            continue
        handler = site.split(":", 1)[1]
        if handler == "None":
            continue
        definition = functions.get(handler)
        if not definition or not definition["msg_param"]:
            missing_handlers.append({"opcode": opcode["opcode_hex"], "handler": handler})
            continue
        observations = extract_observations(
            definition["body"], definition["msg_param"], definition["body_start_line"]
        )
        reads[opcode["opcode_hex"]] = {
            "handler": handler,
            "dispatcher": site.split(":", 1)[0],
            "msg_param": definition["msg_param"],
            "signature_line": definition["signature_line"],
            "body_start_line": definition["body_start_line"],
            "observations": observations,
        }

    result = {
        "schema_version": 1,
        "source": "AIKA.c (Ghidra decompilation)",
        "source_sha256": hashlib.sha256(args.source.read_bytes()).hexdigest(),
        "method": "direct dereference or pointer cast of the handler's last explicit parameter",
        "opcodes": reads,
        "missing_handlers": missing_handlers,
    }
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    with_reads = sum(1 for entry in reads.values() if entry["observations"])
    print(
        f"Functions found: {len(functions)}; opcodes with a defined handler: {len(reads)}; "
        f"with reads: {with_reads}; without a direct definition: {len(missing_handlers)}"
    )
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

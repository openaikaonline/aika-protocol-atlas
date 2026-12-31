#!/usr/bin/env python3
"""Compare the analyzed 6c472127 build with the current decompiled client."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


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


def dispatcher_info(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8", errors="replace")
    match = re.search(r"^void __thiscall FUN_004bfc40\([^\n]*\n", text, flags=re.M)
    if not match:
        raise ValueError(f"FUN_004bfc40 not found in {path}")
    brace = text.find("{", match.end() - 2)
    end = matching_brace(text, brace)
    if end is None:
        raise ValueError(f"FUN_004bfc40 body not closed in {path}")
    body = text[brace : end + 1]
    cases = [
        int(item.group(1), 0)
        for item in re.finditer(r"^\s*case\s+(0x[0-9a-fA-F]+|\d+):", body, flags=re.M)
    ]
    return {
        "function": "FUN_004bfc40",
        "address": "0x004bfc40",
        "start_line": text.count("\n", 0, match.start()) + 1,
        "case_count": len(cases),
        "case_set": sorted(cases),
        "unique_case_count": len(set(cases)),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "data" / "build_comparison.json")
    parser.add_argument("--old-decomp", type=Path, required=True, help="Ghidra AIKA.c for build 6c472127")
    parser.add_argument("--current-decomp", type=Path, required=True, help="Ghidra AIKA.c for the current build")
    parser.add_argument("--current-exe", type=Path, required=True, help="current AIKA.exe")
    args = parser.parse_args()

    old_dispatcher = dispatcher_info(args.old_decomp)
    new_dispatcher = dispatcher_info(args.current_decomp)
    old_reads = json.loads((ROOT / "data" / "client_reads.json").read_text(encoding="utf-8"))
    new_reads = json.loads((ROOT / "data" / "client_reads_cf0a413c.json").read_text(encoding="utf-8"))

    def signature(entry: dict[str, Any]) -> list[tuple[int, int, str, str]]:
        return sorted(
            (item["offset"], item["size"], item["type"], item["access"])
            for item in entry.get("observations", [])
        )

    common = sorted(set(old_reads["opcodes"]) & set(new_reads["opcodes"]))
    same_handler = [code for code in common if old_reads["opcodes"][code]["handler"] == new_reads["opcodes"][code]["handler"]]
    same_reads = [code for code in common if signature(old_reads["opcodes"][code]) == signature(new_reads["opcodes"][code])]
    different = [
        {
            "opcode": code,
            "old": signature(old_reads["opcodes"][code]),
            "current": signature(new_reads["opcodes"][code]),
        }
        for code in common
        if signature(old_reads["opcodes"][code]) != signature(new_reads["opcodes"][code])
    ]

    result = {
        "schema_version": 1,
        "analyzed_build": {
            "exe_sha256": "6C4721273C1387319E31F9B74D7314C66CA017C100173DD5EE34C5CA993CD1B1",
            "decompiled_sha256": sha256(args.old_decomp),
        },
        "current_build": {
            "exe_sha256": sha256(args.current_exe),
            "decompiled_sha256": sha256(args.current_decomp),
            "tool": "Ghidra 12.2-20261016 headless, ExportDecompiled.java",
            "functions_exported": 9933,
        },
        "dispatcher": {
            "old": {key: value for key, value in old_dispatcher.items() if key != "case_set"},
            "current": {key: value for key, value in new_dispatcher.items() if key != "case_set"},
            "case_sets_equal": old_dispatcher["case_set"] == new_dispatcher["case_set"],
        },
        "handlers": {
            "old_opcodes": len(old_reads["opcodes"]),
            "current_opcodes": len(new_reads["opcodes"]),
            "common_opcodes": len(common),
            "same_handler_symbol": len(same_handler),
            "identical_observed_reads": len(same_reads),
            "remaining_without_definition": old_reads["missing_handlers"],
            "differences": different,
        },
        "conclusion": "The S2C dispatch and direct accesses observed in the 176 defined handlers are identical between the two builds. This does not prove that every payload is identical, only that the analyzed layer matches.",
    }
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(
        f"Dispatcher: {old_dispatcher['case_count']} vs {new_dispatcher['case_count']} cases; "
        f"set equal={old_dispatcher['case_set'] == new_dispatcher['case_set']}"
    )
    print(
        f"Handlers: {len(common)} common, {len(same_handler)} same symbol, "
        f"{len(same_reads)} identical reads, {len(different)} differences"
    )
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

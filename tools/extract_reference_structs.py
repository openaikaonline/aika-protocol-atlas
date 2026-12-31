#!/usr/bin/env python3
"""Extract packet layouts from reference server sources into JSON.

Sources (read-only, not bundled):
  * aika-community-server-cpp-aspnet/GameServer/*.h
  * aika-community-server-delphi-clean/Src/**/*.pas

The extractor is intentionally conservative. It computes offsets from packed
records, keeps source names, and records unresolved types instead of guessing.
The generated JSON is committed so the Markdown build needs no game files.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]


CPP_SCALARS: dict[str, tuple[int, str]] = {
    "BYTE": (1, "u8"),
    "UCHAR": (1, "u8"),
    "char": (1, "char"),
    "bool": (1, "bool"),
    "BOOL": (4, "i32"),
    "WORD": (2, "u16"),
    "DWORD": (4, "u32"),
    "DWORD_PTR": (4, "u32"),
    "UINT": (4, "u32"),
    "INT": (4, "i32"),
    "int": (4, "i32"),
    "long": (4, "i32"),
    "float": (4, "f32"),
    "double": (8, "f64"),
    "UINT64": (8, "u64"),
    "uint64_t": (8, "u64"),
    "uint32_t": (4, "u32"),
    "uint16_t": (2, "u16"),
    "uint8_t": (1, "u8"),
    "int64_t": (8, "i64"),
    "int32_t": (4, "i32"),
    "int16_t": (2, "i16"),
    "int8_t": (1, "i8"),
}

DELPHI_SCALARS: dict[str, tuple[int, str]] = {
    "byte": (1, "u8"),
    "ansichar": (1, "char"),
    "char": (1, "char"),
    "shortint": (1, "i8"),
    "boolean": (1, "bool"),
    "word": (2, "u16"),
    "smallint": (2, "i16"),
    "wordbool": (2, "u16"),
    "dword": (4, "u32"),
    "longword": (4, "u32"),
    "cardinal": (4, "u32"),
    "integer": (4, "i32"),
    "longint": (4, "i32"),
    "single": (4, "f32"),
    "bool": (4, "i32"),
    "int64": (8, "i64"),
    "uint64": (8, "u64"),
    "double": (8, "f64"),
    "tdatetime": (8, "f64"),
    "currency": (8, "i64"),
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def strip_cpp_comments(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return re.sub(r"//[^\n]*", "", text)


def strip_delphi_comments(text: str) -> str:
    text = re.sub(r"\{[^}]*\}", "", text, flags=re.S)
    text = re.sub(r"\(\*.*?\*\)", "", text, flags=re.S)
    return re.sub(r"//[^\n]*", "", text)


def clean_type(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def parse_cpp_declarations(body: str) -> list[tuple[str, str, int | None]]:
    """Return (name, raw_type, array_count) for C++ data members."""
    fields: list[tuple[str, str, int | None]] = []
    body = strip_cpp_comments(body)
    for segment in body.split(";"):
        segment = " ".join(segment.split())
        if not segment or "(" in segment or "{" in segment or "}" in segment:
            continue
        if ":" in segment and segment.startswith(("public", "private", "protected")):
            segment = segment.split(":", 1)[1].strip()
        match = re.match(r"^(?P<type>[A-Za-z_]\w*(?:::\w+)?)\s+(?P<decl>.+)$", segment)
        if not match:
            continue
        type_name = match.group("type")
        for part in match.group("decl").split(","):
            part = part.strip()
            name_match = re.match(r"^([A-Za-z_]\w*)\s*(?:\[\s*(\d+)\s*\])?$", part)
            if not name_match:
                continue
            count = int(name_match.group(2)) if name_match.group(2) else None
            fields.append((name_match.group(1), type_name, count))
    return fields


class CppTypes:
    def __init__(self) -> None:
        self.structs: dict[str, str] = {}
        self.enums: dict[str, int] = {}
        self.cache: dict[str, int] = {}
        self.fields_cache: dict[str, list[dict[str, Any]]] = {}

    def scan(self, text: str) -> None:
        clean = strip_cpp_comments(text)
        for match in re.finditer(r"enum\s+(?:class\s+)?(\w+)\s*(?::\s*(\w+))?\s*\{", clean):
            name, underlying = match.group(1), match.group(2)
            if underlying:
                size = CPP_SCALARS.get(underlying, (4, "u32"))[0]
            else:
                size = 4
            self.enums[name] = size
        for match in re.finditer(r"(?:typedef\s+)?struct\s+(\w+)\s*\{", clean):
            name = match.group(1)
            start = match.end() - 1
            end = matching_brace(clean, start)
            if end is None:
                continue
            self.structs[name] = clean[start + 1 : end]

    def size(self, type_name: str) -> int | None:
        if type_name in CPP_SCALARS:
            return CPP_SCALARS[type_name][0]
        if type_name in self.enums:
            return self.enums[type_name]
        if type_name not in self.structs:
            return None
        if type_name in self.cache:
            return self.cache[type_name]
        self.cache[type_name] = -1
        total = 0
        ok = True
        for name, raw_type, count in parse_cpp_declarations(self.structs[type_name]):
            item_size = self.size(raw_type)
            if item_size is None or item_size < 0:
                ok = False
                break
            total += item_size * (count or 1)
        self.cache[type_name] = total if ok else None
        return self.cache[type_name]

    def type_display(self, type_name: str) -> str:
        if type_name in CPP_SCALARS:
            return CPP_SCALARS[type_name][1]
        if type_name in self.enums:
            return f"enum {type_name} ({self.enums[type_name]}B)"
        return type_name

    def fields(self, type_name: str) -> list[dict[str, Any]]:
        if type_name in self.fields_cache:
            return self.fields_cache[type_name]
        fields: list[dict[str, Any]] = []
        offset = 0
        for name, raw_type, count in parse_cpp_declarations(self.structs.get(type_name, "")):
            item_size = self.size(raw_type)
            if item_size is None or item_size < 0:
                raise ValueError(f"C++ type unresolved: {type_name}.{name}: {raw_type}")
            array_count = count or 1
            field: dict[str, Any] = {
                "offset": offset,
                "size": item_size * array_count,
                "type": self.type_display(raw_type),
                "name": name,
                "raw_type": raw_type,
            }
            if count:
                field["array_count"] = count
            if raw_type in self.structs:
                field["nested_type"] = f"cpp:{raw_type}"
            fields.append(field)
            offset += field["size"]
        self.fields_cache[type_name] = fields
        return fields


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


def parse_cpp(cpp_dir: Path) -> dict[str, Any]:
    system = CppTypes()
    files = sorted(cpp_dir.glob("*.h"))
    contents: dict[str, str] = {}
    for path in files:
        text = path.read_bytes().decode("cp1252", errors="replace")
        contents[path.name] = text
        system.scan(text)

    # A few names come from Windows/Delphi aliases used by this server.
    system.enums.setdefault("time_t", 4)
    packet_header = system.structs.get("PacketHeader", "")
    if not packet_header:
        raise ValueError("PacketHeader not found in C++ reference headers")

    types: dict[str, Any] = {}
    layouts: list[dict[str, Any]] = []
    packets_text = contents.get("Packets.h", "")
    alias_map: dict[str, str] = {}
    for match in re.finditer(r"typedef\s+struct\s+(\w+)\s*\{", packets_text):
        name = match.group(1)
        start = match.end() - 1
        end = matching_brace(packets_text, start)
        if end is None:
            continue
        tail = packets_text[end + 1 :]
        alias_match = re.match(r"\s*\*\s*(\w+)\s*;", tail)
        if alias_match:
            alias_map[name] = alias_match.group(1)

    for name, body in sorted(system.structs.items()):
        alias = alias_map.get(name)
        if not alias or not alias.startswith("PPacket_"):
            continue
        code_match = re.match(r"PPacket_([0-9A-Fa-f]+)$", alias)
        if not code_match:
            continue
        if name == "PacketHeader":
            continue
        fields = system.fields(name)
        if fields and fields[0]["name"].lower() == "header":
            fields = fields[1:]
        total = system.size(name)
        if total is None or total < 12:
            raise ValueError(f"C++ layout size unresolved: {name}")
        layout_id = f"cpp-aspnet:{name}"
        layouts.append(
            {
                "id": layout_id,
                "source": "cpp-aspnet",
                "source_name": name,
                "alias": alias,
                "opcode": f"0x{int(code_match.group(1), 16):04X}",
                "total_size": total,
                "payload_offset": 12,
                "fields": fields,
            }
        )
        collect_nested(system, name, fields, types, "cpp")

    return {
        "source": "cpp-aspnet",
        "sha256": sha256(cpp_dir / "Packets.h"),
        "layouts": layouts,
        "types": types,
    }


def collect_nested(
    system: Any,
    owner: str,
    fields: list[dict[str, Any]],
    types: dict[str, Any],
    kind: str,
) -> None:
    for field in fields:
        nested = field.get("nested_type")
        if not nested or nested in types:
            continue
        nested_name = nested.split(":", 1)[1]
        nested_fields = system.fields(nested_name)
        size = system.size(nested_name)
        types[nested] = {
            "source": kind,
            "name": nested_name,
            "size": size,
            "fields": nested_fields,
        }
        collect_nested(system, nested_name, nested_fields, types, kind)


# ---------------------------------------------------------------------------
# Delphi


def lookup_ci(mapping: dict[str, Any], key: str) -> Any:
    return mapping.get(key) or mapping.get(key.lower())


class DelphiTypes:
    def __init__(self) -> None:
        self.records: dict[str, str] = {}
        self.enums: dict[str, int] = {}
        self.cache: dict[str, int] = {}
        self.fields_cache: dict[str, list[dict[str, Any]]] = {}
        self.sources: dict[str, str] = {}

    def scan_tree(self, root: Path) -> None:
        preferred = [
            root / "Data" / "Packets.pas",
            root / "Data" / "MiscData.pas",
            root / "Data" / "PlayerData.pas",
            root / "Guild" / "GuildData.pas",
        ]
        others = sorted(root.rglob("*.pas"))
        ordered = preferred + [path for path in others if path not in preferred]
        for path in ordered:
            text = path.read_bytes().decode("cp1252", errors="replace")
            clean = strip_delphi_comments(text)
            for match in re.finditer(
                r"\b(T\w+)\s*=\s*(?:packed\s+)?record\b(.*?)\bend\s*;",
                clean,
                flags=re.I | re.S,
            ):
                name, body = match.group(1).lower(), match.group(2)
                self.records.setdefault(name, body)
                self.sources.setdefault(name, str(path))
            for match in re.finditer(r"\b(T\w+)\s*=\s*\(([^()]*)\)\s*;", clean, flags=re.I | re.S):
                name = match.group(1).lower()
                # Delphi's old enum sizing defaults to the smallest byte here.
                self.enums.setdefault(name, 1)

    def type_size(self, type_text: str) -> int | None:
        raw = clean_type(type_text)
        low = raw.lower()
        if low in DELPHI_SCALARS:
            return DELPHI_SCALARS[low][0]
        short = re.fullmatch(r"string\s*\[\s*(\d+)\s*\]", raw, flags=re.I)
        if short:
            return 1 + int(short.group(1))
        array = re.fullmatch(
            r"(?:array|ARRAY)\s*\[\s*(\d+)\s*\.\.\s*(\d+)\s*\]\s+of\s+(.+)",
            raw,
            flags=re.I | re.S,
        )
        if array:
            count = int(array.group(2)) - int(array.group(1)) + 1
            item = self.type_size(array.group(3))
            return None if item is None else count * item
        key = low
        if key in self.enums:
            return self.enums[key]
        if key not in self.records:
            return None
        if key in self.cache:
            return self.cache[key]
        self.cache[key] = -1
        total = 0
        ok = True
        try:
            fields = self.fields(key)
        except ValueError:
            ok = False
            fields = []
        if ok:
            total = sum(field["size"] for field in fields)
        self.cache[key] = total if ok else None
        return self.cache[key]

    def display_type(self, type_text: str) -> str:
        raw = clean_type(type_text)
        low = raw.lower()
        if low in DELPHI_SCALARS:
            return DELPHI_SCALARS[low][1]
        short = re.fullmatch(r"string\s*\[\s*(\d+)\s*\]", raw, flags=re.I)
        if short:
            return f"shortstring[{short.group(1)}]"
        array = re.fullmatch(
            r"(?:array|ARRAY)\s*\[\s*(\d+)\s*\.\.\s*(\d+)\s*\]\s+of\s+(.+)",
            raw,
            flags=re.I | re.S,
        )
        if array:
            count = int(array.group(2)) - int(array.group(1)) + 1
            return f"{self.display_type(array.group(3))}[{count}]"
        if low in self.enums:
            return f"enum {raw}"
        return raw

    def fields(self, lookup_name: str) -> list[dict[str, Any]]:
        key = lookup_name.lower()
        if key in self.fields_cache:
            return self.fields_cache[key]
        if key == "tposition":
            fields = [
                {
                    "offset": 0,
                    "size": 4,
                    "type": "f32",
                    "name": "X",
                    "raw_type": "Single",
                },
                {
                    "offset": 4,
                    "size": 4,
                    "type": "f32",
                    "name": "Y",
                    "raw_type": "Single",
                },
            ]
            self.fields_cache[key] = fields
            self.cache[key] = 8
            return fields
        body = self.records.get(key)
        if body is None:
            raise ValueError(f"Delphi record not found: {lookup_name}")
        fields: list[dict[str, Any]] = []
        offset = 0
        for segment in body.split(";"):
            segment = clean_type(segment)
            if not segment or "(" in segment or ")" in segment:
                continue
            if re.match(r"^(public|private|protected)\b", segment, flags=re.I):
                segment = re.sub(r"^(public|private|protected)\b\s*", "", segment, flags=re.I)
            if not segment or ":" not in segment or "=" in segment:
                continue
            if re.match(r"^(property|class|procedure|function|constructor|destructor)\b", segment, flags=re.I):
                continue
            raw_names, raw_type = segment.split(":", 1)
            if "(" in raw_type or ")" in raw_type:
                continue
            item_size = self.type_size(raw_type)
            if item_size is None:
                raise ValueError(f"Delphi type unresolved: {lookup_name}: {raw_type!r}")
            for raw_name in raw_names.split(","):
                raw_name = raw_name.strip()
                if not re.fullmatch(r"[^\s,]+", raw_name):
                    raise ValueError(f"Delphi field name not understood: {lookup_name}: {raw_name!r}")
                field = {
                    "offset": offset,
                    "size": item_size,
                    "type": self.display_type(raw_type),
                    "name": raw_name,
                    "raw_type": clean_type(raw_type),
                }
                nested = self.nested_key(raw_type)
                if nested:
                    field["nested_type"] = nested
                fields.append(field)
                offset += item_size
        self.fields_cache[key] = fields
        return fields

    def nested_key(self, raw_type: str) -> str | None:
        raw = clean_type(raw_type).lower()
        if raw in self.records:
            return f"delphi:{self.display_name(raw)}"
        arr = re.fullmatch(
            r"(?:array|ARRAY)\s*\[\s*\d+\s*\.\.\s*\d+\s*\]\s+of\s+(.+)",
            raw,
            flags=re.I | re.S,
        )
        if arr:
            elem = clean_type(arr.group(1)).lower()
            if elem in self.records:
                return f"delphi:{self.display_name(elem)}"
        return None

    def display_name(self, key: str) -> str:
        # Preserve the conventional T prefix and camel case when possible by
        # using the first source definition's spelling from the source filename.
        for source_name in self.records:
            if source_name == key.lower():
                # All lookups are case-insensitive; the source type is recovered
                # from the matching declaration text in _name_map.
                return self._name_map.get(source_name, key.upper())
        return key.upper()

    def build_name_map(self, root: Path) -> None:
        self._name_map: dict[str, str] = {}
        for path in sorted(root.rglob("*.pas")):
            text = path.read_bytes().decode("cp1252", errors="replace")
            for match in re.finditer(r"\b(T\w+)\s*=\s*(?:packed\s+)?record\b", text, flags=re.I):
                self._name_map.setdefault(match.group(1).lower(), match.group(1))


def parse_delphi(delphi_src: Path) -> dict[str, Any]:
    system = DelphiTypes()
    system.scan_tree(delphi_src)
    system.build_name_map(delphi_src)
    packets_path = delphi_src / "Data" / "Packets.pas"
    text = packets_path.read_bytes().decode("cp1252", errors="replace")
    clean = strip_delphi_comments(text)

    alias_to_record: dict[str, tuple[str, str]] = {}
    for match in re.finditer(r"\b(PPacket_([0-9A-Fa-f]+))\s*=\s*\^\s*(\w+)\s*;", clean):
        alias_to_record[match.group(1)] = (match.group(2), match.group(3))

    record_body: dict[str, str] = {}
    for match in re.finditer(
        r"\b(T\w+)\s*=\s*(?:packed\s+)?record\b(.*?)\bend\s*;", clean, flags=re.I | re.S
    ):
        record_body[match.group(1).lower()] = match.group(2)

    types: dict[str, Any] = {}
    layouts: list[dict[str, Any]] = []
    skipped: list[dict[str, str]] = []
    for alias, (code_hex, raw_record) in alias_to_record.items():
        record_key = raw_record.lower()
        if record_key not in record_body:
            continue
        record_name = system.display_name(record_key)
        try:
            fields = system.fields(record_name)
        except ValueError as exc:
            skipped.append({"alias": alias, "record": record_name, "reason": str(exc)})
            continue
        if fields and fields[0]["name"].lower() == "header":
            fields = fields[1:]
        total = sum(field["size"] for field in fields) + 12
        layout_id = f"delphi-clean:{record_name}:{int(code_hex, 16):04X}"
        layouts.append(
            {
                "id": layout_id,
                "source": "delphi-clean",
                "source_name": record_name,
                "alias": alias,
                "opcode": f"0x{int(code_hex, 16):04X}",
                "total_size": total,
                "payload_offset": 12,
                "fields": fields,
            }
        )
        collect_delphi_nested(system, fields, types)

    return {
        "source": "delphi-clean",
        "sha256": sha256(packets_path),
        "layouts": layouts,
        "types": types,
        "skipped": skipped,
    }


def collect_delphi_nested(system: DelphiTypes, fields: list[dict[str, Any]], types: dict[str, Any]) -> None:
    for field in fields:
        nested = field.get("nested_type")
        if not nested or nested in types:
            continue
        name = nested.split(":", 1)[1]
        nested_fields = system.fields(name)
        types[nested] = {
            "source": "delphi-clean",
            "name": name,
            "size": sum(item["size"] for item in nested_fields),
            "fields": nested_fields,
        }
        collect_delphi_nested(system, nested_fields, types)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "data" / "reference_structs.json")
    parser.add_argument("--cpp-dir", type=Path, required=True, help="C++ reference server GameServer directory")
    parser.add_argument("--delphi-src", type=Path, required=True, help="Delphi reference server Src directory")
    args = parser.parse_args()

    cpp = parse_cpp(args.cpp_dir)
    delphi = parse_delphi(args.delphi_src)
    result = {
        "schema_version": 1,
        "sources": [
            {"source": cpp["source"], "sha256": cpp["sha256"]},
            {"source": delphi["source"], "sha256": delphi["sha256"]},
        ],
        "layouts": cpp["layouts"] + delphi["layouts"],
        "types": {**cpp["types"], **delphi["types"]},
    }
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"C++ layouts: {len(cpp['layouts'])}; Delphi layouts: {len(delphi['layouts'])}")
    if delphi.get("skipped"):
        print(f"Delphi skipped layouts: {len(delphi['skipped'])}")
        for item in delphi["skipped"][:15]:
            print(f"  {item['alias']} {item['record']}: {item['reason']}")
    print(f"Types: {len(result['types'])}; wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

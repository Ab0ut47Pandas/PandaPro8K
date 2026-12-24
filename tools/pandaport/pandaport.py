#!/usr/bin/env python3
"""PandaPort: automated offline _Key candidate builder for PandaPro8K.

Given stock GameSir G7 Pro 8K _Key packages (and optionally the matching
_No_Key packages) plus an edits file describing the HID fixes, this tool:

  1. parses and CRC-validates the UFW containers,
  2. derives each package's container parameter in memory (never printed,
     logged, or written anywhere),
  3. verifies _Key and _No_Key decode to identical applications,
  4. round-trips each unmodified package byte-for-byte as a control,
  5. locates each edit site by exact pattern match (refusing ambiguity),
  6. applies the edits, repacks both flash copies, and re-validates by
     re-parsing, checking changed-byte counts, non-flash entries, and
     exact reversal back to stock,
  7. writes UNTESTED candidate packages, XOR delta manifests, and a
     validation report.

It never touches hardware. Flashing, preflight checks, and the decision
to trial a candidate remain manual steps.

The `locate` subcommand helps port edits to a future firmware: it scores
candidate edit sites in a new package by context similarity to the
reference version and reports the best matches for human review. It does
not build anything.

Usage:
  pandaport.py build --edits edits.json --out outdir \
      --controller-key GS_..._DV_V242_Key.ufw \
      --controller-nokey GS_..._DV_V242_No_Key.ufw \
      --receiver-key GS_..._DG_V142_Key.ufw \
      --receiver-nokey GS_..._DG_V142_No_Key.ufw

  pandaport.py locate --edits edits.json \
      --controller-key NEW_DV_Key.ufw --receiver-key NEW_DG_Key.ufw
"""
import argparse
import binascii
import hashlib
import json
import struct
import sys
from pathlib import Path

DEFAULT_PARAMETER = 0xFFFF


def crc(data: bytes) -> int:
    return binascii.crc_hqx(data, 0)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def transform(data: bytes, parameter: int = DEFAULT_PARAMETER) -> bytes:
    out = bytearray()
    state = parameter & 0xFFFF
    for value in data:
        out.append(value ^ (state & 0xFF))
        state = ((state << 1) ^ (0x1021 if state & 0x8000 else 0)) & 0xFFFF
    return bytes(out)


def transform_blocks(data: bytes, parameter: int, base: int = 0) -> bytes:
    return b"".join(
        transform(data[i:i + 32], parameter ^ (((base + i) >> 2) & 0xFFFF))
        for i in range(0, len(data), 32)
    )


def cstr(data: bytes) -> str:
    return data.split(b"\0")[0].decode("ascii", errors="replace")


def parse_records(data: bytes, decoder) -> list:
    records = []
    for at in range(0, min(len(data), 32768) - 31, 32):
        plain = decoder(data[at:at + 32], at)
        head_crc, body_crc, offset, size = struct.unpack_from("<HHII", plain)
        if crc(plain[2:]) != head_crc:
            break
        records.append({"name": cstr(plain[16:32]), "offset": offset,
                        "size": size, "crc": body_crc, "index": len(records)})
    return records


def derive_parameter(entries, data: bytes):
    """Derive the package parameter in memory from the known config prefix. Never output it."""
    isd = next(e for e in entries if e["kind"] == 0x34)
    body = data[isd["offset"]:isd["offset"] + isd["size"]]
    block = body[:32]
    prefixes = [b"\n" * n + b"[EXTRA_CFG_PARAM]" for n in (14, 9)]
    prefixes.append(b"#" * 32)
    for prefix in prefixes:
        low = block[0] ^ prefix[0]
        for high in range(256):
            block_parameter = (high << 8) | low
            if not transform(block, block_parameter).startswith(prefix):
                continue
            candidate = block_parameter ^ ((isd["offset"] >> 2) & 0xFFFF)
            if crc(transform_blocks(body, candidate, isd["offset"])) == isd["crc"]:
                return candidate
    if crc(transform_blocks(body, DEFAULT_PARAMETER, isd["offset"])) == isd["crc"]:
        return DEFAULT_PARAMETER
    return None


def parse_flash(body: bytes, parameter: int) -> dict:
    top = parse_records(body[32:], lambda b, at: transform(b))
    app_dir = next(e for e in top if e["name"] == "app_dir_head")
    base = app_dir["offset"]
    records = parse_records(body[base:], lambda b, at: transform_blocks(b, parameter, at))
    area_head = records[0]
    if area_head["name"] != "app_area_head":
        raise ValueError("unexpected app area head")
    area = transform_blocks(body[base:base + area_head["size"]], parameter, 0)
    if crc(area[32:]) != area_head["crc"]:
        raise ValueError("app area CRC mismatch")
    app = next(e for e in records if e["name"] == "app.bin")
    app_plain = area[app["offset"]:app["offset"] + app["size"]]
    if crc(app_plain) != app["crc"]:
        raise ValueError("app CRC mismatch")
    return {"base": base, "records": records, "area_head": area_head,
            "app": app, "app_plain": app_plain}


def parse_package(data: bytes) -> dict:
    head = transform(data[:64])
    head_crc, table_crc, file_size, count = struct.unpack_from("<HHIH", head)
    if file_size != len(data) or crc(head[2:]) != head_crc:
        raise ValueError("invalid firmware header")
    table = data[64:64 + count * 80]
    if crc(table) != table_crc:
        raise ValueError("entry table CRC mismatch")
    entries = []
    for i in range(count):
        e = transform(table[i * 80:(i + 1) * 80])
        kind, index, body_crc = struct.unpack_from("<HHH", e)
        offset, size, padded = struct.unpack_from("<III", e, 8)
        if offset + size > len(data):
            raise ValueError("entry outside package")
        entries.append({"kind": kind, "index": index, "crc": body_crc,
                        "offset": offset, "size": size, "padded": padded,
                        "name": cstr(e[64:80]), "slot": i})
    parameter = derive_parameter(entries, data)
    if parameter is None:
        raise ValueError("package parameter derivation failed; format may have changed")
    isd = next(e for e in entries if e["kind"] == 0x34)
    config = transform_blocks(data[isd["offset"]:isd["offset"] + isd["size"]],
                             parameter, isd["offset"])
    if crc(config) != isd["crc"]:
        raise ValueError("config CRC mismatch")
    flashes = {}
    for e in entries:
        if e["kind"] in (0, 0x20):
            body = data[e["offset"]:e["offset"] + e["size"]]
            if crc(body) != e["crc"]:
                raise ValueError("flash entry CRC mismatch")
            flashes[e["kind"]] = parse_flash(body, parameter)
    if not flashes:
        raise ValueError("no flash entries found")
    apps = {k: v["app_plain"] for k, v in flashes.items()}
    if len(set(apps.values())) != 1:
        raise ValueError("flash copies disagree")
    return {"entries": entries, "parameter": parameter, "config": config,
            "flashes": flashes, "app": next(iter(apps.values())),
            "chip_label": cstr(head[16:])}


def patch_flash(body: bytes, parameter: int, replacement: bytes) -> bytes:
    info = parse_flash(body, parameter)
    base, app = info["base"], info["app"]
    if len(replacement) != app["size"]:
        raise ValueError("replacement app size mismatch")
    area = bytearray(transform_blocks(
        body[base:base + info["area_head"]["size"]], parameter, 0))
    area[app["offset"]:app["offset"] + app["size"]] = replacement
    at = app["index"] * 32
    struct.pack_into("<H", area, at + 2,
                     crc(bytes(area[app["offset"]:app["offset"] + app["size"]])))
    struct.pack_into("<H", area, at, crc(bytes(area[at + 2:at + 32])))
    struct.pack_into("<H", area, 2, crc(bytes(area[32:])))
    struct.pack_into("<H", area, 0, crc(bytes(area[2:32])))
    out = bytearray(body)
    out[base:base + len(area)] = transform_blocks(bytes(area), parameter, 0)
    if parse_flash(bytes(out), parameter)["app_plain"] != replacement:
        raise ValueError("rebuilt flash does not decode to replacement app")
    return bytes(out)


def repack(data: bytes, parsed: dict, replacement: bytes) -> bytes:
    out = bytearray(data)
    for e in parsed["entries"]:
        if e["kind"] not in (0, 0x20):
            continue
        old = data[e["offset"]:e["offset"] + e["size"]]
        new = patch_flash(old, parsed["parameter"], replacement)
        out[e["offset"]:e["offset"] + e["size"]] = new
        slot = 64 + e["slot"] * 80
        record = bytearray(transform(data[slot:slot + 80]))
        struct.pack_into("<H", record, 4, crc(new))
        out[slot:slot + 80] = transform(bytes(record))
    header = bytearray(transform(data[:64]))
    struct.pack_into("<H", header, 2,
                     crc(bytes(out[64:64 + len(parsed["entries"]) * 80])))
    struct.pack_into("<H", header, 0, crc(bytes(header[2:])))
    out[:64] = transform(bytes(header))
    return bytes(out)


def changed(a: bytes, b: bytes) -> int:
    return sum(1 for x, y in zip(a, b) if x != y)


def delta_manifest(mid, component, version, stock_name, stock, result):
    changes = []
    i = 0
    while i < len(stock):
        if stock[i] == result[i]:
            i += 1
            continue
        j = i
        while j < len(stock) and stock[j] != result[j]:
            j += 1
        changes.append({"offset": i, "xor": bytes(
            a ^ b for a, b in zip(stock[i:j], result[i:j])).hex()})
        i = j
    return {
        "schema": 1, "id": mid, "component": component,
        "base_version": version,
        "status": "Candidate - verify hashes and preflight before flashing",
        "source_name": stock_name, "size": len(stock),
        "source_sha256": sha(stock), "result_sha256": sha(result),
        "changed_package_bytes": sum(
            len(bytes.fromhex(c["xor"])) for c in changes),
        "changes": changes,
    }


def locate_edit(app: bytes, edit: dict) -> int:
    """Exact pattern location. Refuses missing or ambiguous matches."""
    pattern = bytes.fromhex(edit["pattern"])
    positions = []
    start = 0
    while True:
        at = app.find(pattern, start)
        if at < 0:
            break
        positions.append(at)
        start = at + 1
    if len(positions) != 1:
        raise ValueError(
            f"edit '{edit['name']}': pattern matched {len(positions)} times, "
            "expected exactly 1. The firmware layout has changed; "
            "re-locate this edit manually before building.")
    return positions[0] + edit["pattern_edit_offset"]


def apply_edits(app: bytes, edits) -> tuple:
    out = bytearray(app)
    located = []
    for edit in edits:
        before = bytes.fromhex(edit["before"])
        after = bytes.fromhex(edit["after"])
        if len(before) != len(after):
            raise ValueError(f"edit '{edit['name']}': before/after length differ")
        at = locate_edit(app, edit)
        if bytes(out[at:at + len(before)]) != before:
            raise ValueError(f"edit '{edit['name']}': bytes at located site differ")
        out[at:at + len(after)] = after
        located.append({"name": edit["name"], "app_offset": at})
    return bytes(out), located


def build_component(name, spec, key_path, nokey_path, out_dir) -> dict:
    raw = Path(key_path).read_bytes()
    if spec.get("stock_key_sha256") and sha(raw) != spec["stock_key_sha256"]:
        raise ValueError(f"{name}: stock _Key hash mismatch; refusing")
    parsed = parse_package(raw)
    result = {
        "stock_key_file": Path(key_path).name,
        "stock_key_sha256": sha(raw),
        "size": len(raw),
        "chip_label": parsed["chip_label"],
        "parameter_derived": True,
        "parameter_is_default": parsed["parameter"] == DEFAULT_PARAMETER,
        "stock_app_sha256": sha(parsed["app"]),
        "config_sha256": sha(parsed["config"]),
    }
    if nokey_path:
        nraw = Path(nokey_path).read_bytes()
        if spec.get("stock_nokey_sha256") and sha(nraw) != spec["stock_nokey_sha256"]:
            raise ValueError(f"{name}: stock _No_Key hash mismatch; refusing")
        nparsed = parse_package(nraw)
        result["nokey_app_identical"] = nparsed["app"] == parsed["app"]
        result["nokey_config_identical"] = nparsed["config"] == parsed["config"]
        if not result["nokey_app_identical"]:
            raise ValueError(f"{name}: _Key/_No_Key applications differ; "
                             "edits must be re-validated for _Key")
    # Control: unmodified round-trip must be byte-identical.
    if repack(raw, parsed, parsed["app"]) != raw:
        raise ValueError(f"{name}: unmodified round-trip not byte-identical; refusing")
    result["unmodified_roundtrip_byte_identical"] = True

    patched_app, located = apply_edits(parsed["app"], spec["edits"])
    result["edits_located"] = located
    result["patched_app_sha256"] = sha(patched_app)
    result["app_bytes_changed"] = changed(parsed["app"], patched_app)
    if spec.get("patched_app_sha256") and \
            result["patched_app_sha256"] != spec["patched_app_sha256"]:
        raise ValueError(f"{name}: patched app hash differs from expected; refusing")

    candidate = repack(raw, parsed, patched_app)
    reparsed = parse_package(candidate)
    if reparsed["app"] != patched_app or reparsed["config"] != parsed["config"]:
        raise ValueError(f"{name}: candidate does not re-parse as expected")
    before_bodies = {e["slot"]: raw[e["offset"]:e["offset"] + e["size"]]
                     for e in parsed["entries"]}
    after_bodies = {e["slot"]: candidate[e["offset"]:e["offset"] + e["size"]]
                    for e in reparsed["entries"]}
    non_flash_same = all(
        before_bodies[e["slot"]] == after_bodies[e["slot"]]
        for e in parsed["entries"] if e["kind"] not in (0, 0x20))
    if not non_flash_same:
        raise ValueError(f"{name}: non-flash entries changed; refusing")
    if repack(candidate, reparsed, parsed["app"]) != raw:
        raise ValueError(f"{name}: reversal to stock not byte-identical; refusing")

    cand_name = spec["candidate_name"]
    (out_dir / cand_name).write_bytes(candidate)
    manifest = delta_manifest(spec["manifest_id"], name, spec["version"],
                              Path(key_path).name, raw, candidate)
    (out_dir / f"{spec['manifest_id']}-manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    result.update({
        "candidate_file": cand_name,
        "candidate_sha256": sha(candidate),
        "container_bytes_changed": changed(raw, candidate),
        "non_flash_entries_unchanged": True,
        "reversal_byte_identical": True,
        "manifest_file": f"{spec['manifest_id']}-manifest.json",
    })
    return result


def cmd_build(args) -> int:
    edits = json.loads(Path(args.edits).read_text(encoding="utf-8"))
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = {
        "controller": (args.controller_key, args.controller_nokey),
        "receiver": (args.receiver_key, args.receiver_nokey),
    }
    report = {"hardware_tested": False, "parameter_values_recorded": False,
              "components": {}}
    for name, spec in edits["components"].items():
        key_path, nokey_path = paths[name]
        if not key_path:
            print(f"skipping {name}: no --{name}-key given")
            continue
        report["components"][name] = build_component(
            name, spec, key_path, nokey_path, out_dir)
        c = report["components"][name]
        print(f"{name}: candidate {c['candidate_sha256']}")
        print(f"  app bytes changed {c['app_bytes_changed']}, "
              f"container bytes changed {c['container_bytes_changed']}, "
              f"round-trip ok, reversal ok")
    (out_dir / "validation.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("Candidates are UNTESTED. Preflight-check before any flash.")
    return 0


def cmd_locate(args) -> int:
    """Score likely edit sites in a future firmware for human review."""
    edits = json.loads(Path(args.edits).read_text(encoding="utf-8"))
    paths = {"controller": args.controller_key, "receiver": args.receiver_key}
    for name, spec in edits["components"].items():
        if not paths[name]:
            continue
        app = parse_package(Path(paths[name]).read_bytes())["app"]
        print(f"== {name} (app {len(app)} bytes, sha256 {sha(app)})")
        for edit in spec["edits"]:
            before = bytes.fromhex(edit["before"])
            pattern = bytes.fromhex(edit["pattern"])
            edit_at = edit["pattern_edit_offset"]
            exact = []
            start = 0
            while True:
                at = app.find(pattern, start)
                if at < 0:
                    break
                exact.append(at + edit_at)
                start = at + 1
            if exact:
                print(f"  {edit['name']}: exact pattern match at "
                      f"{[hex(x) for x in exact]}")
                continue
            # Fuzzy: score every occurrence of the before-bytes by how
            # much of the surrounding reference context still matches.
            scored = []
            start = 0
            while True:
                at = app.find(before, start)
                if at < 0:
                    break
                ctx_start = at - edit_at
                score = 0
                for i, b in enumerate(pattern):
                    pos = ctx_start + i
                    if edit_at <= i < edit_at + len(before):
                        continue
                    if 0 <= pos < len(app) and app[pos] == b:
                        score += 1
                scored.append((score, at))
                start = at + 1
            scored.sort(reverse=True)
            total = len(pattern) - len(before)
            print(f"  {edit['name']}: no exact match; top candidates "
                  f"(context score / {total}):")
            for score, at in scored[:5]:
                print(f"    {hex(at)}  score {score}")
            if not scored:
                print("    before-bytes not found at all; the instruction "
                      "itself has changed and needs manual analysis")
    print("Locate results are proposals only. Verify each site in "
          "disassembly before updating the edits file.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    for cmd in ("build", "locate"):
        p = sub.add_parser(cmd)
        p.add_argument("--edits", required=True)
        p.add_argument("--controller-key")
        p.add_argument("--receiver-key")
        if cmd == "build":
            p.add_argument("--controller-nokey")
            p.add_argument("--receiver-nokey")
            p.add_argument("--out", required=True)
    args = parser.parse_args()
    try:
        return cmd_build(args) if args.cmd == "build" else cmd_locate(args)
    except (ValueError, KeyError, StopIteration) as exc:
        print(f"REFUSING: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

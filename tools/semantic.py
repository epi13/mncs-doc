"""Read-only Environment wire and Markdown codec for the MNCS rendering plan.

Only bounded data crosses the CLI boundary. No renderer import, output path,
shell, or write capability comes from the source model.
"""
import argparse
import base64
import hashlib
import json
import os
import stat
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
LIMIT = 16 * 1024 * 1024


def identity(value):
    data = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode()
    return "sha256:" + hashlib.sha256(data).hexdigest()


def sequence(kind, values):
    return {"sequence": {"values": [{kind: {"value": int(v)}} for v in values]}}


def label(value):
    # Protocol labels are bounded ASCII. Preserve unknown rather than truncating.
    if not isinstance(value, str) or len(value) > 64 or not value.isascii():
        value = ""
    return sequence("byte", value.encode("ascii"))


def integer(value):
    return {"integer": {"value": int(value)}}


def observations(values):
    items = values.get("intent", {}).get("milestones", [])
    if not isinstance(items, list) or len(items) > 64:
        raise ValueError("invalid milestone inventory")
    indices = {item["id"]: index for index, item in enumerate(items)}
    if len(indices) != len(items):
        raise ValueError("duplicate milestone identity")
    rows, ids = [], []
    for item in items:
        proof = values.get("evidence", {}).get(item.get("evidence"), {})
        slot = item.get("subject_slot")
        receipt = {k: v for k, v in proof.items() if k != "receipt_identity"}
        refs = {indices.get(d, len(items)) for d in item.get("dependencies", [])}
        rows.append((
            label(proof.get("verdict")), label(proof.get("schema_version")),
            integer(bool(proof.get("producer"))), integer(bool(proof.get("validation"))),
            integer(proof.get("receipt_identity") == identity(receipt)),
            integer(slot in values and proof.get("subject_identity") == identity(values[slot])),
            integer(bool(item.get("blockers"))), sequence("integer", sorted(refs)),
        ))
        ids.append(identity(proof) if proof else None)
    columns = [{"sequence": {"values": [row[i] for row in rows]}} for i in range(8)]
    return items, ids, columns


def native_words(module, function, args):
    with tempfile.TemporaryDirectory() as directory:
        wire = Path(directory) / "arguments.json"
        wire.write_text(json.dumps(args), encoding="utf-8")
        result = subprocess.run(
            ["mncs-gen10", "call", f"native/mncs/doc/{module}.mncs", "--library", "native",
             "--module", f"mncs.doc.{module}.v1", "--function", function,
             "--args", str(wire), "--step-budget", "2000000", "--no-cache"],
            capture_output=True, cwd=ROOT, timeout=90, check=True)
    call = json.loads(result.stdout)["call"]
    if call["status"] != "returned" or call["backend"] != "mncs-research-bytecode":
        raise ValueError("native render decision unavailable")
    return [v["integer"]["value"] for v in call["returned"][0]["sequence"]["values"]]


def render(model, route):
    values = model["values"]
    items, ids, rows = observations(values)
    caps = values.get("capabilities") or []
    args = [
        sequence("byte", route.encode("ascii")),
        label(model.get("schema_version")),
        {"boolean": {"value": model["identity"] == identity(
            {k: v for k, v in model.items() if k != "identity"})}},
        integer(len(caps)), *rows,
    ]
    words = native_words("render_plan", "render_fields", args)
    if len(words) != 66 or words[0] == 0:
        raise ValueError("source identity, schema or route refused")
    tag, metadata, *states = words
    if tag == 1:
        limit = metadata
        lines = ["## Project entry", "", str(values.get("purpose", "Purpose unavailable.")), ""]
        for command in values.get("entry") or []:
            lines += ["```bash", command, "```", ""]
        lines += ["Declared capabilities (declarations do not establish execution health):", ""]
        for cap in sorted(caps, key=lambda row: row["contract"])[:limit]:
            lines += [f"- `{cap['contract']}/{cap['version']}` — {cap['kind']} ({cap['stability']})"]
        if len(caps) > limit:
            lines += ["- Full inventory: `.mncs/project-view.json`."]
        lines += ["", "Semantic sources and ownership: `.mncs/projections.json`."]
    elif tag == 2:
        return {"schema_version": "mncs.project-view/1", "source_identity": model["identity"],
                "repository": values.get("repository"), "purpose": values.get("purpose"),
                "capabilities": values.get("capabilities", []), "dependencies": values.get("dependencies", []),
                "structure": values.get("structure", {}), "entry": values.get("entry", [])}
    elif tag == 3:
        lines = ["## Declared structure", ""]
        for surface in values.get("structure", {}).get("surfaces", []):
            lines += [f"- `{surface['path']}` — {surface['class']}" +
                      (f"; {surface['note']}" if surface.get("note") else "")]
    elif tag == 4:
        return values.get("capabilities", [])
    elif tag == 5:
        return values.get("dependencies", [])
    elif tag in (6, 7):
        labels = ("open", "complete", "blocked", "unknown")
        board = [dict(item, state=labels[state], evidence_identity=eid)
                 for i, (item, state, eid) in enumerate(zip(items, states, ids))
                 if tag == 6 or metadata & (1 << i)]
        if tag == 7:
            return board
        lines = ["## Evidence-bound roadmap", ""]
        for row in board:
            lines += [f"- **{row['state']}** — {row['title']} (`{row['id']}`)"]
            lines += [f"  - {blocker}" for blocker in row.get("blockers", [])]
        if not board:
            lines += ["No execution milestones declared."]
    elif tag == 8 and len(values) == 1 and isinstance(next(iter(values.values())), str):
        return next(iter(values.values()))
    else:
        raise ValueError("invalid projection data")
    return "\n".join(lines) + "\n"


BEGIN = b"<!-- MNCS:generated:begin -->"
END = b"<!-- MNCS:generated:end -->"
WIRE_LIMIT = 2 * 1024 * 1024


def read_regular(path):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_size > LIMIT:
        raise ValueError("bounded regular input required")
    # Refuse swapped inputs and avoid blocking if a FIFO replaced the file.
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags | getattr(os, "O_BINARY", 0)), "rb") as stream:
        opened = os.fstat(stream.fileno())
        if not stat.S_ISREG(opened.st_mode) or not os.path.samestat(info, opened):
            raise ValueError("input moved")
        data = stream.read(LIMIT + 1)
    if len(data) != info.st_size or len(data) > LIMIT:
        raise ValueError("input changed or excessive")
    return data


def region_envelope(args):
    if not 0 <= args.sources < 2**64:
        raise ValueError("invalid source count")
    try:
        current = read_regular(args.document)
        digest = hashlib.sha256(current).hexdigest()
    except FileNotFoundError:
        if args.document.is_symlink() or args.document.exists():
            raise
        current, digest = b"", None
    generated = read_regular(args.generated)
    if BEGIN in generated or END in generated:
        raise ValueError("generated bytes contain region markers")
    body = generated.decode("utf-8").rstrip("\n").encode("utf-8")
    begin, end = max(0, current.find(BEGIN)), max(0, current.find(END))
    fields = (len(current), current.count(BEGIN), current.count(END),
              begin, begin + len(BEGIN), end, end + len(END),
              int(args.create), args.sources, args.template_present)
    words = native_words("projection", "region_plan",
                         [integer(value) for value in fields])
    if len(words) != 5 or any(type(w) is not int for w in words):
        raise ValueError("invalid region response")
    status, admitted, reason, start, stop = words
    if status not in (0, 1, 2) or admitted not in (0, 1) or reason not in range(6):
        raise ValueError("invalid region decision")
    result = {"schema_version": "mncs.doc.region-admission/1", "status": status,
              "admit": bool(admitted), "reason": reason, "document_sha256": digest}
    if admitted:
        wrapped = b"\n".join((BEGIN, body, END))
        if status == 2 and 0 <= start < stop <= len(current):
            expected = current[:start] + wrapped + current[stop:]
        elif status == 0 and args.create:
            prefix = current.rstrip(b"\n")
            expected = prefix + (b"\n\n" if prefix else b"") + wrapped + b"\n"
        else:
            raise ValueError("inconsistent region bounds")
        if len(expected) > WIRE_LIMIT:
            raise ValueError("oversized result")
        result["expected_base64"] = base64.b64encode(expected).decode("ascii")
    wire = (json.dumps(result, sort_keys=True) + "\n").encode("ascii")
    if len(wire) > WIRE_LIMIT:
        raise ValueError("oversized envelope")
    return wire


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    if sys.argv[1:2] == ["project-admit"]:
        parser.add_argument("command", choices=["project-admit"])
        parser.add_argument("--document", required=True, type=Path)
        parser.add_argument("--generated", required=True, type=Path)
        parser.add_argument("--sources", required=True, type=int)
        parser.add_argument("--template-present", required=True, type=int, choices=[0, 1])
        parser.add_argument("--result-envelope", required=True, action="store_true")
        parser.add_argument("--create", action="store_true")
        sys.stdout.buffer.write(region_envelope(parser.parse_args()))
        return
    parser.add_argument("command", choices=["semantic-project"])
    parser.add_argument("--state", required=True, type=Path)
    parser.add_argument("--route", required=True)
    parser.add_argument("--result-envelope", action="store_true")
    args = parser.parse_args()
    if args.state.is_symlink() or not args.state.is_file():
        raise ValueError("regular semantic state required")
    with args.state.open("rb") as stream:
        raw = stream.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise ValueError("semantic state exceeds transport bound")
    model = json.loads(raw.decode("utf-8"))
    value = render(model, args.route)
    text = value if isinstance(value, str) else json.dumps(
        value, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    if args.result_envelope:
        text = json.dumps({"schema_version": "mncs.projection-render-result/1",
                           "source_identity": model["identity"], "version": "1",
                           "renderer": args.route, "content": text, "native": []},
                          ensure_ascii=False, sort_keys=True) + "\n"
    sys.stdout.buffer.write(text.encode("utf-8"))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError,
            RecursionError, subprocess.SubprocessError) as error:
        print("semantic projection unavailable:", type(error).__name__, file=sys.stderr)
        raise SystemExit(2)

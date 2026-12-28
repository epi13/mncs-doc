"""Read-only Environment wire and Markdown codec for the MNCS rendering plan.

Only bounded data crosses the CLI boundary. No renderer import, output path,
shell, or write capability comes from the source model.
"""
import argparse
import hashlib
import json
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
        deps = set(item.get("dependencies", []))
        rows.append((
            {"fail": 0, "pass": 1}.get(proof.get("verdict"), 2),
            proof.get("schema_version") == "mncs.semantic-evidence/1",
            bool(proof.get("producer")), bool(proof.get("validation")),
            proof.get("receipt_identity") == identity(receipt),
            slot in values and proof.get("subject_identity") == identity(values[slot]),
            bool(item.get("blockers")), sum(1 << indices[d] for d in deps if d in indices),
            deps <= indices.keys(),
        ))
        ids.append(identity(proof) if proof else None)
    return items, ids, [sequence("integer", [row[i] for row in rows]) for i in range(9)]


def render(model, route):
    values = model["values"]
    items, ids, rows = observations(values)
    caps = values.get("capabilities") or []
    args = [
        sequence("byte", route.encode("ascii")),
        {"boolean": {"value": model.get("schema_version") == "mncs.semantic-state/1"}},
        {"boolean": {"value": model["identity"] == identity(
            {k: v for k, v in model.items() if k != "identity"})}},
        {"integer": {"value": len(caps)}}, *rows,
    ]
    with tempfile.TemporaryDirectory() as directory:
        wire = Path(directory) / "arguments.json"
        wire.write_text(json.dumps(args), encoding="utf-8")
        result = subprocess.run(
            ["mncs-gen10", "call", "native/mncs/doc/render_plan.mncs", "--library", "native",
             "--module", "mncs.doc.render_plan.v1", "--function", "plan",
             "--args", str(wire), "--step-budget", "2000000", "--no-cache"],
            capture_output=True, cwd=ROOT, timeout=90, check=True)
    call = json.loads(result.stdout)["call"]
    if call["status"] != "returned" or call["backend"] != "mncs-research-bytecode":
        raise ValueError("native render decision unavailable")
    words = [v["integer"]["value"] for v in call["returned"][0]["sequence"]["values"]]
    if len(words) != 66 or words[0] == 0:
        raise ValueError("source identity, schema or route refused")
    tag, limit, *states = words
    if tag == 1:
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
                 for item, state, eid in zip(items, states, ids)]
        if tag == 7:
            return [row for row in board if row["state"] != "complete"]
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


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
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

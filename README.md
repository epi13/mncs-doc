# mncs-doc

<!-- MNCS:generated:begin -->
## Project entry

mncs-doc owns the documentation semantic model, xref resolution, validation, example linkage, renderers, and indexes; language/compiler/project facts remain owned by their source repositories and are consumed read-only.

Declared capabilities (declarations do not establish execution health):

- `documentation-index/1` — semantic-documentation-index (experimental)
- `documentation-model/1` — semantic-documentation-model (experimental)
- `documentation-projection/1` — deterministic-markdown-projection (experimental)
- `documentation-validation/1` — documentation-validation-report (experimental)
- `semantic-interpretation/1` — ephemeral-semantic-project-interpretation (experimental)
- `structured-document/1` — document-infrastructure (experimental)

Semantic sources and ownership: `.mncs/projections.json`.
<!-- MNCS:generated:end -->

The canonical MNCS documentation system: documentation as a derived,
identity-aware, verifiable view of the actual system.

```
compiler inventories + authored comments + repo identity
-> documentation model -> Markdown / HTML / text + index + validation
```

## What Doc owns

The documentation semantic model, extraction from canonical metadata,
identity-based cross references, structural validation, example-to-test
linkage, renderers, semantic indexes, and stale-doc detection.  See
[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

Doc does not own language semantics, compiler symbol authority, project
topology, test verdicts, or persistence; those stay with their owners
and are consumed read-only.

## Quick start

Use the [native projection operations](docs/LIVE_PROJECTIONS.md) for a flat,
single-writer workspace. For Environment semantic state, run the read-only
codec from the repository root with the installed Gen-10 CLI on PATH.

```sh
python3 tools/semantic.py semantic-project --state tests/fixtures/semantic-state.json --route machine.project-view --result-envelope
mncs-gen10 test tests/native/render_plan_tests.mncs --library native --library ../mncs-test/native --format text
```

The [provider contract](docs/LIVE_PROJECTIONS.md#environment-semantic-state)
covers the supported routes and limits. The historical extraction,
validation and index commands in older documentation relied on retired
host tools. Their source declarations alone do not establish availability.

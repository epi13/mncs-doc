# Native projection operations

Run from mncs-doc with sibling library checkouts. Use a single-writer
directory for the flat file grant.

```sh
root=$(mktemp -d)
cp .mncs/project.json "$root/"
printf '%s\n' '{}' > "$root/rfc-source.json"
printf '%s\n' 'Introduction' '<!-- MNCS:generated:begin -->' 'old' '<!-- MNCS:generated:end -->' 'Notes' > "$root/README.md"
run_doc() {
  mncs-gen10 run-app apps/mncs-doc-live.json \
    --library ../mncs-stdlib/library --library ../mncs-test/native \
    --step-budget 20000000 --grant-fs "fs_root=$root" -- "$@"
}
run_doc project-view
run_doc verify
run_doc readme
run_doc selective
run_doc ambient
```

The project view uses a fixed mncs-doc template and the SHA-256 of the
entire input. Supply the trusted mncs-doc manifest. The engine does
not validate JSON schemas. Verification compares every output byte.
The RFC index tracks the digest of rfc-source.json. Selective and
ambient each perform one maintenance pass over these two outputs.
README changes require a separate readme command.

Sources are bounded to 16,384 bytes. Larger inputs may require a higher
step budget. The README and replacement must each fit in 1,024 bytes.
The full repository README exceeds this limit. Oversized README files
and ambiguous markers are rejected before publication. Provider repair
requires an explicit process grant and verifies before and after repair.

## Environment semantic state

The read-only documentation-projection provider accepts the semantic-project
command with --state and --route. Add --result-envelope to return
mncs.projection-render-result/1 for Environment. The interpretation provider
supplies semantic-project as a fixed argument. Each call reads one regular
UTF-8 state file up to 16 MiB, compares the canonical source identity, and
invokes the installed mncs-gen10 CLI with no process or filesystem grants
for native code. It writes only to stdout and private temporary transport
storage. Environment owns publication, claims and output validation.

The native render plan selects human.repository-overview, human.structure,
human.roadmap, machine.project-view, machine.verbatim-copy,
query.capabilities, query.dependencies or query.blockers. It limits the
overview to twelve capabilities and evaluates at most 64 ordered milestones
through mncs.doc.state.v1. A stale identity, unknown route, missing native
runtime or malformed decision fails closed. Repository-specific modules,
arbitrary output paths and legacy project-apply operations are unsupported.
The independent flat-file CLI still uses its fixed Doc template.

## Read-only region admission

Use `project-admit --document PATH --generated PATH --sources N --template-present 0|1 --result-envelope`.
The caller selects authorized inputs. Each must be a regular file up to
16 MiB. The optional `--create` allows a missing region. A lone, reversed
or duplicate marker is invalid even with creation enabled. Doc computes
byte spans and returns the native classification and admission decision in
`mncs.doc.region-admission/1`. Status 0 means missing, 1 invalid and 2 valid.
A refusal has `admit` false and omits the candidate. Exit zero alone does
not mean admission.

On admission, decode `expected_base64` as the complete candidate and compare
`document_sha256` to the lowercase hex SHA-256 of the original bytes, or null
for an absent document. The entire response is limited to 2 MiB. Recheck
the preimage, authority and ownership before any change. Doc accepts no
output path and never writes to the document.

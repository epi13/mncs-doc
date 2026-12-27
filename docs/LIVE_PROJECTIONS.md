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

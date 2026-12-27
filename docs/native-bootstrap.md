# Gen-10 Native MNCS-Doc Bootstrap & 11-Repository Qualification

`mncs-doc` is implemented in pure MNCS (`native/mncs/doc/*.mncs`, `tests/native/*.mncs`, and `tests/fixtures/*.mncs`) with zero maintained host-language implementation files. All `.mncs/*.json` semantic artifacts and `docs/*.md` architecture/RFC documents remain preserved untouched.

## Native Modules & 11-Repository Ecosystem Integration

- `native/mncs/doc/semantic_projection.mncs` (`mncs.doc.semantic_projection.v1`) — canonical native semantic document and multi-projection core:
  - Selective semantic invalidation & incremental regeneration (`plan_incremental_regeneration`), regenerating only projections whose `dependency_mask` intersects `changed_mask` or whose epoch/digest drifted, while refusing regeneration over invalid/ambiguous regions to preserve human-authored prose.
  - Rights & Provenance separation (`authorize_projection_op`): read-only inspection and projection generation never implicitly authorize mutating authoritative semantic sources (`implicit_source_mutation_blocked = true`).
  - Atomic temp-validate-replace verification & interrupted-write recovery (`verify_atomic_replacement`), preserving the previous valid projection untouched on interrupted or unvalidated writes.
  - Deterministic `mncs-write` foundations (`map_source_to_projection`), explicitly distinguishing editable authoritative source spans from read-only generated projection spans.
- `native/mncs/doc/orchestrator.mncs` (`mncs.doc.orchestrator.v1`) — composes **ALL 11 Gen-10 repositories** (`mncs-doc`, `MNCS-Commons`, `RAVEL`, `mncs-atlas`, `mncs-doctor`, `mncs-debug`, `mncs-vm`, `mncs-environment`, `mncs-fabric`, `mncs-platform`, `mncs-stdlib`), native CLI parser (`project`, `verify`, `freshness`, `view`, `region`, `write-map`, `status`), and standalone `doc_project_and_verify` entry point.
- Preserved native modules: `model.mncs`, `projection.mncs` (`7/7` native tests PASS), `provider.mncs`, `region.mncs`, `state.mncs`.
- New native suites: `tests/native/semantic_projection_tests.mncs` (`1/1 PASS` via `mncs-gen10 test`) and `tests/native/orchestrator_eleven_repo_tests.mncs` (`1/1 PASS` via 11-repo Gen-10 VM).

## Standalone Bootstrap & Local Measurements

- **Full 11-repository VM artifact** (`mncs.doc.orchestrator.v1::doc_project_and_verify`): `sha256:4715eb2a03010cc4fc70eabf68d6176b682043334b9d00922b6180f1a46a1963` (13.838 s MNCS → VM artifact).
- **Transitional standalone ELF** (Gen-10 → transitional C11 → `gcc -O2 -lm`, 51.141 s):
  - Footprint: **717,632 bytes** (~700.8 KiB)
  - Peak RSS: **4,444 KiB** (~4.3 MiB)
  - Zero-toolchain throughput (`env -i PATH=/nonexistent`, 50-run average): **1.55 ms/call** (**644.5 calls/s**)
  - Cross-surface transition digest: `2526640510994631183`
- **Compact constrained-worker artifact** (`mncs.doc.semantic_projection.v1::verify_atomic_replacement`): `sha256:7d59a86e44ee9fb2fd9f97d51d8084bc66141d6ca76caf3cc8834a40cdc375de` (9,110 bytes generated C11).

## Live Heterogeneous Qualification (4 Surfaces)

All remote workers executed the native binary phase under `PATH=/nonexistent` via the enrolled Fabric controller (`mncs-fabric` `0.2.0a31`):

| Surface | Worker ID | Artifact | Outcome | Receipt Identity | Notes |
| --- | --- | --- | --- | --- | --- |
| Fedora Linux (x86_64/glibc) | local | Full 11-repo ELF (`717,632 B`) | **PASS** | local verified | `1.55 ms/call`, `4,444 KiB` RSS |
| Alpine Linux (x86_64/musl) | `collamore02-alpine` | Full 11-repo ELF | **PASS** | `a66038e436c2f1d5f1a28edd5f9e2fccbf86f646aab81ac27c87c55c7af83863` | `exit_code=0`, `59,941.6 ms` e2e, `98 B` stdout |
| FreeBSD (amd64) | `worker-04` | Full 11-repo ELF | **PASS** | `d29dc4942d146633d82acefd9f57c54227d3da0d610c38c0523a51c5af788c7c` | `exit_code=0`, `39,958.8 ms` e2e, `98 B` stdout |
| Raspberry Pi Zero 2 W (ARM64) | `raspberry-pi` | Compact artifact (`9.1 KB` C11) | **PASS** | `1d9f36fa809f8c313520a819cc2102695770a3c572acd60d186b394b6d12ba72` | `exit_code=0`, `8,484.4 ms` e2e, `108 B` stdout |

## Genuine External Blockers (Tracked Explicitly)

1. **Durable On-Disk Projection File Replacement & Directory Discovery**: Actual filesystem reads/writes and atomic `rename(2)` replacement of `.mncs/project-view.json` and rendered docs remain gated on native durable file I/O, atomic replace, and directory enumeration capability bindings in `mncs-language` / `mncs-compiler` / `mncs-platform`.
2. **Transitional Standalone ELF Construction**: Standalone native ELF construction remains transitional via C11 emission + GCC/Clang pending direct native machine-code emission in `mncs-compiler`.
3. **Live Fabric Controller Transport**: Remote dispatch still transits the running Python Fabric controller daemon (`0.2.0a31`).

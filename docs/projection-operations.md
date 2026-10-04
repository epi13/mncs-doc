# Projection operations

Owners: producers declare; `mncs-environment` composes and verifies;
`mncs-doc` renders (`mncs-doc:documentation-projection`) and verifies;
`mncs-doctor` classifies health (`mncs-doctor:projection-health`).

## Pipeline

```text
provider declares projection
      |
environment discovers descriptor
      |
projection operation becomes callable
      |
source evidence is produced
      |
target identity derived
      |
automation/projection gate evaluates ownership
      |
safe convergence
      |
receipt / epoch
```

Failures are repaired by class (producer unavailable, descriptor drift,
schema mismatch, stale receipt, missing binding, ...), never by manually
editing generated documents until they look current.

## Health states are distinct

- **invalid**: the contract itself fails (e.g. structure profile missing
  or identity-moved). Fix the contract at its owner.
- **pending**: legitimately deferred (e.g. inputs unreadable while a
  binding is absent, or repair blocked by a foreign claim). Pending is
  healthy until its condition changes; never force it.
- **occupied**: the target holds active/user-owned content. Never
  overwrite; whole-file owned outputs converge only through safe
  convergence with exact declared preimages.

Doctor's `health`/`repair` law (`mncs-doctor/mncs/doctor/projection.mncs`)
is protocol: stale/missing/renderer-outdated with an owned, unblocked
claim approves repair; anything else fails closed.

## Composition matters

Structure verification and projection reconciliation consume the live
`mncs-doctor:projection-health` session binding. A binding the workspace
definition never composes is silently absent, and every projection
defers as inputs-unreadable. Capability IDs are single-sourced
(`mncs_env.capabilities.DOCTOR_PROJECTION_HEALTH`) so a rename cannot
desynchronize the two consumers.

## Epochs and quiet re-entry

Unchanged state reuses epochs: a quiet re-entry performs minimal work.
Authoritative input changes advance generations, affected projections
invalidate narrowly, the owner reconciles, and a new receipt is
produced. Failures that appear across many projections at once indicate
a shared contract/version/discovery cause until proven otherwise.

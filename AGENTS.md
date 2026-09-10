# AGENTS.md

## Purpose

This repository is a deliberately small DAP/DCVM integration fixture. Changes
must preserve its usefulness as a fast and unambiguous signal for template
generation, workspace boot, durable disk recovery, and memory-backed movement.

These instructions apply to the entire repository.

## Core invariants

1. Keep the fixture dependency-free. Do not introduce a package manager,
   application framework, Docker Compose stack, database, or network service
   dependency unless the task explicitly requires one.
2. Preserve the distinction between state classes:
   - `.dcvm-state/` is ignored, mutable filesystem state expected to survive
     disk checkpoints according to the configured RPO.
   - `processInstance` exists only in process memory and must change whenever
     the continuity server genuinely starts again.
3. Never persist, seed, restore, or make `processInstance` deterministic. Doing
   so would invalidate the memory-continuity test.
4. Do not make probes retry or silently recover from platform failures. A
   missing process, stale disk, failed hook, or unavailable endpoint is a test
   result and should remain visible.
5. Keep port `3000` as the DAP-declared service port unless the platform
   contract changes. The server may retain its `PORT` override for local use.
6. Keep the devcontainer base image pinned by OCI digest and every feature
   pinned to an exact version. Do not replace pins with floating tags.
7. Do not install Claude, credentials, or other DAP-managed runtime artifacts
   in this repository or image.
8. Never commit `.dcvm-state/`, credentials, tokens, generated archives, or
   machine-specific output.

## Change discipline

- Prefer standard-library Python and small Bash scripts.
- Keep output machine-readable or stable enough for automation. Existing
  `DCVM_SMOKE_*` readiness lines and the `dcvm-smoke-state/1` response format
  are contracts; version the format if making an incompatible change.
- Use atomic replacement when writing durable probe state so a checkpoint does
  not observe a partially written file.
- Resolve paths relative to the repository or script, not the caller's working
  directory.
- A source-only experiment should not modify the devcontainer definition.
- A devcontainer change should be isolated so its effect on template identity
  and build time can be measured independently.
- Avoid unrelated formatting, generated files, or broad dependency updates.

## Required validation

Run these checks for script or documentation changes:

```sh
bash -n scripts/*.sh
python3 -m py_compile scripts/continuity_server.py
git diff --check
```

For behavior changes, also exercise the probes from the repository root:

```sh
scripts/post-cache-build.sh
scripts/post-session-start.sh
python3 scripts/continuity_server.py
```

Then, from another terminal:

```sh
scripts/dcvm-probe.sh status
scripts/dcvm-probe.sh write validation-marker
scripts/dcvm-probe.sh read
curl --fail http://127.0.0.1:3000/health
```

Stop the server and remove the generated `.dcvm-state/` directory after local
validation. If the Dev Container CLI is available, validate definition changes
with:

```sh
devcontainer build --workspace-folder .
```

Do not claim that migration or recovery works based only on local execution.
Those claims require a real DAP/DCVM run with before-and-after state captures.

## Definition of done

A change is complete when:

- the relevant checks above pass;
- the repository contains no generated or secret material;
- the README still describes the observed behavior accurately;
- signal meanings remain compatible, or a format/version change is documented;
- devcontainer changes have an explicit reason and retain immutable pins.

Keep commits small and describe the behavior or invariant changed, not merely
the files edited.

# DCVM smoke workspace

`dcvm-smoke-workspace` is the smallest realistic repository we use to exercise
[DAP](https://dap.crunchloop.ai) workspaces running on DCVM. It gives us a fast,
stable target for template generation, workspace boot, durable disk recovery,
and memory-backed movement without the build time and unrelated behavior of the
main DAP repository.

This is a test fixture, not an application starter. Keep it intentionally
boring: one pinned devcontainer image, no Compose stack, no project dependency
installation, no database, and no external runtime dependency. DAP provides its
own runtime and agent binaries.

## What it measures

The fixture separates durable filesystem state from live process state:

| Signal | Stored in | What it proves |
| --- | --- | --- |
| `templateSeed` | `.dcvm-state/template-seed` | The template-build hook ran |
| `durableMarker` | `.dcvm-state/durable-marker` | User filesystem data survived |
| `sessionStartCount` | `.dcvm-state/session-start-count` | How often DAP ran its session-start hook |
| `processInstance` | Python process memory | The original process survived a memory restore |
| `kernelBootId` | Guest kernel | Whether the original guest kernel survived |
| `gitRevision` | Workspace checkout | Which source revision is being exercised |

`.dcvm-state/` is ignored by Git. It represents mutable workspace data that
should be captured by DCVM disk checkpoints. `processInstance` is generated
only when the continuity server starts; it is deliberately never persisted.

## Repository layout

```text
.devcontainer/devcontainer.json  Pinned image and DAP lifecycle declarations
.devcontainer/devcontainer.dap.json  Identical copy that DAP uses in place of devcontainer.json
scripts/continuity_server.py     HTTP process/filesystem continuity probe
scripts/dcvm-probe.sh            Operator-friendly probe commands
scripts/post-cache-build.sh      Creates the deterministic template marker
scripts/post-session-start.sh    Records DAP session starts durably
```

## Quick local check

The scripts require only Python 3, Git, Bash, and common Unix tools. From the
repository root:

```sh
scripts/post-cache-build.sh
scripts/post-session-start.sh
python3 scripts/continuity_server.py
```

In a second terminal:

```sh
scripts/dcvm-probe.sh status
scripts/dcvm-probe.sh write before-movement
scripts/dcvm-probe.sh read
curl --fail http://127.0.0.1:3000/health
```

The state endpoint is `http://127.0.0.1:3000/state`. Set `PORT` before starting
the server to use a different local port; DAP expects the declared default of
`3000`.

To validate the actual devcontainer definition when the Dev Container CLI is
available:

```sh
devcontainer build --workspace-folder .
```

## DAP experiment runbook

1. Generate or select a template for this repository and record its source
   commit and template identity.
2. Start a workspace and wait for the required `continuity-probe` service to be
   healthy.
3. Run `scripts/dcvm-probe.sh status` and save the complete response.
4. Run `scripts/dcvm-probe.sh write before-movement` and ensure a durable disk
   checkpoint has published that write.
5. Move or recover the workspace.
6. As soon as the destination responds, capture `status` again and record:
   freeze start, destination response time, and first successful user action.
7. Compare the results using the table below.

| Experiment | Durable marker | Process instance | Kernel boot ID | Session starts |
| --- | --- | --- | --- | --- |
| Fresh workspace from template | unset | new | new | `1` |
| Memory-backed move | preserved | unchanged | unchanged | platform-dependent; record it |
| Disk-only recovery | preserved to RPO | changed | changed | may increment |
| Crash before next checkpoint | may roll back within RPO | changed | changed | may increment |

Capture both the control-plane freeze-to-resume interval and the user's first
successful interaction. The former measures infrastructure downtime; the
latter measures the experience we are optimizing.

If the observed identities disagree with the expected row, treat the result as
a failed or different recovery tier rather than editing the probe to match it.

## Template changes

Use an ordinary source-only commit to measure checkout repair or repository
updates. Change `.devcontainer/devcontainer.json` only when deliberately testing
a new template identity. DAP builds from `.devcontainer/devcontainer.dap.json`
as a whole file, so keep it identical to `devcontainer.json`.

The base image is pinned by OCI digest and the Git feature is pinned to an exact
version. An unchanged commit therefore cannot silently acquire a different
base image or feature release. Dependency updates should be isolated in their
own commit and followed by an actual devcontainer build.

## Deliberate non-goals

- Representing the size or dependency graph of a production repository
- Benchmarking package installation or application startup
- Installing Claude or other DAP-managed binaries
- Providing a general-purpose devcontainer template
- Hiding platform failures with retries or fallback behavior in the fixture

See [AGENTS.md](AGENTS.md) before making changes.

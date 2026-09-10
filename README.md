# DCVM smoke workspace

This private repository is the small, stable fixture for exercising DAP on
DCVM. It intentionally avoids Docker Compose, project package installation,
builds, databases, and external runtime dependencies. The devcontainer uses a
44 MB compressed, pinned multi-architecture Python base plus the standard Git
feature, while DAP supplies its own runtime and Claude binary.

The fixture separates the signals we care about:

- `.dcvm-state/template-seed` is created during template generation and proves
  the cached template hook ran.
- `.dcvm-state/durable-marker` is user-written filesystem state. It should
  survive periodic disk checkpoints, node loss within the configured RPO, and
  disk-only recovery.
- `processInstance` is generated only when the continuity server starts. It
  stays identical across a successful memory-backed movement and changes after
  a fresh process start or disk-only recovery.
- `sessionStartCount` records how often DAP ran the session-start hook on this
  workspace filesystem.

## Use in a DAP session

Start the declared `continuity-probe` service with DAP's `start_system` tool, or
run it directly:

```sh
python scripts/continuity_server.py
```

In another terminal, inspect the process and durable state:

```sh
scripts/dcvm-probe.sh status
scripts/dcvm-probe.sh write before-movement
scripts/dcvm-probe.sh read
```

The status endpoint is also available at `http://127.0.0.1:3000/state`, with a
health endpoint at `/health`.

## Expected experiments

| Experiment | Durable marker | Process instance | Session start count |
| --- | --- | --- | --- |
| Fresh workspace from template | unset | new | 1 |
| Memory-backed move to another node | preserved | unchanged | platform-dependent; record it |
| Disk-only restart after a durable checkpoint | preserved | changed | increments if DAP reruns the hook |
| Crash before the next disk checkpoint | may roll back within RPO | changed | increments if DAP reruns the hook |

For a movement measurement, capture `/state` immediately before freeze and as
soon as the service responds on the destination. Record both the control-plane
freeze/resume interval and the user's first successful response. They answer
different questions and should not be conflated.

## Template-change experiments

Use a normal source-only commit to measure clone repair and source checkout.
Change `.devcontainer/devcontainer.json` only when deliberately testing a new
template identity. The image is pinned by OCI digest so an unchanged repository
cannot silently acquire a different base image.

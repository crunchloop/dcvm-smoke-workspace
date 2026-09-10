# Agent notes

This repository is an intentionally small DAP/DCVM system fixture. Keep it
dependency-free and preserve the meanings of these two state classes:

- `.dcvm-state/` is ignored, mutable, and expected to survive disk checkpoints.
- the continuity server's in-memory instance ID is expected to survive only a
  successful memory restore.

Do not add package installation or a Compose stack merely to implement a probe.
The pinned devcontainer image supplies Python; the standard Git feature adds
Git. DAP supplies its own runtime and agent binaries.

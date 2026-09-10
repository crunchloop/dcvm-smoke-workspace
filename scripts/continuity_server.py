#!/usr/bin/env python3
"""Dependency-free process and filesystem continuity probe."""

from __future__ import annotations

import json
import os
import socket
import subprocess
import time
import uuid
from datetime import UTC, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
STATE_ROOT = REPOSITORY_ROOT / ".dcvm-state"
PROCESS_INSTANCE = str(uuid.uuid4())
PROCESS_STARTED_AT = datetime.now(UTC).isoformat()
PROCESS_STARTED_MONOTONIC = time.monotonic()
PORT = int(os.environ.get("PORT", "3000"))


def read_optional(path: Path, fallback: str | None = None) -> str | None:
    try:
        return path.read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        return fallback


def git_revision() -> str | None:
    try:
        return subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=REPOSITORY_ROOT,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
    except (FileNotFoundError, subprocess.CalledProcessError):
        return None


def session_start_count() -> int | None:
    value = read_optional(STATE_ROOT / "session-start-count", "0")
    try:
        return int(value) if value is not None else None
    except ValueError:
        return None


def state() -> dict[str, object]:
    return {
        "format": "dcvm-smoke-state/1",
        "processInstance": PROCESS_INSTANCE,
        "processStartedAt": PROCESS_STARTED_AT,
        "processUptimeSeconds": round(time.monotonic() - PROCESS_STARTED_MONOTONIC, 3),
        "observedAt": datetime.now(UTC).isoformat(),
        "pid": os.getpid(),
        "hostname": socket.gethostname(),
        "kernelBootId": read_optional(Path("/proc/sys/kernel/random/boot_id")),
        "gitRevision": git_revision(),
        "templateSeed": read_optional(STATE_ROOT / "template-seed"),
        "sessionStartCount": session_start_count(),
        "lastSessionStart": read_optional(STATE_ROOT / "last-session-start"),
        "durableMarker": read_optional(STATE_ROOT / "durable-marker"),
    }


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API
        if self.path == "/health":
            self.send_response(200)
            self.send_header("content-type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"ok\n")
            return
        if self.path == "/state":
            body = (json.dumps(state(), indent=2) + "\n").encode()
            self.send_response(200)
            self.send_header("content-type", "application/json")
            self.send_header("content-length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_response(404)
        self.end_headers()

    def log_message(self, format: str, *args: object) -> None:
        print(f"DCVM_SMOKE_REQUEST {self.address_string()} {format % args}", flush=True)


server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
print(
    f"DCVM_SMOKE_SERVER_READY port={PORT} instance={PROCESS_INSTANCE}",
    flush=True,
)
try:
    server.serve_forever()
except KeyboardInterrupt:
    pass
finally:
    server.server_close()

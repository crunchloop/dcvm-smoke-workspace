#!/usr/bin/env bash
set -euo pipefail

repository_root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
state_dir="$repository_root/.dcvm-state"
mkdir -p "$state_dir"

count=0
if [[ -f "$state_dir/session-start-count" ]]; then
  IFS= read -r count <"$state_dir/session-start-count"
  if [[ ! "$count" =~ ^[0-9]+$ ]]; then
    printf 'invalid session start count: %s\n' "$count" >&2
    exit 1
  fi
fi

count=$((count + 1))
temporary="$state_dir/session-start-count.tmp.$$"
printf '%s\n' "$count" >"$temporary"
mv "$temporary" "$state_dir/session-start-count"
date -u +%Y-%m-%dT%H:%M:%SZ >"$state_dir/last-session-start"

printf 'DCVM_SMOKE_SESSION_READY count=%s\n' "$count"

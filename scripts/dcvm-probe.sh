#!/usr/bin/env bash
set -euo pipefail

repository_root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
state_dir="$repository_root/.dcvm-state"
marker="$state_dir/durable-marker"

usage() {
  printf 'usage: %s <status|read|write VALUE>\n' "$0" >&2
  exit 2
}

case "${1:-}" in
  status)
    python3 -c 'from urllib.request import urlopen; print(urlopen("http://127.0.0.1:3000/state", timeout=2).read().decode(), end="")'
    ;;
  read)
    if [[ -f "$marker" ]]; then
      cat "$marker"
    else
      printf '<unset>\n'
    fi
    ;;
  write)
    [[ $# -eq 2 ]] || usage
    [[ ${#2} -le 256 ]] || {
      printf 'marker must be at most 256 characters\n' >&2
      exit 2
    }
    mkdir -p "$state_dir"
    temporary="$marker.tmp.$$"
    printf '%s\n' "$2" >"$temporary"
    mv "$temporary" "$marker"
    printf 'wrote durable marker: %s\n' "$2"
    ;;
  *)
    usage
    ;;
esac

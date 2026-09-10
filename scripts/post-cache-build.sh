#!/usr/bin/env bash
set -euo pipefail

repository_root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
state_dir="$repository_root/.dcvm-state"
mkdir -p "$state_dir"

temporary="$state_dir/template-seed.tmp.$$"
{
  printf 'format=dcvm-smoke-template/1\n'
  printf 'python=%s\n' "$(python3 --version 2>&1)"
  printf 'git=%s\n' "$(git --version)"
} >"$temporary"
mv "$temporary" "$state_dir/template-seed"

printf 'DCVM_SMOKE_TEMPLATE_READY path=%s\n' "$state_dir/template-seed"

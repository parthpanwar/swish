#!/usr/bin/env bash
# Create the dev environment. On macOS with iCloud Desktop/Documents sync, iCloud sets the
# "hidden" flag on files inside .venv, and Python 3.13 skips hidden .pth files, which breaks the
# editable install. So on macOS the venv lives in ~/.venvs/swish and .venv is a symlink to it.
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ "$(uname)" == "Darwin" && ! -L .venv ]]; then
  rm -rf .venv
  mkdir -p "$HOME/.venvs"
  uv venv -q "$HOME/.venvs/swish"
  ln -s "$HOME/.venvs/swish" .venv
fi
uv sync
echo "ready: try 'uv run swish sources'"

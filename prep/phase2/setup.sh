#!/usr/bin/env bash
# Phase 2 environment setup for Aider #513 reproduction.
#
# Pins:
#   Aider pre-fix  : 7103029abb0b7bdeead7fd3092475c1f80cfd10c (parent of fix)
#   Aider post-fix : a39965a9ff3fe2fdb43dbceca1dfb69f0b805dc1
#   Python         : 3.9 (Aider 0.26.x supports >=3.9,<3.13)
#   Dependencies   : the pre-fix commit's requirements.txt (GitPython 3.1.40, etc.)
#
# Usage:
#   bash setup.sh
#   PYTHON_BIN=/usr/bin/python3.9 bash setup.sh
#
# The script is idempotent: existing clone, worktrees, and venv are reused.

set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
AIDER_REPO="$HERE/aider"
PREFIX="$HERE/aider-prefix"
POSTFIX="$HERE/aider-postfix"
VENV="$HERE/.venv"
PYTHON_BIN="${PYTHON_BIN:-python3.9}"

PREFIX_SHA="7103029abb0b7bdeead7fd3092475c1f80cfd10c"
POSTFIX_SHA="a39965a9ff3fe2fdb43dbceca1dfb69f0b805dc1"

echo "[1/4] Aider clone"
if [ ! -d "$AIDER_REPO/.git" ]; then
  git clone https://github.com/Aider-AI/aider.git "$AIDER_REPO"
fi

echo "[2/4] Worktrees at pinned commits"
if [ ! -d "$PREFIX/.git" ]; then
  git -C "$AIDER_REPO" worktree add "$PREFIX" "$PREFIX_SHA"
fi
if [ ! -d "$POSTFIX/.git" ]; then
  git -C "$AIDER_REPO" worktree add "$POSTFIX" "$POSTFIX_SHA"
fi

echo "[3/4] Python venv ($PYTHON_BIN)"
if [ ! -x "$VENV/bin/python" ]; then
  "$PYTHON_BIN" -m venv "$VENV"
fi
"$VENV/bin/python" -m pip install --upgrade pip
"$VENV/bin/python" -m pip install -r "$PREFIX/requirements.txt"
"$VENV/bin/python" -m pip install "pytest==7.4.4"

echo "[4/4] Verify pins"
git -C "$PREFIX" rev-parse HEAD
git -C "$POSTFIX" rev-parse HEAD
"$VENV/bin/python" - <<'PY'
import sys, git, pytest
print("python", sys.version.split()[0])
print("GitPython", git.__version__)
print("pytest", pytest.__version__)
PY

echo "Setup complete."
echo "Reproduce: $VENV/bin/python $HERE/repro_aider_513.py --aider-src $PREFIX"
echo "Verify:    $VENV/bin/python $HERE/repro_aider_513.py --aider-src $POSTFIX"

#!/bin/zsh
# Double-click launcher. Always runs against this project's own .venv,
# creating it and installing requirements.txt first if either is missing.
cd "$(dirname "$0")" || exit 1

PY=".venv/bin/python"

fail() {
  print -r -- "\n$1"
  read "?Press return to close this window. "
  exit 1
}

if [[ ! -x "$PY" ]]; then
  print -r -- "Creating the project environment (.venv)..."
  python3 -m venv .venv || fail "Could not create .venv — is python3 installed?"
fi

if ! "$PY" -c "import fpdf, fitz, yaml, requests" 2>/dev/null; then
  print -r -- "Installing dependencies into .venv..."
  "$PY" -m pip install --quiet --upgrade pip
  "$PY" -m pip install --quiet -r requirements.txt || fail "Dependency install failed."
fi

"$PY" add_reference.py

#!/bin/zsh
# Double-click launcher. Always runs against this project's own .venv,
# creating it and installing requirements.txt first if either is missing.
cd "$(dirname "$0")" || exit 1

# Ignore any environment inherited from a venv activated elsewhere. `uv` honors
# VIRTUAL_ENV over the project directory, so an inherited value is how another
# project's environment previously got installed on top of this one's .venv.
unset VIRTUAL_ENV VIRTUAL_ENV_PROMPT UV_PROJECT_ENVIRONMENT PYTHONHOME PYTHONPATH

PY=".venv/bin/python"
VENV_TAG="articles-refs"   # stamped into pyvenv.cfg so we can recognise our own

fail() {
  print -r -- "\n$1"
  read "?Press return to close this window. "
  exit 1
}

make_venv() {
  print -r -- "$1"
  rm -rf .venv
  python3 -m venv --prompt "$VENV_TAG" .venv \
    || fail "Could not create .venv — is python3 installed?"
}

# Ours only if it runs and carries our tag. A .venv built by uv, or copied in
# from another project, fails this and gets replaced rather than half-repaired.
venv_is_ours() {
  # stdlib venv quotes the prompt, uv writes it bare — accept either.
  [[ -x "$PY" ]] && grep -qE "^prompt = '?${VENV_TAG}'?\$" .venv/pyvenv.cfg 2>/dev/null
}

if ! venv_is_ours; then
  if [[ -e .venv ]]; then
    make_venv "The .venv here belongs to another project (or was built by uv). Rebuilding it..."
  else
    make_venv "Creating the project environment (.venv)..."
  fi
fi

if ! "$PY" -c "import fpdf, yaml, requests" 2>/dev/null; then
  # A venv made with --without-pip would dead-end at "No module named pip".
  "$PY" -m pip --version >/dev/null 2>&1 || "$PY" -m ensurepip --upgrade >/dev/null 2>&1
  "$PY" -m pip --version >/dev/null 2>&1 || make_venv "The .venv has no pip. Rebuilding it..."

  print -r -- "Installing dependencies into .venv..."
  "$PY" -m pip install --quiet --upgrade pip || fail "Could not upgrade pip."
  "$PY" -m pip install --quiet -r requirements.txt || fail "Dependency install failed."
fi

"$PY" add_reference.py

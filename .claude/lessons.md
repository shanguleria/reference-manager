# Lessons

## When a failure "happened last time too," find the mechanism, not the repair

**2026-08-07 — `Add Reference.command` failing with `No module named pip`.**

I diagnosed the broken `.venv` (a pip-less uv environment belonging to `clif-crrt`),
rebuilt it, hardened the launcher, and called it done. The user then said this had
happened before — which meant the repair was never the fix, because something was
actively recreating the bad state.

The actual mechanism: `uv` resolves `$VIRTUAL_ENV` ahead of the project directory.
Activating the stray env here exported `VIRTUAL_ENV=.../articles_claude/.venv`, so a
later `uv pip install` / `uv sync --active` in the CRRT project installed *that*
project into *this* folder. Activating the result re-exported the bad variable — a
self-perpetuating loop, which is why it recurred.

**How to apply:** when a bug is reported as recurring, treat "I already fixed this
state" as insufficient. Ask what writes this state, and check the environment the
tooling actually reads (`env | grep`, config files, shell profiles) before repairing.
A fix that restores good state without breaking the write path will regress.

Corollary: reproduce the mechanism rather than reasoning about it. `uv sync` *warns
and ignores* a mismatched `VIRTUAL_ENV`, but `uv pip install` honors it silently and
`uv sync --active` honors it deliberately — a distinction I would have gotten wrong
from memory. A two-minute scratchpad test pinned the exact command signature
(`uv = 0.11.2`, `prompt = clif-crrt`, no pip).

## Guard state, don't just restore it

The durable fix was making the launcher *unable* to be poisoned: `unset VIRTUAL_ENV`
before doing anything, plus stamping our venv (`--prompt articles-refs`) so a foreign
one is detected and rebuilt instead of half-repaired. Prefer a guard that makes the
bad state self-correcting over a one-time cleanup.

**Also:** changing the venv-creation flags made the README's documented manual setup
stale — it would have produced an untagged venv the launcher then rebuilt. Per the
global README-sync rule, check whether a fix invalidates the documented path, and
verify the documented commands still land in the state the code expects.

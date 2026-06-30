## Session: 2026-03-27

### Summary
- Redesigned the PCCM reference manager workflow for novice users: new interactive wizard, cleaner script names, double-click launcher, and published to GitHub as a public template repo.

### Work Completed
- Created `add_reference.py` — interactive menu (DOI / PMID / Link / Batch) replacing the old `pccm.py`
- Created `Add Reference.command` — double-clickable macOS launcher (activates venv, runs wizard)
- Renamed `search_papers.py` → `search_references.py`
- Renamed `add_paper.py` → `reference_engine.py`
- Deleted `pccm.py` and `search_papers.py`
- Updated all imports across scripts to reflect renames
- Fixed `export_pdf.py` font handling to be cross-platform (macOS / Windows / Linux)
- Created `requirements.txt`
- Created `references.example.yaml` — clean starter file for new users
- Created `README.md` — GitHub landing page with setup instructions
- Updated `.gitignore` — added `*.pdf`, `references.yaml`, `.DS_Store`
- Updated `INSTRUCTIONS.md` throughout to reflect new script names and double-click launcher
- Added `PermissionRequest` hook to `~/.claude/settings.json` to play chime on permission prompts
- Published repo to GitHub: https://github.com/shanguleria/reference-manager

### CLIF Tables & Data
- N/A (not a CLIF session)

### Decisions Made
- `references.yaml` added to `.gitignore` — personal library stays private, not pushed to GitHub
- Repo made public to enable GitHub template functionality (free tier limitation)
- `reference_engine.py` kept as a dependency (not renamed to something user-facing) since it's not meant to be run directly
- PDF regeneration happens at end of session (when user quits), not after each paper

### Open Items / Next Steps
- Mark repo as a Template repository on GitHub (Settings → General → Template repository)
- Consider adding a summary auto-fill feature (LLM-generated one-liners for the `summary` field)
- Consider adding a tag suggestion feature

### Notes
- `!` prefix for shell commands only works in the Claude Code prompt box, not in a regular terminal — this caused confusion when the user tried to run git commands directly
- `PermissionRequest` hook is a separate event from `AskUserQuestion` — both now trigger the Glass.aiff chime
- `export_pdf.py` previously hardcoded macOS font paths; now auto-detects platform with Helvetica fallback

# Personal Reference Manager

A lightweight, local reference manager for building and exporting a searchable library of medical literature. Papers are stored as plain text (YAML), and the library exports to a clean, categorized PDF with clickable links.

Built for pulmonary and critical care, but easily adapted to any specialty by editing the categories in `reference_engine.py`.

---

## What it does

- **Add papers** by DOI, PMID, or URL — metadata fetched automatically from CrossRef and PubMed
- **Confirm the category** before each paper is saved — the keyword classifier shows its guess and you accept it, pick another from a list, or type a new one
- **Tag papers** at add time or afterwards — so a trial is findable by the name it's known by (ROSE, PROSEVA) even when that name isn't in the title
- **Batch import** from a text file of DOIs/PMIDs
- **Search and filter** by keyword, category, tag, or year
- **Export to PDF** — title page, clickable table of contents, papers grouped by category; rebuild on demand after hand-editing the YAML

---

## Getting started

### 1. Use this template

Click **"Use this template"** at the top of this page to create your own copy of this repository.

### 2. Clone your repo

```bash
git clone https://github.com/YOUR-USERNAME/YOUR-REPO-NAME.git
cd YOUR-REPO-NAME
```

### 3. Create the Python environment

Each copy of this project gets its own `.venv`, and every script runs through it.

```bash
python3 -m venv --prompt articles-refs .venv
.venv/bin/python -m pip install -r requirements.txt          # macOS / Linux
# .venv\Scripts\python -m pip install -r requirements.txt    # Windows
```

On macOS you can skip this step entirely — `Add Reference.command` creates `.venv` and installs the requirements on first run.

The `--prompt articles-refs` stamp is how the launcher tells this project's environment from one another project has written over it; keep it if you create `.venv` by hand. Don't use `uv` here — it builds environments without pip, which the setup above relies on.

### 4. Set up your library

```bash
cp references.example.yaml references.yaml
```

### 5. Add your first paper

**macOS:** Double-click `Add Reference.command` in Finder.

**Or from Terminal:**
```bash
.venv/bin/python add_reference.py
```

Prefixing with `.venv/bin/python` (rather than activating first) is the convention throughout the docs — it means a script can never accidentally run against the wrong Python.

---

## Daily use

See **[INSTRUCTIONS.md](INSTRUCTIONS.md)** for the full guide, including how to search, filter, and export to PDF.

---

## File overview

| File | Purpose |
|---|---|
| `Add Reference.command` | Double-click launcher (macOS) — bootstraps `.venv` if needed |
| `add_reference.py` | Interactive wizard — add papers and update PDF |
| `reference_engine.py` | Underlying fetch/save engine (DOI, PMID, deduplication) |
| `search_references.py` | Search and filter your library from the terminal |
| `export_pdf.py` | Generate the PDF |
| `references.example.yaml` | Starter template — copy to `references.yaml` |
| `requirements.txt` | Dependency list installed into `.venv` |
| `INSTRUCTIONS.md` | Full day-to-day usage guide |

---

## Platform notes

- **macOS** — fully supported, including the double-click launcher
- **Windows** — supported; the `.command` file won't work, use Terminal instead
- **Linux** — supported; install `msttcorefonts` or `fonts-liberation` for best PDF output

---

## Adapting to your specialty

The category keywords that drive auto-categorization live in `reference_engine.py` under `CATEGORY_KEYWORDS`. The PDF groupings are defined in `export_pdf.py` under `SUPERCATEGORIES`. Edit both to match your field.

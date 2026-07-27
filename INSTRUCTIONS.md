# PCCM Reference Library

A YAML-based system for organizing and searching your pulmonary and critical care literature. Papers are stored in `references.yaml` and managed through simple Python scripts.

## Quick Start: Adding a Paper

**The easiest way:** double-click **`Add Reference.command`** in the folder. Terminal will open and drop you straight into the menu — no other steps needed. The launcher always uses this project's own `.venv`, and creates it (and installs the requirements) automatically if it's missing.

> **First time only:** macOS may show a security warning. Right-click → Open → Open to grant permission once. Double-clicking works normally after that.

**Or manually from Terminal:**

1. **Open Terminal** — search "Terminal" in Spotlight (Cmd + Space), or use the terminal built into VS Code / your IDE.

2. **Navigate to the folder:**
   ```bash
   cd ~/Desktop/Articles/articles_claude
   ```

3. **Run the interactive adder:**
   ```bash
   .venv/bin/python add_reference.py
   ```
   Using `.venv/bin/python` runs the project's own environment directly — no activation step, and nothing to forget. (If you prefer, `source .venv/bin/activate` first and then plain `python` works the same way.)

4. **Choose how to add your paper** — you'll see a menu:
   ```
     Add a paper by:
       1  DOI
       2  PMID
       3  Link  (PubMed or journal URL)
       4  Batch import from file
       q  Quit
   ```
   Press `1`, `2`, or `3`, then paste the identifier when prompted. Use `4` to import many papers at once from a text file. You can add as many papers as you want before quitting.

5. **Press `q` to finish** — the PDF is regenerated automatically.

6. **Edit your summary** (optional) — open `references.yaml` in any text editor, find the new paper(s) at the bottom, and fill in the `summary:` and `tags:` fields.

That's it — steps 3–6 are the only ones you repeat each time. Step 2 is once per terminal session.

> **Tip:** For option 3 (Link), you can paste a full PubMed URL (`https://pubmed.ncbi.nlm.nih.gov/31577153/`) or a journal page URL and the script will extract the PMID or DOI automatically. If it can't, it will tell you to use option 1 or 2 instead.

---

## Setup (one-time, already done)

This project has its own virtual environment (`.venv`) in this folder, and every script should be run through it. `Add Reference.command` builds it for you on first run, so normally there's nothing to do.

To recreate it by hand (e.g., on a new machine, or if it gets into a bad state):

```bash
cd ~/Desktop/Articles/articles_claude
rm -rf .venv
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

`requirements.txt` is the single source of truth for dependencies (`pyyaml`, `requests`, `fpdf2`, `pymupdf`) — install from it rather than naming packages by hand, so nothing drifts.

> **Symptom to watch for:** a `ModuleNotFoundError` (e.g. `No module named 'fpdf'`) means a script ran against some *other* Python instead of `.venv`. Re-run it with the `.venv/bin/python` prefix.

---

## Batch Import

To add many papers at once, create a text file with one DOI or PMID per line (lines starting with `#` are ignored):

```
# ARDS papers
10.1056/NEJMoa1800385
31577153
10.1056/NEJMoa1005372
```

Then either:
- Run `.venv/bin/python add_reference.py` and choose option `4`, then provide the file path
- Or run directly from the command line: `.venv/bin/python reference_engine.py --batch my_papers.txt && .venv/bin/python export_pdf.py`

---

## Searching Your Library

```bash
.venv/bin/python search_references.py ARDS
.venv/bin/python search_references.py proning
.venv/bin/python search_references.py "fluid responsiveness"
```

### Filter by category, tag, or year

```bash
.venv/bin/python search_references.py --category Sepsis
.venv/bin/python search_references.py --tag landmark
.venv/bin/python search_references.py --year 2020-2024
```

### Combine filters

```bash
.venv/bin/python search_references.py ARDS --tag landmark
.venv/bin/python search_references.py --category "Critical Care" --year 2020-2024
```

### View library stats

```bash
.venv/bin/python search_references.py --stats        # total papers, category counts, completeness
.venv/bin/python search_references.py --categories   # list all categories with counts
.venv/bin/python search_references.py --tags         # list all tags with counts
```

---

## Exporting to PDF

The PDF is regenerated automatically when you quit `add_reference.py`. To regenerate it manually, or to export a filtered subset:

```bash
.venv/bin/python export_pdf.py                              # full library
.venv/bin/python export_pdf.py --category ARDS             # one category
.venv/bin/python export_pdf.py --tag landmark              # papers with a specific tag
.venv/bin/python export_pdf.py -o ~/Desktop/ards_refs.pdf  # custom output path
```

---

## Editing Papers Manually

Open `references.yaml` in any text editor. Each paper looks like this:

```yaml
- title: PROSEVA - Prone Positioning in Severe ARDS
  authors: Guérin et al.
  journal: NEJM
  year: 2013
  doi: 10.1056/NEJMoa1214103
  pmid: null
  category: ARDS
  summary: Multicenter RCT showing mortality benefit of prone positioning in severe ARDS.
  tags: [landmark, proning]
```

Common edits:
- **summary**: Add or update your one-liner notes
- **tags**: Add tags like `landmark`, `review`, `guidelines`, `board-review`
- **category**: Change the auto-assigned category if it's wrong

### Current categories

| Category | Description |
|---|---|
| ARDS | Acute respiratory distress syndrome |
| Mechanical Ventilation | Vent mechanics, O2 delivery, weaning |
| Sepsis | Sepsis, septic shock, resuscitation |
| Pulmonary Hypertension | PAH, CTEPH |
| ILD / Pulmonary Fibrosis | ILD, IPF, sarcoidosis, CTD-ILD |
| Lung Cancer / Nodules | Nodules, cavities, screening |
| VTE / PE | Pulmonary embolism, DVT |
| Airway Disease / COPD / Asthma | COPD, asthma, bronchiectasis, CF |
| Critical Care General | Fluids, transfusion, neuro, cardiac, GI, renal |
| Procedures | Intubation, pleural procedures, bronchoscopy |
| AI / Informatics | AI governance, models, LLMs |
| Statistics | Causal inference, outcomes methodology |
| Other | Transplant, sleep, neuromuscular, misc |

You can create new categories by simply typing a new name in the `category` field.

---

## File Overview

| File | Purpose |
|---|---|
| `references.yaml` | Your paper library (the data) |
| `Add Reference.command` | **Double-click to launch** — opens Terminal and runs the adder |
| `add_reference.py` | Interactive menu to add papers and update PDF |
| `reference_engine.py` | Underlying fetch/save engine; also supports `--batch` import directly |
| `search_references.py` | Search and filter your reference library |
| `export_pdf.py` | Export library to a formatted PDF (called automatically by `add_reference.py`) |
| `requirements.txt` | Pinned dependency list installed into `.venv` |
| `INSTRUCTIONS.md` | This file |
| `PCCM_References.pdf` | Generated PDF (updated each time you quit `add_reference.py`) |

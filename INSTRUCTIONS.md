# PCCM Reference Library

A YAML-based system for organizing and searching your pulmonary and critical care literature. Papers are stored in `references.yaml` and managed through simple Python scripts.

## Quick Start: Adding a Paper

**The easiest way:** double-click **`Add Reference.command`** in the folder. Terminal will open and drop you straight into the menu — no other steps needed.

> **First time only:** macOS may show a security warning. Right-click → Open → Open to grant permission once. Double-clicking works normally after that.

**Or manually from Terminal:**

1. **Open Terminal** — search "Terminal" in Spotlight (Cmd + Space), or use the terminal built into VS Code / your IDE.

2. **Navigate to the folder:**
   ```bash
   cd ~/Desktop/Articles/articles_claude
   ```

3. **Activate the Python environment:**
   ```bash
   source .venv/bin/activate
   ```

4. **Run the interactive adder:**
   ```bash
   python add_reference.py
   ```

5. **Choose how to add your paper** — you'll see a menu:
   ```
     Add a paper by:
       1  DOI
       2  PMID
       3  Link  (PubMed or journal URL)
       4  Batch import from file
       q  Quit
   ```
   Press `1`, `2`, or `3`, then paste the identifier when prompted. Use `4` to import many papers at once from a text file. You can add as many papers as you want before quitting.

6. **Press `q` to finish** — the PDF is regenerated automatically.

7. **Edit your summary** (optional) — open `references.yaml` in any text editor, find the new paper(s) at the bottom, and fill in the `summary:` and `tags:` fields.

That's it — steps 4–7 are the only ones you repeat each time. Steps 2–3 are once per terminal session.

> **Tip:** For option 3 (Link), you can paste a full PubMed URL (`https://pubmed.ncbi.nlm.nih.gov/31577153/`) or a journal page URL and the script will extract the PMID or DOI automatically. If it can't, it will tell you to use option 1 or 2 instead.

> **Tip:** If you get `command not found: python`, try `python3` instead of `python` in all commands.

---

## Setup (one-time, already done)

The Python virtual environment (`.venv`) already exists in this folder. If you ever need to recreate it (e.g., on a new machine):

```bash
cd ~/Desktop/Articles/articles_claude
python3 -m venv .venv
source .venv/bin/activate
pip install pyyaml requests fpdf2 pymupdf
```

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
- Run `python add_reference.py` and choose option `4`, then provide the file path
- Or run directly from the command line: `python reference_engine.py --batch my_papers.txt && python export_pdf.py`

---

## Searching Your Library

```bash
python search_references.py ARDS
python search_references.py proning
python search_references.py "fluid responsiveness"
```

### Filter by category, tag, or year

```bash
python search_references.py --category Sepsis
python search_references.py --tag landmark
python search_references.py --year 2020-2024
```

### Combine filters

```bash
python search_references.py ARDS --tag landmark
python search_references.py --category "Critical Care" --year 2020-2024
```

### View library stats

```bash
python search_references.py --stats        # total papers, category counts, completeness
python search_references.py --categories   # list all categories with counts
python search_references.py --tags         # list all tags with counts
```

---

## Exporting to PDF

The PDF is regenerated automatically when you quit `pccm.py`. To regenerate it manually, or to export a filtered subset:

```bash
python export_pdf.py                              # full library
python export_pdf.py --category ARDS             # one category
python export_pdf.py --tag landmark              # papers with a specific tag
python export_pdf.py -o ~/Desktop/ards_refs.pdf  # custom output path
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
| `export_pdf.py` | Export library to a formatted PDF (called automatically by `pccm.py`) |
| `import_from_pdf.py` | One-time script used to import from the original Google Doc — no longer needed |
| `INSTRUCTIONS.md` | This file |
| `PCCM_References.pdf` | Generated PDF (updated each time you quit `pccm.py`) |

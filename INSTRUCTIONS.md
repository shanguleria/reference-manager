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

       5  Regenerate PDF only  (after editing references.yaml by hand)
       6  Add tags to a paper already in the library
       q  Quit
   ```
   Press `1`, `2`, or `3`, then paste the identifier when prompted. Use `4` to import many papers at once from a text file. You can add as many papers as you want before quitting.

5. **Confirm the category** — after the metadata is fetched, you'll see the paper and where the classifier wants to file it:
   ```
     Fluid Management in Acute Kidney Injury
     NEJM 2021

     Category (auto): Critical Care General
     Enter to accept, or 'c' to change:
   ```
   Press Enter to accept. Press `c` to get a numbered list of every category, grouped the way the PDF is grouped — type a number to pick one, or type a name that isn't on the list to create a new category. See [Choosing the category](#choosing-the-category) below.

6. **Add tags** — then you're asked for tags:
   ```
     Tags catch what the title doesn't say — trial acronyms (ROSE), topics, 'landmark'.
     Existing tags include: guidelines, landmark, review, ILD, AI, ...   ('?' lists all 105)
     Tags (comma-separated, Enter to skip):
   ```
   Type `ROSE, landmark` and press Enter, or just press Enter to skip. See [Tags](#tags) below.

7. **Press `q` to finish** — the PDF is regenerated automatically.

8. **Edit your summary** (optional) — open `references.yaml` in any text editor, find the new paper(s) at the bottom, and fill in the `summary:` field.

That's it — steps 3–8 are the only ones you repeat each time. Step 2 is once per terminal session.

### Choosing the category

The classifier is keyword-based (it matches the title and abstract against `CATEGORY_KEYWORDS` in `reference_engine.py`), so it gets things wrong — it stops at the first rule that matches, and a paper that mentions "critically ill" in the abstract can land in Critical Care General when it really belongs somewhere specific. That's why it shows you its guess before saving rather than after.

At the `Enter to accept, or 'c' to change:` prompt:

| Input | Result |
|---|---|
| Enter | Accept the suggested category |
| `c` | Show the full numbered list, then pick |
| a number | File it under that category |
| a name not on the list | Create a new category with that name |
| Enter (at the list) | Back out and keep the suggestion |

The list is built from the PDF's own groupings (`SUPERCATEGORIES` in `export_pdf.py`) plus any category already used in `references.yaml`, so anything you've created before is always one number away.

---

## Tags

A trial is often known by a name that appears nowhere in its title — searching a PDF for "ROSE" will never find *Early Neuromuscular Blockade in the Acute Respiratory Distress Syndrome*. Tags fix that: they're printed under each paper in the PDF as `Tags: …`, so Cmd+F finds them, and `search_references.py --tag` filters on them.

**When adding a paper**, you're prompted for tags right after the category. Comma-separated, Enter to skip.

**For a paper already in the library**, use menu option `6`:

```
  Search by title, author, journal, tag, or DOI: neuromuscular blockade

    1  ACURASYS - Neuromuscular Blockade in Early ARDS  (2010)
       tags: landmark, paralytics
    2  Early Neuromuscular Blockade in the Acute Respiratory Distress Syn  (2019)
       tags: ARDS

  Which paper? (number, Enter to cancel): 2
  Current tags: ARDS
  Tags to add (-tag removes one, Enter to cancel): ROSE, landmark
  ✓  Tags now: ARDS, ROSE, landmark
```

At either tag prompt:

| Input | Result |
|---|---|
| `ROSE, landmark` | Add these tags |
| `-landmark` | Remove that tag |
| `-old, new` | Remove and add in one go |
| `?` | List every tag already in the library |
| Enter | Leave tags as they are |

Two conveniences worth knowing:

- **Casing is reused.** Type `ecmo` when `ECMO` is already in the library and you get `ECMO` — you won't end up with two versions of the same tag.
- **Duplicates are ignored**, case-insensitively, so re-adding a tag a paper already has is a no-op.

Tag edits change `references.yaml` immediately; the PDF is rebuilt when you quit with `q`.

**Note:** batch import (option `4`) prompts for neither category nor tags — it would stop on every paper. Batch-imported papers get the auto category and no tags, with the category printed as each one is added. Fix them afterwards with option `6` (tags) or by editing `references.yaml` (either), then rebuild with option `5`.

> **Tip:** For option 3 (Link), you can paste a full PubMed URL (`https://pubmed.ncbi.nlm.nih.gov/31577153/`) or a journal page URL and the script will extract the PMID or DOI automatically. If it can't, it will tell you to use option 1 or 2 instead.

---

## Setup (one-time, already done)

This project has its own virtual environment (`.venv`) in this folder, and every script should be run through it. `Add Reference.command` builds it for you on first run, so normally there's nothing to do.

To recreate it by hand (e.g., on a new machine, or if it gets into a bad state):

```bash
cd ~/Desktop/Articles/articles_claude
rm -rf .venv
python3 -m venv --prompt articles-refs .venv
.venv/bin/python -m pip install -r requirements.txt
```

Keep the `--prompt articles-refs` stamp — the launcher uses it to tell this project's environment apart from another one written over it (see the note below).

`requirements.txt` is the single source of truth for dependencies (`pyyaml`, `requests`, `fpdf2`, `pymupdf`) — install from it rather than naming packages by hand, so nothing drifts.

> **Symptom to watch for:** a `ModuleNotFoundError` (e.g. `No module named 'fpdf'`) means a script ran against some *other* Python instead of `.venv`. Re-run it with the `.venv/bin/python` prefix.

> **`No module named pip`:** another project's environment has been written on top of this one's `.venv`. `uv` builds environments without pip, so the launcher's `pip install` step has nothing to run.
>
> `Add Reference.command` now detects and rebuilds a foreign `.venv` automatically, so double-clicking it is the fix. To confirm the diagnosis, check `.venv/pyvenv.cfg`: this project's environment is stamped `prompt = 'articles-refs'`, and a `uv = ...` line or a `prompt` naming another project means it isn't ours.
>
> **How it happens.** `uv` targets `$VIRTUAL_ENV` ahead of the project directory. If you `source .venv/bin/activate` in this folder and later run `uv pip install` (or `uv sync --active`) in a *different* project, uv installs that project into **this** `.venv`. Activating the result re-exports the bad `VIRTUAL_ENV`, so it recurs until the variable is cleared.
>
> **Avoiding it.** This project needs no activation and no uv — run scripts with the `.venv/bin/python` prefix, as everything above does.
>
> Double-clicking `Add Reference.command` is always safe: it clears `VIRTUAL_ENV` in its own process first, and a Finder launch doesn't inherit a terminal's environment anyway. There's no need to close Terminal beforehand, and a script can't clear the shell that started it — `deactivate` only works when sourced into your own session. The one case still worth care is running `uv` in *another* project from a terminal where you activated a venv by hand; `deactivate` (or a new window) first.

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

The PDF is regenerated automatically when you quit `add_reference.py`.

**If you edited `references.yaml` by hand** (fixed a category, wrote a summary, added tags), run the wizard and press **`5`** — it rebuilds the PDF from the current file without adding anything. If your edit broke the YAML, it tells you which line is wrong instead of failing with a traceback, and leaves the existing PDF alone.

To regenerate from the terminal instead, or to export a filtered subset:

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
- **tags**: Add tags like `landmark`, `review`, `guidelines`, `board-review` — or use menu option `6`, which handles casing and duplicates for you
- **category**: Change the auto-assigned category if it's wrong

After hand-editing, run the wizard and press **`5`** to rebuild the PDF — otherwise the PDF keeps showing the old text until the next time you add a paper.

### Current categories

These are the categories the PDF groups by, defined in `SUPERCATEGORIES` in `export_pdf.py`. The category picker (option `c` when adding a paper) shows this same list, in this same order.

| Section | Categories |
|---|---|
| **Critical Care** | ARDS · Mechanical Ventilation · Sepsis · Critical Care General · Cardiovascular · Neuro · Renal/Electrolytes · GI/Liver · Infectious Disease – Critical Care · Procedures |
| **Pulmonary** | Pulmonary Hypertension · ILD / Pulmonary Fibrosis · Airway Disease / COPD / Asthma · Lung Cancer / Nodules · Non-ILD Parenchymal Lung Disease · VTE / PE · Infectious Disease – Pulmonary · PFTs and CPET · Sleep and Neuromuscular · Transplant |
| **Stats & AI** | AI / Informatics · Statistics |
| **Other** | Other |

You can create new categories at any time — type the name at the picker instead of a number, or type it into the `category` field in `references.yaml`. A category that isn't listed in `SUPERCATEGORIES` still works; it just appears under "Other" in the PDF until you add it there.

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

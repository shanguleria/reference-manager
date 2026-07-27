#!/usr/bin/env python3
"""
Interactive wizard for adding papers to the PCCM reference library.
Fetches metadata automatically, confirms the category and tags with you before
saving, then regenerates the PDF when done. Option 5 rebuilds the PDF on its
own (for when you've edited references.yaml by hand) and option 6 edits the
tags on a paper that's already in the library.

Usage (run from the project root, through the project's own .venv):
    .venv/bin/python add_reference.py

Or just double-click "Add Reference.command" in Finder, which does the same thing.
"""

import re
import sys
from collections import Counter
from pathlib import Path

import yaml

# Pull logic from reference_engine.py (the underlying fetch/save engine)
sys.path.insert(0, str(Path(__file__).parent))
from reference_engine import add_paper, load_references, save_references
from export_pdf import load_papers, export_pdf, DEFAULT_OUTPUT, SUPERCATEGORIES
from search_references import matches_keyword


def parse_url(url: str) -> tuple[str, str]:
    """
    Try to extract a DOI or PMID from a URL.
    Returns ('doi', value), ('pmid', value), or ('unknown', url).
    """
    # PubMed URL  e.g. https://pubmed.ncbi.nlm.nih.gov/31577153/
    m = re.search(r"pubmed\.ncbi\.nlm\.nih\.gov/(\d+)", url)
    if m:
        return "pmid", m.group(1)

    # doi.org URL  e.g. https://doi.org/10.1056/NEJMoa1903297
    m = re.search(r"doi\.org/(.+)", url)
    if m:
        return "doi", m.group(1).rstrip("/")

    # DOI embedded anywhere in URL  e.g. journal sites
    m = re.search(r"(10\.\d{4,}/\S+)", url)
    if m:
        return "doi", m.group(1).rstrip("/.,)")

    return "unknown", url


def clean_doi(raw: str) -> str:
    """Strip leading https://doi.org/ if the user pasted a full DOI URL."""
    raw = raw.strip()
    m = re.match(r"https?://doi\.org/(.+)", raw)
    return m.group(1) if m else raw


def clean_pmid(raw: str) -> str:
    """Strip everything except digits in case the user pasted a PubMed URL."""
    raw = raw.strip()
    if raw.startswith("http"):
        _, value = parse_url(raw)
        return value if value.isdigit() else raw
    return raw


def category_groups() -> list[tuple[str, list[str]]]:
    """
    Categories to offer in the picker: the curated PDF groupings, plus any
    category already used in references.yaml that isn't in them.
    """
    groups = [(name, list(cats)) for name, cats in SUPERCATEGORIES]
    known = {cat for _, cats in groups for cat in cats}

    try:
        extra = sorted({
            (p.get("category") or "").strip()
            for p in load_papers()
            if (p.get("category") or "").strip() not in known
        } - {""})
    except (OSError, yaml.YAMLError):
        extra = []  # a broken YAML file is reported elsewhere; don't block the picker

    if extra:
        groups.append(("Already in your library", extra))
    return groups


def print_category_menu(groups: list[tuple[str, list[str]]]) -> list[str]:
    """Print the numbered category picker in two columns. Returns the flat list."""
    flat = [cat for _, cats in groups for cat in cats]
    width = max(len(c) for c in flat) + 6
    n = 0

    for name, cats in groups:
        print(f"\n    {name}")
        for i in range(0, len(cats), 2):
            row = ""
            for cat in cats[i:i + 2]:
                n += 1
                row += f"{n:>4}  {cat}".ljust(width)
            print(f"   {row.rstrip()}")

    return flat


def choose_category(meta: dict, suggested: str) -> str:
    """
    Show what the classifier picked and let the user override it.
    Returns the category to use.
    """
    title = (meta.get("title") or "").strip()
    print(f"\n  {title[:90]}")
    if meta.get("journal") or meta.get("year"):
        print(f"  {meta.get('journal', '')} {meta.get('year') or ''}".rstrip())

    print(f"\n  Category (auto): {suggested}")
    answer = input("  Enter to accept, or 'c' to change: ").strip().lower()
    if answer not in ("c", "change"):
        return suggested

    groups = category_groups()
    flat = print_category_menu(groups)

    raw = input(f"\n  Number, or type a new category name (Enter keeps {suggested}): ").strip()
    if not raw:
        return suggested

    if raw.isdigit():
        index = int(raw)
        if 1 <= index <= len(flat):
            return flat[index - 1]
        print(f"  ✗  {index} isn't on the list — keeping {suggested}.")
        return suggested

    return raw  # a new category name, typed free-hand


# ── Tags ─────────────────────────────────────────────────────────────────────

def existing_tags() -> list[str]:
    """Every tag already used in the library, most-used first."""
    counts = Counter()
    try:
        for paper in load_papers():
            for tag in paper.get("tags") or []:
                tag = str(tag).strip()
                if tag:
                    counts[tag] += 1
    except (OSError, yaml.YAMLError):
        return []
    return [tag for tag, _ in counts.most_common()]


def print_tag_list(tags: list[str]) -> None:
    """Print all known tags alphabetically, in columns."""
    if not tags:
        print("  (no tags in the library yet)")
        return
    ordered = sorted(tags, key=str.lower)
    width = max(len(t) for t in ordered) + 3
    per_row = max(1, 76 // width)
    print()
    for i in range(0, len(ordered), per_row):
        print("    " + "".join(t.ljust(width) for t in ordered[i:i + per_row]).rstrip())
    print()


def apply_tag_edits(current: list[str], raw: str, known: list[str]) -> list[str]:
    """
    Apply a comma-separated tag string to the current tags.
    A leading '-' removes a tag; anything else adds one, reusing the casing of a
    tag already in the library so "ecmo" doesn't become a second version of "ECMO".
    """
    lookup = {t.lower(): t for t in known}
    tags = list(current)

    for item in (piece.strip() for piece in raw.split(",")):
        if not item:
            continue
        if item.startswith("-"):
            drop = item[1:].strip().lower()
            tags = [t for t in tags if t.lower() != drop]
        else:
            item = lookup.get(item.lower(), item)
            if item.lower() not in [t.lower() for t in tags]:
                tags.append(item)

    return tags


def prompt_tags(current: list[str] | None = None, prompt: str = "  Tags: ") -> list[str]:
    """Prompt for tags and return the resulting list. Enter leaves them unchanged."""
    current = list(current or [])
    known = existing_tags()

    if known:
        print(f"  Existing tags include: {', '.join(known[:8])}"
              f"   ('?' lists all {len(known)})")

    while True:
        raw = input(prompt).strip()
        if raw == "?":
            print_tag_list(known)
            continue
        break

    if not raw:
        return current
    return apply_tag_edits(current, raw, known)


def choose_tags(meta: dict) -> list[str]:
    """Add-time tag prompt, used as add_paper()'s tag_chooser hook."""
    print("\n  Tags catch what the title doesn't say — trial acronyms (ROSE), topics, 'landmark'.")
    return prompt_tags([], prompt="  Tags (comma-separated, Enter to skip): ")


def edit_tags() -> bool:
    """
    Find a paper already in the library and edit its tags.
    Returns True if references.yaml was changed.
    """
    query = input("  Search by title, author, journal, tag, or DOI: ").strip()
    if not query:
        return False

    try:
        data = load_references()
    except yaml.YAMLError as e:
        print(f"  ✗  references.yaml isn't valid YAML — fix it, then try again:\n     {e}")
        return False
    except OSError as e:
        print(f"  ✗  Couldn't read references.yaml: {e}")
        return False

    hits = [
        p for p in data["papers"]
        if matches_keyword(p, query) or query.lower() in (p.get("doi") or "").lower()
    ]
    if not hits:
        print(f"  ✗  Nothing matched “{query}”.")
        return False

    shown = hits[:15]
    print()
    for n, paper in enumerate(shown, 1):
        tags = ", ".join(paper.get("tags") or []) or "—"
        print(f"  {n:>3}  {paper.get('title', '')[:66]}  ({paper.get('year') or '?'})")
        print(f"       tags: {tags}")
    if len(hits) > len(shown):
        print(f"\n  ({len(hits) - len(shown)} more matches — narrow the search to see them.)")

    raw = input("\n  Which paper? (number, Enter to cancel): ").strip()
    if not raw:
        return False
    if not raw.isdigit() or not 1 <= int(raw) <= len(shown):
        print("  ✗  Not one of the listed numbers.")
        return False

    paper = shown[int(raw) - 1]
    current = list(paper.get("tags") or [])
    print(f"\n  {paper.get('title', '')[:80]}")
    print(f"  Current tags: {', '.join(current) or '—'}")

    updated = prompt_tags(current, prompt="  Tags to add (-tag removes one, Enter to cancel): ")
    if updated == current:
        print("  No change.")
        return False

    paper["tags"] = updated
    save_references(data)
    print(f"  ✓  Tags now: {', '.join(updated) or '—'}")
    return True


def regenerate_pdf() -> bool:
    """Rebuild the PDF from whatever is currently in references.yaml."""
    try:
        papers = load_papers()
    except yaml.YAMLError as e:
        print("  ✗  references.yaml isn't valid YAML — fix it, then try again:")
        print(f"     {e}")
        return False
    except OSError as e:
        print(f"  ✗  Couldn't read references.yaml: {e}")
        return False

    if not papers:
        print("  ✗  No papers found in references.yaml — nothing to export.")
        return False

    export_pdf(papers, DEFAULT_OUTPUT)
    print(f"  ✓  {len(papers)} papers → {DEFAULT_OUTPUT}")
    return True


def prompt_and_add(choice: str) -> bool:
    """Prompt for the identifier, add the paper. Returns True if added."""
    if choice == "1":
        raw = input("  Paste DOI: ").strip()
        if not raw:
            return False
        identifier = clean_doi(raw)

    elif choice == "2":
        raw = input("  Paste PMID: ").strip()
        if not raw:
            return False
        identifier = clean_pmid(raw)
        if not identifier.isdigit():
            print("  ✗  That doesn't look like a valid PMID (should be digits only).")
            return False

    elif choice == "3":
        raw = input("  Paste link: ").strip()
        if not raw:
            return False
        kind, value = parse_url(raw)
        if kind == "unknown":
            print("  ✗  Couldn't extract a DOI or PMID from that URL.")
            print("     Try option 1 or 2 and paste the DOI / PMID directly.")
            return False
        identifier = value

    else:
        return False

    try:
        return add_paper(identifier, category_chooser=choose_category, tag_chooser=choose_tags)
    except Exception as e:
        print(f"  ✗  {e}")
        return False


def batch_import(file_path: str) -> int:
    """Import papers from a text file (one DOI or PMID per line). Returns count added."""
    path = Path(file_path.strip())
    if not path.exists():
        print(f"  ✗  File not found: {path}")
        return 0

    lines = path.read_text().strip().splitlines()
    added = 0
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        try:
            if add_paper(line):
                added += 1
        except Exception as e:
            print(f"  ✗  Error for {line}: {e}")
    return added


def main():
    print()
    print("┌──────────────────────────────────────────┐")
    print("│   PCCM Reference Library                 │")
    print("└──────────────────────────────────────────┘")

    added = 0        # papers added this session
    pending = 0      # papers added since the PDF was last written
    rebuilt = False  # whether the PDF was rebuilt at any point this session

    while True:
        print()
        print("  Add a paper by:")
        print("    1  DOI")
        print("    2  PMID")
        print("    3  Link  (PubMed or journal URL)")
        print("    4  Batch import from file")
        print()
        print("    5  Regenerate PDF only  (after editing references.yaml by hand)")
        print("    6  Add tags to a paper already in the library")
        if pending:
            print(f"    q  Done  → update PDF  ({pending} change{'s' if pending != 1 else ''} pending)")
        else:
            print("    q  Quit")

        choice = input("\n  Choice: ").strip().lower()
        print()

        if choice in ("q", "quit", ""):
            break

        if choice in ("1", "2", "3"):
            if prompt_and_add(choice):
                added += 1
                pending += 1

        elif choice == "4":
            print("  Create a text file with one DOI or PMID per line.")
            print("  Lines starting with # are treated as comments and skipped.")
            file_path = input("  File path: ").strip()
            if file_path:
                n = batch_import(file_path)
                added += n
                pending += n
                if n:
                    print(f"  ✓  Batch complete: {n} paper{'s' if n != 1 else ''} added.")

        elif choice == "5":
            print("  Regenerating PDF from references.yaml ...")
            if regenerate_pdf():
                pending = 0  # the PDF now matches the file on disk
                rebuilt = True

        elif choice == "6":
            if edit_tags():
                pending += 1

        else:
            print("  Please enter 1, 2, 3, 4, 5, 6, or q.")

    if pending:
        print(f"\nRegenerating PDF with {pending} change{'s' if pending != 1 else ''}...")
        regenerate_pdf()
        print()
    elif rebuilt:
        print(f"\nPDF is up to date{f' ({added} added this session)' if added else ''}.\n")
    else:
        print("\nNo changes made.\n")


if __name__ == "__main__":
    main()

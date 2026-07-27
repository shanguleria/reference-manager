#!/usr/bin/env python3
"""
Interactive wizard for adding papers to the PCCM reference library.
Fetches metadata automatically, then regenerates the PDF when done.

Usage (run from the project root, through the project's own .venv):
    .venv/bin/python add_reference.py

Or just double-click "Add Reference.command" in Finder, which does the same thing.
"""

import re
import sys
from pathlib import Path

# Pull logic from reference_engine.py (the underlying fetch/save engine)
sys.path.insert(0, str(Path(__file__).parent))
from reference_engine import add_paper
from export_pdf import load_papers, export_pdf, DEFAULT_OUTPUT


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
        add_paper(identifier)
        return True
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
            add_paper(line)
            added += 1
        except Exception as e:
            print(f"  ✗  Error for {line}: {e}")
    return added


def main():
    print()
    print("┌──────────────────────────────────────────┐")
    print("│   PCCM Reference Library                 │")
    print("└──────────────────────────────────────────┘")

    added = 0

    while True:
        print()
        print("  Add a paper by:")
        print("    1  DOI")
        print("    2  PMID")
        print("    3  Link  (PubMed or journal URL)")
        print("    4  Batch import from file")
        if added:
            print(f"    q  Done  → update PDF  ({added} paper{'s' if added != 1 else ''} added)")
        else:
            print("    q  Quit")

        choice = input("\n  Choice: ").strip().lower()
        print()

        if choice in ("q", "quit", ""):
            break

        if choice in ("1", "2", "3"):
            if prompt_and_add(choice):
                added += 1

        elif choice == "4":
            print("  Create a text file with one DOI or PMID per line.")
            print("  Lines starting with # are treated as comments and skipped.")
            file_path = input("  File path: ").strip()
            if file_path:
                n = batch_import(file_path)
                added += n
                if n:
                    print(f"  ✓  Batch complete: {n} paper{'s' if n != 1 else ''} added.")

        else:
            print("  Please enter 1, 2, 3, 4, or q.")

    if added:
        print(f"\nRegenerating PDF with {added} new paper{'s' if added != 1 else ''}...")
        papers = load_papers()
        export_pdf(papers, DEFAULT_OUTPUT)
        print(f"  ✓  Saved: {DEFAULT_OUTPUT}\n")
    else:
        print("\nNo changes made.\n")


if __name__ == "__main__":
    main()

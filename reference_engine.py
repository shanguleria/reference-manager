#!/usr/bin/env python3
"""
Add a paper to references.yaml by DOI or PMID.

Usage (run from the project root, through the project's own .venv):
    .venv/bin/python reference_engine.py 10.1056/NEJMoa1903297  # by DOI
    .venv/bin/python reference_engine.py 31577153               # by PMID
    .venv/bin/python reference_engine.py --batch dois.txt       # one DOI/PMID per line
"""

import argparse
import re
import sys
from pathlib import Path

import requests
import yaml

REFERENCES_FILE = Path(__file__).parent / "references.yaml"

# ── Category keywords (lowercase) → category label ──────────────────────────
CATEGORY_KEYWORDS = {
    "ARDS": ["ards", "acute respiratory distress"],
    "Mechanical Ventilation": [
        "ventilat", "tidal volume", "peep", "prone position", "extubat",
        "high-flow", "high flow", "noninvasive ventilat", "niv", "cpap",
        "bilevel", "tracheostom",
    ],
    "Sepsis": ["sepsis", "septic shock", "bacteremia", "endotoxin"],
    "Pulmonary Hypertension": [
        "pulmonary hypertension", "pulmonary arterial hypertension",
        "right heart", "right ventricul",
    ],
    "ILD / Pulmonary Fibrosis": [
        "interstitial lung", "pulmonary fibrosis", "idiopathic pulmonary",
        "ild", "hypersensitivity pneumonitis", "sarcoidosis",
    ],
    "Lung Cancer / Nodules": [
        "lung cancer", "lung nodule", "pulmonary nodule", "non-small cell",
        "small cell lung", "lung screening",
    ],
    "VTE / PE": [
        "pulmonary embolism", "venous thromboembolism", "deep vein thrombosis",
        "anticoagulat", "thrombolysis",
    ],
    "Airway Disease / COPD / Asthma": [
        "copd", "chronic obstructive", "asthma", "bronchiectasis",
        "bronchodilat", "exacerbation",
    ],
    "Critical Care General": [
        "intensive care", "critical care", "icu", "critically ill",
        "vasopressor", "fluid resuscitat", "transfusion", "nutrition",
        "delirium", "sedation", "analgesia",
    ],
    "Procedures": [
        "bronchoscop", "thoracentesis", "chest tube", "tracheostom",
        "intubat", "central line", "arterial line", "ultrasound-guided",
    ],
}


def guess_category(title: str, abstract: str) -> str:
    """Return best-guess category based on title + abstract keywords."""
    text = (title + " " + abstract).lower()
    for category, keywords in CATEGORY_KEYWORDS.items():
        if any(kw in text for kw in keywords):
            return category
    return "Other"


# ── Fetch metadata ───────────────────────────────────────────────────────────

def fetch_by_doi(doi: str) -> dict:
    """Fetch metadata from CrossRef by DOI."""
    url = f"https://api.crossref.org/works/{doi}"
    resp = requests.get(url, timeout=15)
    resp.raise_for_status()
    item = resp.json()["message"]

    title = item.get("title", [""])[0]

    authors = []
    for a in item.get("author", []):
        name = f"{a.get('given', '')} {a.get('family', '')}".strip()
        if name:
            authors.append(name)

    journal = item.get("container-title", [""])[0]

    date_parts = (
        item.get("published-print", {}).get("date-parts")
        or item.get("published-online", {}).get("date-parts")
        or [[None]]
    )
    year = date_parts[0][0] if date_parts[0] else None

    abstract = item.get("abstract", "")
    # Strip JATS XML tags if present
    abstract = re.sub(r"<[^>]+>", "", abstract).strip()

    return {
        "doi": doi,
        "pmid": None,
        "title": title,
        "authors": authors,
        "journal": journal,
        "year": year,
        "abstract": abstract,
    }


def fetch_by_pmid(pmid: str) -> dict:
    """Fetch metadata from NCBI E-utilities by PMID."""
    url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
    params = {"db": "pubmed", "id": pmid, "retmode": "xml"}
    resp = requests.get(url, params=params, timeout=15)
    resp.raise_for_status()

    import xml.etree.ElementTree as ET
    root = ET.fromstring(resp.text)
    article = root.find(".//MedlineCitation/Article")
    if article is None:
        raise ValueError(f"No article found for PMID {pmid}")

    title_el = article.find("ArticleTitle")
    title = "".join(title_el.itertext()).strip() if title_el is not None else ""

    authors = []
    for author in article.findall(".//Author"):
        last = author.findtext("LastName", "")
        first = author.findtext("ForeName", "")
        name = f"{first} {last}".strip()
        if name:
            authors.append(name)

    journal = article.findtext(".//Journal/Title", "")

    year_el = article.find(".//Journal/JournalIssue/PubDate/Year")
    year = int(year_el.text) if year_el is not None else None

    abstract_el = article.find(".//Abstract")
    abstract = ""
    if abstract_el is not None:
        abstract = " ".join(
            "".join(t.itertext()).strip()
            for t in abstract_el.findall("AbstractText")
        )

    # Try to get DOI from article IDs
    doi = None
    for aid in root.findall(".//PubmedData/ArticleIdList/ArticleId"):
        if aid.get("IdType") == "doi":
            doi = aid.text
            break

    return {
        "doi": doi,
        "pmid": pmid,
        "title": title,
        "authors": authors,
        "journal": journal,
        "year": year,
        "abstract": abstract,
    }


def is_pmid(identifier: str) -> bool:
    """Heuristic: pure digits → PMID, otherwise DOI."""
    return identifier.strip().isdigit()


def fetch_metadata(identifier: str) -> dict:
    identifier = identifier.strip()
    if is_pmid(identifier):
        return fetch_by_pmid(identifier)
    return fetch_by_doi(identifier)


# ── YAML helpers ─────────────────────────────────────────────────────────────

def load_references() -> dict:
    with open(REFERENCES_FILE) as f:
        data = yaml.safe_load(f) or {}
    if "papers" not in data or data["papers"] is None:
        data["papers"] = []
    return data


def save_references(data: dict) -> None:
    with open(REFERENCES_FILE, "w") as f:
        yaml.dump(data, f, default_flow_style=False, sort_keys=False, allow_unicode=True, width=120)


def already_exists(data: dict, doi: str | None, pmid: str | None) -> bool:
    for p in data["papers"]:
        if doi and p.get("doi") == doi:
            return True
        if pmid and p.get("pmid") == pmid:
            return True
    return False


def first_author_label(authors: list[str]) -> str:
    if not authors:
        return ""
    last = authors[0].split()[-1] if authors[0] else ""
    suffix = " et al." if len(authors) > 1 else ""
    return f"{last}{suffix}"


# ── Main ─────────────────────────────────────────────────────────────────────

def add_paper(identifier: str, category_chooser=None, tag_chooser=None) -> bool:
    """
    Fetch a paper and append it to references.yaml.
    Returns True if it was added, False if it was already in the library.

    Two optional hooks let the interactive wizard fill in what the automated
    fetch can't, without changing how batch imports and direct CLI use behave
    (both leave them as None and prompt for nothing):

      category_chooser(meta, suggested_category) -> category to use
      tag_chooser(meta)                          -> list of tags
    """
    print(f"Fetching: {identifier} ...")
    meta = fetch_metadata(identifier)

    data = load_references()
    if already_exists(data, meta["doi"], meta.get("pmid")):
        print(f"  ⏭  Already in library: {meta['title'][:80]}")
        return False

    suggested = guess_category(meta["title"], meta.get("abstract", ""))
    category = suggested
    if category_chooser is not None:
        category = (category_chooser(meta, suggested) or suggested).strip() or suggested

    tags = []
    if tag_chooser is not None:
        tags = list(tag_chooser(meta) or [])

    entry = {
        "title": meta["title"],
        "authors": first_author_label(meta["authors"]),
        "journal": meta["journal"],
        "year": meta["year"],
        "doi": meta["doi"],
        "pmid": meta.get("pmid"),
        "category": category,
        "summary": "",  # fill in manually or with an LLM later
        "tags": tags,
    }

    data["papers"].append(entry)
    save_references(data)
    print(f"  ✓  Added: {meta['title'][:80]}")
    label = "auto" if category == suggested else f"changed from {suggested}"
    print(f"     Category: {category}  ({label})")
    if tags:
        print(f"     Tags: {', '.join(tags)}")
    print(f"     → Edit 'summary' in references.yaml to add your one-liner.")
    return True


def main():
    parser = argparse.ArgumentParser(description="Add papers to references.yaml")
    parser.add_argument("identifier", nargs="?", help="DOI or PMID")
    parser.add_argument("--batch", help="Text file with one DOI/PMID per line")
    args = parser.parse_args()

    if args.batch:
        lines = Path(args.batch).read_text().strip().splitlines()
        for line in lines:
            line = line.strip()
            if line and not line.startswith("#"):
                try:
                    add_paper(line)
                except Exception as e:
                    print(f"  ✗  Error for {line}: {e}", file=sys.stderr)
    elif args.identifier:
        add_paper(args.identifier)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()

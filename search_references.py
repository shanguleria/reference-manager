#!/usr/bin/env python3
"""
Search and filter your PCCM reference library.

Usage (run from the project root, through the project's own .venv):
    .venv/bin/python search_references.py                     # list all papers
    .venv/bin/python search_references.py ARDS                # search by keyword (title, summary, tags)
    .venv/bin/python search_references.py --category "Sepsis" # filter by category
    .venv/bin/python search_references.py --tag landmark      # filter by tag
    .venv/bin/python search_references.py --year 2023         # filter by year
    .venv/bin/python search_references.py --year 2020-2024    # filter by year range
    .venv/bin/python search_references.py ARDS --tag landmark # combine filters
    .venv/bin/python search_references.py --categories        # list all categories
    .venv/bin/python search_references.py --tags              # list all tags
    .venv/bin/python search_references.py --stats             # show library statistics
"""

import argparse
import re
import sys
from pathlib import Path

import yaml

REFERENCES_FILE = Path(__file__).parent / "references.yaml"


def load_papers() -> list[dict]:
    with open(REFERENCES_FILE) as f:
        data = yaml.safe_load(f) or {}
    return data.get("papers", [])


def matches_keyword(paper: dict, keyword: str) -> bool:
    keyword = keyword.lower()
    searchable = " ".join([
        paper.get("title", ""),
        paper.get("summary", ""),
        paper.get("authors", ""),
        paper.get("journal", ""),
        " ".join(paper.get("tags", [])),
    ]).lower()
    return keyword in searchable


def matches_category(paper: dict, category: str) -> bool:
    return category.lower() in paper.get("category", "").lower()


def matches_tag(paper: dict, tag: str) -> bool:
    return tag.lower() in [t.lower() for t in paper.get("tags", [])]


def matches_year(paper: dict, year_str: str) -> bool:
    paper_year = paper.get("year")
    if paper_year is None:
        return False
    if "-" in year_str:
        start, end = year_str.split("-", 1)
        return int(start) <= paper_year <= int(end)
    return paper_year == int(year_str)


def format_paper(paper: dict, index: int) -> str:
    lines = []
    year = paper.get("year", "?")
    authors = paper.get("authors", "")
    author_str = f" ({authors})" if authors else ""
    lines.append(f"  [{index}] {paper['title']}{author_str}, {year}")

    journal = paper.get("journal", "")
    category = paper.get("category", "")
    if journal or category:
        lines.append(f"      {journal}  |  {category}")

    summary = paper.get("summary", "")
    if summary:
        wrapped = summary[:200] + ("..." if len(summary) > 200 else "")
        lines.append(f"      → {wrapped}")

    tags = paper.get("tags", [])
    if tags:
        lines.append(f"      tags: {', '.join(tags)}")

    doi = paper.get("doi", "")
    pmid = paper.get("pmid", "")
    url = paper.get("url", "")
    if doi:
        lines.append(f"      doi: {doi}")
    elif pmid:
        lines.append(f"      pmid: {pmid}")
    elif url:
        lines.append(f"      url: {url}")

    return "\n".join(lines)


def print_categories(papers: list[dict]) -> None:
    from collections import Counter
    cats = Counter(p.get("category", "Uncategorized") for p in papers)
    print("Categories:")
    for cat, count in sorted(cats.items()):
        print(f"  {cat}: {count} papers")


def print_tags(papers: list[dict]) -> None:
    from collections import Counter
    tags = Counter()
    for p in papers:
        for t in p.get("tags", []):
            tags[t] += 1
    print("Tags:")
    for tag, count in tags.most_common():
        print(f"  {tag}: {count}")


def print_stats(papers: list[dict]) -> None:
    from collections import Counter
    print(f"Total papers: {len(papers)}")
    print()

    cats = Counter(p.get("category", "Uncategorized") for p in papers)
    print("By category:")
    for cat, count in cats.most_common():
        print(f"  {cat}: {count}")
    print()

    with_summary = sum(1 for p in papers if p.get("summary"))
    with_doi = sum(1 for p in papers if p.get("doi"))
    print(f"With summary: {with_summary}/{len(papers)}")
    print(f"With DOI:     {with_doi}/{len(papers)}")


def main():
    parser = argparse.ArgumentParser(
        description="Search your PCCM reference library",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Examples:\n"
               "  .venv/bin/python search_references.py proning\n"
               "  .venv/bin/python search_references.py --category ARDS --tag landmark\n"
               "  .venv/bin/python search_references.py --year 2020-2024\n"
               "  .venv/bin/python search_references.py --stats\n",
    )
    parser.add_argument("keyword", nargs="?", help="Search keyword (matches title, summary, tags, authors)")
    parser.add_argument("--category", "-c", help="Filter by category (partial match)")
    parser.add_argument("--tag", "-t", help="Filter by tag (exact match)")
    parser.add_argument("--year", "-y", help="Filter by year or year range (e.g., 2023 or 2020-2024)")
    parser.add_argument("--categories", action="store_true", help="List all categories")
    parser.add_argument("--tags", action="store_true", help="List all tags")
    parser.add_argument("--stats", action="store_true", help="Show library statistics")
    args = parser.parse_args()

    papers = load_papers()

    if args.categories:
        print_categories(papers)
        return
    if args.tags:
        print_tags(papers)
        return
    if args.stats:
        print_stats(papers)
        return

    # Apply filters
    results = papers
    if args.keyword:
        results = [p for p in results if matches_keyword(p, args.keyword)]
    if args.category:
        results = [p for p in results if matches_category(p, args.category)]
    if args.tag:
        results = [p for p in results if matches_tag(p, args.tag)]
    if args.year:
        results = [p for p in results if matches_year(p, args.year)]

    if not results:
        print("No papers found matching your filters.")
        return

    # Group by category for display
    by_category = {}
    for i, p in enumerate(results, 1):
        cat = p.get("category", "Uncategorized")
        by_category.setdefault(cat, []).append((i, p))

    total = len(results)
    label = f"{total} paper{'s' if total != 1 else ''}"
    filters = []
    if args.keyword:
        filters.append(f'keyword="{args.keyword}"')
    if args.category:
        filters.append(f'category="{args.category}"')
    if args.tag:
        filters.append(f'tag="{args.tag}"')
    if args.year:
        filters.append(f'year={args.year}')
    filter_str = f" ({', '.join(filters)})" if filters else ""
    print(f"Found {label}{filter_str}:\n")

    for cat in sorted(by_category.keys()):
        print(f"── {cat} ──")
        for idx, paper in by_category[cat]:
            print(format_paper(paper, idx))
            print()


if __name__ == "__main__":
    main()

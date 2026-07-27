#!/usr/bin/env python3
"""
Export references.yaml to a formatted PDF.

Usage (run from the project root, through the project's own .venv):
    .venv/bin/python export_pdf.py                     # export all papers
    .venv/bin/python export_pdf.py --category ARDS     # export one category
    .venv/bin/python export_pdf.py --tag landmark      # export by tag
    .venv/bin/python export_pdf.py -o my_list.pdf      # custom output filename
"""

import argparse
import os
import platform
from collections import defaultdict
from pathlib import Path

import yaml
from fpdf import FPDF

REFERENCES_FILE = Path(__file__).parent / "references.yaml"
DEFAULT_OUTPUT = Path(__file__).parent / "PCCM_References.pdf"

# Supercategory → subcategory display order
# Categories not listed here will appear under "Other" at the end.
SUPERCATEGORIES = [
    ("Critical Care", [
        "ARDS",
        "Mechanical Ventilation",
        "Sepsis",
        "Critical Care General",
        "Cardiovascular",
        "Neuro",
        "Renal/Electrolytes",
        "GI/Liver",
        "Infectious Disease - Critical Care",
        "Procedures",
    ]),
    ("Pulmonary", [
        "Pulmonary Hypertension",
        "ILD / Pulmonary Fibrosis",
        "Airway Disease / COPD / Asthma",
        "Lung Cancer / Nodules",
        "Non-ILD Parenchymal Lung Disease",
        "VTE / PE",
        "Infectious Disease - Pulmonary",
        "PFTs and CPET",
        "Sleep and Neuromuscular",
        "Transplant",
    ]),
    ("Stats & AI", [
        "AI / Informatics",
        "Statistics",
    ]),
    ("Other", [
        "Other",
    ]),
]

# Flat list for ordering logic
CATEGORY_ORDER = [cat for _, cats in SUPERCATEGORIES for cat in cats]


def _setup_fonts(pdf) -> str:
    """
    Register TTF fonts for the current platform and return the family name.
    Falls back to the built-in 'Helvetica' if no suitable fonts are found.
    """
    system = platform.system()
    try:
        if system == "Darwin":
            d = "/System/Library/Fonts/Supplemental"
            variants = [
                ("",   f"{d}/Arial.ttf"),
                ("B",  f"{d}/Arial Bold.ttf"),
                ("I",  f"{d}/Arial Italic.ttf"),
                ("BI", f"{d}/Arial Bold Italic.ttf"),
            ]
        elif system == "Windows":
            d = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
            variants = [
                ("",   os.path.join(d, "arial.ttf")),
                ("B",  os.path.join(d, "arialbd.ttf")),
                ("I",  os.path.join(d, "ariali.ttf")),
                ("BI", os.path.join(d, "arialbi.ttf")),
            ]
        else:
            # Linux — try Arial (msttcorefonts) then Liberation Sans
            candidates = [
                ("/usr/share/fonts/truetype/msttcorefonts",
                 "Arial.ttf", "Arial_Bold.ttf", "Arial_Italic.ttf", "Arial_Bold_Italic.ttf"),
                ("/usr/share/fonts/truetype/liberation",
                 "LiberationSans-Regular.ttf", "LiberationSans-Bold.ttf",
                 "LiberationSans-Italic.ttf", "LiberationSans-BoldItalic.ttf"),
            ]
            for d, r, b, i, bi in candidates:
                if Path(d, r).exists():
                    variants = [
                        ("",   os.path.join(d, r)),
                        ("B",  os.path.join(d, b)),
                        ("I",  os.path.join(d, i)),
                        ("BI", os.path.join(d, bi)),
                    ]
                    break
            else:
                return "Helvetica"

        if not all(Path(path).exists() for _, path in variants):
            return "Helvetica"

        for style, path in variants:
            pdf.add_font("Sans", style, path)
        return "Sans"

    except Exception:
        return "Helvetica"


class ReferencesPDF(FPDF):
    font = "Helvetica"  # set by export_pdf() after font detection

    def header(self):
        pass  # no running header

    def footer(self):
        self.set_y(-15)
        self.set_font(self.font, "I", 8)
        self.set_text_color(120, 120, 120)
        self.cell(0, 10, f"Page {self.page_no()}/{{nb}}", align="C")


def load_papers() -> list[dict]:
    with open(REFERENCES_FILE) as f:
        data = yaml.safe_load(f) or {}
    return data.get("papers", [])


def build_link(paper: dict) -> str:
    """Return the best available link for a paper."""
    if paper.get("doi"):
        return f"https://doi.org/{paper['doi']}"
    if paper.get("pmid"):
        return f"https://pubmed.ncbi.nlm.nih.gov/{paper['pmid']}/"
    return paper.get("url", "")


def export_pdf(papers: list[dict], output_path: Path, title: str = "Pulmonary & Critical Care Reference Library"):
    pdf = ReferencesPDF(orientation="P", unit="mm", format="Letter")
    pdf.alias_nb_pages()
    pdf.set_auto_page_break(auto=True, margin=20)

    # Register fonts for this platform
    pdf.font = _setup_fonts(pdf)
    F = pdf.font

    # ── Title Page ────────────────────────────────────────────────────
    pdf.add_page()
    pdf.ln(60)
    pdf.set_font(F, "B", 28)
    pdf.set_text_color(30, 30, 30)
    pdf.multi_cell(0, 12, title, align="C")
    pdf.ln(10)
    pdf.set_font(F, "", 14)
    pdf.set_text_color(80, 80, 80)
    pdf.cell(0, 10, f"{len(papers)} papers", align="C")
    pdf.ln(20)

    # Group papers by category
    by_cat = defaultdict(list)
    for p in papers:
        by_cat[p.get("category", "Other")].append(p)

    # Build supercategory → subcategory structure, including any unlisted categories
    listed_cats = set(CATEGORY_ORDER)
    unlisted = sorted(c for c in by_cat if c not in listed_cats)
    active_supers = []
    for super_name, sub_cats in SUPERCATEGORIES:
        active_subs = [c for c in sub_cats if c in by_cat]
        if active_subs:
            active_supers.append((super_name, active_subs))
    if unlisted:
        if active_supers and active_supers[-1][0] == "Other":
            active_supers[-1] = ("Other", active_supers[-1][1] + unlisted)
        else:
            active_supers.append(("Other", unlisted))

    # Create internal links for supercategories and subcategories
    super_links = {}
    cat_links = {}
    for super_name, sub_cats in active_supers:
        super_links[super_name] = pdf.add_link()
        for cat in sub_cats:
            cat_links[cat] = pdf.add_link()

    # ── Table of Contents ─────────────────────────────────────────────
    for super_name, sub_cats in active_supers:
        super_count = sum(len(by_cat[c]) for c in sub_cats)
        pdf.set_font(F, "B", 13)
        pdf.set_text_color(30, 30, 30)
        pdf.cell(0, 8, f"{super_name}  ({super_count})", align="C", link=super_links[super_name])
        pdf.ln(6)
        pdf.set_font(F, "", 10)
        for cat in sub_cats:
            pdf.set_text_color(20, 60, 120)
            pdf.cell(0, 6, f"{cat}  ({len(by_cat[cat])})", align="C", link=cat_links[cat])
            pdf.ln(5)
        pdf.ln(3)

    # ── Paper Pages ───────────────────────────────────────────────────
    for super_name, sub_cats in active_supers:
        # Supercategory divider page
        pdf.add_page()
        pdf.set_link(super_links[super_name], y=0, page=pdf.page_no())
        # Outline bookmark (shows in Preview's Table of Contents sidebar)
        pdf.start_section(super_name, level=0)
        pdf.ln(80)
        pdf.set_font(F, "B", 30)
        pdf.set_text_color(30, 80, 140)
        pdf.cell(0, 15, super_name, align="C")
        pdf.ln(16)
        pdf.set_draw_color(30, 80, 140)
        pdf.set_line_width(0.8)
        pdf.line(60, pdf.get_y(), 210 - 60, pdf.get_y())

        for cat in sub_cats:
            cat_papers = by_cat[cat]

            pdf.add_page()
            pdf.set_link(cat_links[cat], y=0, page=pdf.page_no())
            # Nested outline bookmark under its supercategory
            pdf.start_section(cat, level=1)
            pdf.set_font(F, "B", 18)
            pdf.set_text_color(30, 80, 140)
            pdf.cell(0, 12, cat)
            pdf.ln(10)

            pdf.set_draw_color(30, 80, 140)
            pdf.set_line_width(0.5)
            x = pdf.get_x()
            pdf.line(x, pdf.get_y(), x + 190, pdf.get_y())
            pdf.ln(6)

            for i, paper in enumerate(cat_papers):
                if pdf.get_y() > 230:
                    pdf.add_page()

                year = paper.get("year", "")
                authors = paper.get("authors", "")
                link = build_link(paper)

                pdf.set_font(F, "B", 11)
                if link:
                    pdf.set_text_color(20, 60, 120)
                else:
                    pdf.set_text_color(30, 30, 30)
                pdf.multi_cell(0, 5.5, paper["title"], new_x="LMARGIN", new_y="NEXT")

                journal = paper.get("journal", "")
                meta_parts = [p for p in [authors, journal, str(year) if year else ""] if p]
                if meta_parts:
                    pdf.set_font(F, "I", 9)
                    pdf.set_text_color(80, 80, 80)
                    pdf.cell(0, 5, "  ".join(meta_parts))
                    pdf.ln(5)

                summary = paper.get("summary", "")
                if summary:
                    pdf.set_font(F, "", 9.5)
                    pdf.set_text_color(50, 50, 50)
                    pdf.multi_cell(0, 4.8, summary, new_x="LMARGIN", new_y="NEXT")

                tags = paper.get("tags", [])
                if tags:
                    pdf.set_font(F, "I", 8)
                    pdf.set_text_color(100, 100, 100)
                    pdf.cell(0, 5, "Tags: " + ", ".join(tags))
                    pdf.ln(4)

                if link:
                    pdf.set_font(F, "", 8)
                    pdf.set_text_color(40, 90, 160)
                    pdf.cell(0, 5, link, link=link)
                    pdf.ln(4)

                pdf.ln(4)

    pdf.output(str(output_path))
    print(f"Exported {len(papers)} papers to {output_path}")


def main():
    parser = argparse.ArgumentParser(description="Export references to PDF")
    parser.add_argument("--category", "-c", help="Export only this category")
    parser.add_argument("--tag", "-t", help="Export only papers with this tag")
    parser.add_argument("-o", "--output", help="Output PDF filename")
    args = parser.parse_args()

    papers = load_papers()

    title = "Pulmonary & Critical Care Reference Library"
    if args.category:
        papers = [p for p in papers if args.category.lower() in p.get("category", "").lower()]
        title = f"{args.category} References"
    if args.tag:
        papers = [p for p in papers if args.tag.lower() in [t.lower() for t in p.get("tags", [])]]
        title = f"References — tag: {args.tag}"

    if not papers:
        print("No papers match your filters.")
        return

    output = Path(args.output) if args.output else DEFAULT_OUTPUT
    export_pdf(papers, output, title)


if __name__ == "__main__":
    main()

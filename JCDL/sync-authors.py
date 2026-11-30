#!/usr/bin/env python3
"""Generate authors.tex and keywords.tex from JCDL-METADATA.md."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
METADATA = ROOT / "JCDL-METADATA.md"
AUTHORS_OUT = ROOT / "authors.tex"
KEYWORDS_OUT = ROOT / "keywords.tex"

SECTION = re.compile(
    r"^## (?P<title>.+?)\s*\n(?P<body>.*?)(?=^## |\Z)",
    re.MULTILINE | re.DOTALL,
)
SHORT_AUTHORS = re.compile(r"^\*\*Short authors:\*\*\s*(.+)\s*$", re.MULTILINE)
AUTHOR_HEADING = re.compile(r"^### (.+)\s*$", re.MULTILINE)
FIELD = re.compile(r"^- ([A-Za-z]+):\s*(.+)\s*$")
BULLET = re.compile(r"^- (.+)\s*$")

FIELD_MAP = {
    "Email": "email",
    "ORCID": "orcid",
    "Institution": "institution",
    "Department": "department",
    "City": "city",
    "Country": "country",
}
REQUIRED = ("email", "orcid", "institution", "city", "country")


def latex_escape(text: str) -> str:
    return (
        text.replace("\\", "\\textbackslash{}")
        .replace("&", "\\&")
        .replace("%", "\\%")
        .replace("#", "\\#")
        .replace("_", "\\_")
    )


def section_body(text: str, title: str) -> str:
    for match in SECTION.finditer(text):
        if match.group("title").strip() == title:
            return match.group("body")
    sys.exit(f"No ## {title} section found in {METADATA.name}")


def parse_keywords_markdown(section: str) -> list[str]:
    keywords = []
    for line in section.splitlines():
        match = BULLET.match(line.strip())
        if match:
            keywords.append(match.group(1).strip())
    if not keywords:
        sys.exit("Keywords section has no bullet items")
    return keywords


def parse_authors_markdown(section: str) -> tuple[str, list[dict]]:
    short_match = SHORT_AUTHORS.search(section)
    if not short_match:
        sys.exit("Authors section is missing **Short authors:** …")
    shortauthors = short_match.group(1).strip()

    headings = list(AUTHOR_HEADING.finditer(section))
    if not headings:
        sys.exit("Authors section has no ### Author Name headings")

    authors: list[dict] = []
    for i, heading in enumerate(headings):
        name = heading.group(1).strip()
        start = heading.end()
        end = headings[i + 1].start() if i + 1 < len(headings) else len(section)
        body = section[start:end]

        fields: dict[str, str] = {}
        for line in body.splitlines():
            match = FIELD.match(line.strip())
            if not match:
                continue
            label, value = match.group(1), match.group(2).strip()
            key = FIELD_MAP.get(label)
            if key is None:
                sys.exit(f"Unknown author field '{label}' under {name}")
            fields[key] = value

        missing = [key for key in REQUIRED if key not in fields]
        if missing:
            sys.exit(f"Author {name} missing: {', '.join(missing)}")

        authors.append({"name": name, **fields})

    return shortauthors, authors


def render_author(author: dict) -> str:
    lines = [
        f"\\author{{{latex_escape(author['name'])}}}",
        f"\\email{{{latex_escape(author['email'])}}}",
        f"\\orcid{{{author['orcid']}}}",
        "\\affiliation{%",
        f"  \\institution{{{latex_escape(author['institution'])}}}",
    ]
    if department := author.get("department"):
        lines.append(f"  \\department{{{latex_escape(department)}}}")
    lines.extend(
        [
            f"  \\city{{{latex_escape(author['city'])}}}",
            f"  \\country{{{latex_escape(author['country'])}}}",
            "}",
        ]
    )
    return "\n".join(lines)


def write_authors(text: str) -> int:
    shortauthors, authors = parse_authors_markdown(section_body(text, "Authors"))
    body = "\n\n".join(render_author(a) for a in authors)
    content = (
        "% Generated from JCDL-METADATA.md — do not edit by hand.\n"
        "% Run: python3 sync-authors.py\n\n"
        f"{body}\n\n"
        f"\\renewcommand{{\\shortauthors}}{{{latex_escape(shortauthors)}}}\n"
    )
    AUTHORS_OUT.write_text(content, encoding="utf-8")
    return len(authors)


def write_keywords(text: str) -> int:
    keywords = parse_keywords_markdown(section_body(text, "Keywords"))
    joined = ", ".join(latex_escape(k) for k in keywords)
    content = (
        "% Generated from JCDL-METADATA.md — do not edit by hand.\n"
        "% Run: python3 sync-authors.py\n\n"
        f"\\keywords{{{joined}}}\n"
    )
    KEYWORDS_OUT.write_text(content, encoding="utf-8")
    return len(keywords)


def main() -> None:
    text = METADATA.read_text(encoding="utf-8")
    n_authors = write_authors(text)
    n_keywords = write_keywords(text)
    print(f"Wrote {AUTHORS_OUT.name} ({n_authors} authors)")
    print(f"Wrote {KEYWORDS_OUT.name} ({n_keywords} keywords)")


if __name__ == "__main__":
    main()

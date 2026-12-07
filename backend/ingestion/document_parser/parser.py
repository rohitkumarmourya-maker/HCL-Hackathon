"""Split documents into sections.

Markdown / README -> one section per heading (headings inside ``` code blocks are ignored)
TXT / RST         -> one section per RST heading (plain text without headings = one section)
PDF               -> one section per page (PyMuPDF), titled from the PDF's table of contents
"""

import re
from dataclasses import dataclass
from pathlib import Path

HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
RST_UNDERLINE = re.compile(r"^([=\-~^])\1{2,}\s*$")


@dataclass
class Section:
    heading: str        # e.g. "Install > Windows"
    lines: list[str]    # the lines the section's line numbers refer to (a file or a PDF page)
    start_line: int     # 1-based, inclusive
    end_line: int
    page: int = 0       # PDF page number, 0 for text files


def parse_markdown(lines: list[str], title: str) -> list[Section]:
    headings = []       # (line_number, level, text)
    in_code_block = False
    for number, line in enumerate(lines, 1):
        if line.lstrip().startswith(("```", "~~~")):
            in_code_block = not in_code_block
        elif not in_code_block and (match := HEADING.match(line)):
            headings.append((number, len(match[1]), match[2]))

    sections = []
    first_heading = headings[0][0] if headings else len(lines) + 1
    if first_heading > 1:  # text before the first heading
        sections.append(Section(title, lines, 1, first_heading - 1))

    path = []  # stack of (level, text) to build "Parent > Child" headings
    for i, (number, level, text) in enumerate(headings):
        path = [(lvl, t) for lvl, t in path if lvl < level] + [(level, text)]
        end = headings[i + 1][0] - 1 if i + 1 < len(headings) else len(lines)
        sections.append(Section(" > ".join(t for _, t in path), lines, number, end))
    return sections


def parse_text(lines: list[str], title: str) -> list[Section]:
    """Plain text / RST. RST headings are a line underlined with ===, ---, ~~~ or ^^^."""
    starts = [n for n in range(1, len(lines))
              if lines[n - 1].strip() and RST_UNDERLINE.match(lines[n])
              and len(lines[n].strip()) >= len(lines[n - 1].strip())]
    if not starts or starts[0] > 1:
        starts.insert(0, 1)
    sections = []
    for i, start in enumerate(starts):
        end = starts[i + 1] - 1 if i + 1 < len(starts) else len(lines)
        heading = title if start == 1 and not RST_UNDERLINE.match(lines[1] if len(lines) > 1 else "") \
            else lines[start - 1].strip()
        sections.append(Section(heading, lines, start, end))
    return sections if lines else []


def parse_pdf(path: Path) -> list[Section]:
    import pymupdf

    sections = []
    with pymupdf.open(path) as pdf:
        toc = pdf.get_toc()  # [[level, title, page], ...]
        for page_number, page in enumerate(pdf, 1):
            lines = page.get_text().split("\n")
            if not any(line.strip() for line in lines):
                continue  # scanned page without text (needs OCR -> image segment)
            titles = [title for _, title, start_page in toc if start_page <= page_number]
            heading = titles[-1] if titles else path.name
            sections.append(Section(heading, lines, 1, len(lines), page=page_number))
    return sections

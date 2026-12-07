"""Turn document sections into chunks of about `doc_max_chars` characters.

Paragraphs (separated by blank lines) are packed together until the limit is reached.
A ``` code block is never cut in half unless it alone is bigger than the limit.
"""

from ..common import Chunk, Segment, SourceFile, make_chunk_id, read_lines
from ..config import Settings
from .parser import Section, parse_markdown, parse_pdf, parse_text


def chunk_document(file: SourceFile, settings: Settings) -> list[Chunk]:
    title = file.abs_path.name
    if file.language == "pdf":
        sections = parse_pdf(file.abs_path)
    elif file.language == "markdown":
        sections = parse_markdown(read_lines(file.abs_path), title)
    else:
        sections = parse_text(read_lines(file.abs_path), title)

    chunks = []
    for section in sections:
        for start, end in _pack_paragraphs(section, settings.doc_max_chars):
            text = "\n".join(section.lines[start - 1:end])
            chunk_type = "pdf_page" if section.page else "section"
            page_info = f" (page {section.page})" if section.page else ""
            chunks.append(Chunk(
                id=make_chunk_id(Segment.DOCS, file.path, start, end, section.page),
                segment=Segment.DOCS,
                path=file.path,
                text=text,
                start_line=start,
                end_line=end,
                chunk_type=chunk_type,
                language=file.language,
                page=section.page,
                heading=section.heading,
                header=f"Document: {file.path}{page_info}\nSection: {section.heading}",
                extra={"has_mermaid": "```mermaid" in text},
            ))
    return chunks


def _paragraphs(section: Section) -> list[tuple[int, int]]:
    """(start, end) line ranges of paragraphs; a ``` code block counts as one paragraph."""
    paragraphs, start, in_code_block = [], None, False
    for n in range(section.start_line, section.end_line + 1):
        line = section.lines[n - 1]
        if line.lstrip().startswith(("```", "~~~")):
            in_code_block = not in_code_block
        if not line.strip() and not in_code_block:
            if start is not None:
                paragraphs.append((start, n - 1))
                start = None
        elif start is None:
            start = n
    if start is not None:
        paragraphs.append((start, section.end_line))
    return paragraphs


def _pack_paragraphs(section: Section, max_chars: int) -> list[tuple[int, int]]:
    size = lambda a, b: sum(len(section.lines[i - 1]) + 1 for i in range(a, b + 1))  # noqa: E731

    pieces = []  # split paragraphs that are too big on their own into line groups
    for start, end in _paragraphs(section):
        if size(start, end) <= max_chars:
            pieces.append((start, end))
            continue
        group_start = start
        for n in range(start, end + 1):
            if n > group_start and size(group_start, n) > max_chars:
                pieces.append((group_start, n - 1))
                group_start = n
        pieces.append((group_start, end))

    ranges = []  # join neighbouring pieces while they fit in max_chars
    for start, end in pieces:
        if ranges and size(ranges[-1][0], end) <= max_chars:
            ranges[-1] = (ranges[-1][0], end)
        else:
            ranges.append((start, end))
    return ranges

"""Split a code file into chunks along its functions, methods and classes.

  * each top-level function           -> its own chunk
  * each method of a class            -> its own chunk
  * the rest of a class (docstring, fields) -> a "class" chunk
  * everything else (imports, constants, main) -> "module" chunks
  * anything longer than `code_max_lines` is cut into overlapping windows

Every non-empty line of the file ends up in exactly one unit, with exact line numbers.
"""

from ..common import Chunk, Segment, SourceFile, make_chunk_id, read_lines
from ..config import Settings
from .parser import Symbol, parse_code


def chunk_code_file(file: SourceFile, settings: Settings) -> list[Chunk]:
    lines = read_lines(file.abs_path)
    symbols, imports = parse_code("\n".join(lines), file.language)

    units = []          # (start_line, end_line, chunk_type, symbol or None)
    used = set()        # line numbers already assigned to a unit

    def add_unit(start, end, chunk_type, symbol):
        start, end = max(1, start), min(len(lines), end)
        units.append((start, end, chunk_type, symbol))
        used.update(range(start, end + 1))

    for sym in [s for s in symbols if s.parent is None]:
        if sym.kind != "class":
            add_unit(sym.start_line, sym.end_line, sym.kind, sym)
            continue
        members = [m for m in symbols if m.parent == sym.name
                   and sym.start_line <= m.start_line and m.end_line <= sym.end_line]
        for member in members:
            add_unit(member.start_line, member.end_line, member.kind, member)
        for start, end in _free_ranges(lines, sym.start_line, sym.end_line, used):
            add_unit(start, end, "class", sym)

    for start, end in _free_ranges(lines, 1, len(lines), used):
        add_unit(start, end, "module", None)

    chunks = []
    for start, end, chunk_type, sym in sorted(units, key=lambda u: u[0]):
        for w_start, w_end in _windows(start, end, settings.code_max_lines, settings.code_overlap_lines):
            chunks.append(_make_chunk(file, lines, w_start, w_end, chunk_type, sym, imports))
    return chunks


def _make_chunk(file, lines, start, end, chunk_type, sym: Symbol | None, imports) -> Chunk:
    header = f"File: {file.path} ({file.language})"
    if sym:
        header += f"\n{sym.kind} {sym.name}"
    elif imports:
        header += "\nImports: " + ", ".join(imports[:20])
    return Chunk(
        id=make_chunk_id(Segment.CODE, file.path, start, end, salt=chunk_type),
        segment=Segment.CODE,
        path=file.path,
        text="\n".join(lines[start - 1:end]),
        start_line=start,
        end_line=end,
        chunk_type=chunk_type,
        language=file.language,
        symbol=sym.name if sym else "",
        header=header,
        extra={"calls": sym.calls[:50]} if sym and sym.calls else {},
    )


def _free_ranges(lines, start, end, used) -> list[tuple[int, int]]:
    """Runs of lines in [start, end] that are not used yet and contain some text."""
    ranges, run = [], []
    for n in range(start, end + 2):
        if n <= end and n not in used:
            run.append(n)
            continue
        filled = [i for i in run if lines[i - 1].strip()]
        if filled:
            ranges.append((filled[0], filled[-1]))
        run = []
    return ranges


def _windows(start, end, max_lines, overlap) -> list[tuple[int, int]]:
    """Cut [start, end] into windows of at most max_lines lines that overlap a little."""
    windows = []
    while True:
        w_end = min(end, start + max_lines - 1)
        windows.append((start, w_end))
        if w_end == end:
            return windows
        start = w_end + 1 - overlap

from ingestion import Segment, Settings, SourceFile
from ingestion.document_parser import chunk_document


def test_markdown_sections(sample_repo):
    file = SourceFile("README.md", sample_repo / "README.md", Segment.DOCS, "markdown")
    chunks = chunk_document(file, Settings())
    headings = [c.heading for c in chunks]
    assert headings == ["Sample", "Sample > Setup", "Sample > Architecture"]  # '#' in code block ignored
    lines = (sample_repo / "README.md").read_text().splitlines()
    for chunk in chunks:
        assert chunk.text == "\n".join(lines[chunk.start_line - 1:chunk.end_line])
    assert chunks[2].extra["has_mermaid"] is True


def test_pdf_pages(sample_repo):
    file = SourceFile("docs/design.pdf", sample_repo / "docs/design.pdf", Segment.DOCS, "pdf")
    chunks = chunk_document(file, Settings())
    assert [(c.page, c.heading) for c in chunks] == [(1, "Architecture"), (2, "Data Layer")]
    assert "JWT" in chunks[0].text
    assert chunks[0].location.startswith("docs/design.pdf#page=1")


def test_rst_headings(tmp_path):
    path = tmp_path / "index.rst"
    path.write_text("Intro text.\n\nInstalling\n----------\n\npip install pkg\n\nUsage\n=====\n\nCall it.\n")
    chunks = chunk_document(SourceFile("index.rst", path, Segment.DOCS, "text"), Settings())
    assert [(c.heading, c.start_line) for c in chunks] == [("index.rst", 1), ("Installing", 3), ("Usage", 8)]


def test_long_document_is_packed(tmp_path):
    path = tmp_path / "guide.md"
    path.write_text("# Guide\n\n" + "\n\n".join("word " * 80 for _ in range(30)) + "\n")
    chunks = chunk_document(SourceFile("guide.md", path, Segment.DOCS, "markdown"), Settings())
    assert len(chunks) > 5
    assert all(len(c.text) <= Settings().doc_max_chars for c in chunks)

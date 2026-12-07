import pytest
from PIL import Image

from conftest import write
from ingestion import Segment, Settings, SourceFile
from ingestion.image_parser import chunk_image_file

ARCHITECTURE_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" width="400" height="200">
  <style>.box { fill: red }</style>
  <text x="20" y="35">AuthService</text>
  <text x="200" y="35">user_repository</text>
  <text x="120" y="80">calls app/auth.py</text>
</svg>
"""


def parse(root, rel):
    return chunk_image_file(SourceFile(rel, root / rel, Segment.IMAGES, rel.rsplit(".", 1)[-1]), Settings())


def test_svg_diagram_links_to_code(sample_repo):
    write(sample_repo, "docs/architecture.svg", ARCHITECTURE_SVG)
    [chunk] = parse(sample_repo, "docs/architecture.svg")
    assert chunk.chunk_type == "architecture_diagram" and chunk.location == "docs/architecture.svg"
    assert "AuthService" in chunk.text and "fill: red" not in chunk.text
    assert {"AuthService", "user_repository"} <= set(chunk.extra["referenced_symbols"])
    assert chunk.extra["referenced_files"] == ["app/auth.py"]
    assert (chunk.extra["width"], chunk.extra["height"]) == (400, 200)


def test_png_screenshot(sample_repo):
    Image.new("RGB", (300, 200), "white").save(sample_repo / "docs/login_screenshot.png")
    [chunk] = parse(sample_repo, "docs/login_screenshot.png")
    assert chunk.chunk_type == "screenshot" and chunk.extra["width"] == 300


def test_text_diagrams(sample_repo):
    write(sample_repo, "docs/flow.mmd", "graph TD; Client-->AuthService")
    write(sample_repo, "docs/system.drawio", '<mxCell value="&lt;b&gt;OrderService&lt;/b&gt;"/><mxCell value="db_writer"/>')
    assert "Client-->AuthService" in parse(sample_repo, "docs/flow.mmd")[0].text
    drawio = parse(sample_repo, "docs/system.drawio")[0]
    assert {"OrderService", "db_writer"} <= set(drawio.text.split())


def test_fake_image_is_rejected(sample_repo):
    with pytest.raises(Exception):
        parse(sample_repo, "docs/diagram.png")                       # sample repo has a fake PNG

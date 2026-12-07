"""Turn an image or diagram file into one chunk for the `images` segment.

The chunk text is everything we can read from the image:
  * SVG / draw.io labels, PlantUML / Mermaid source (these diagrams are text already)
  * OCR text (Pillow + Tesseract, only if Tesseract is installed)
  * a Gemini description (only if CODESENSE_IMAGE_VISION=true)
Code-like names found in that text (`AuthService`, `user_id`) are stored as links to the code.
The agent can still open the original image at `path` for a question-specific look.
"""

import html
import io
import logging
import re
from pathlib import Path

from defusedxml import ElementTree  # repo files are untrusted: blocks XML entity attacks
from PIL import Image, ImageOps

from ..common import Chunk, Segment, SourceFile, make_chunk_id
from ..config import Settings
from ..linking import code_identifiers, find_references, repo_root

log = logging.getLogger(__name__)

TEXT_DIAGRAMS = {".puml", ".mmd"}
MAX_TEXT_CHARS = 6000
MIN_SIDE = 48                       # smaller images are icons: no OCR, no Gemini call
GEMINI_FORMATS = {"PNG": "image/png", "JPEG": "image/jpeg", "WEBP": "image/webp"}
KINDS = [                           # guessed from the file name, then from the Gemini description
    ("er_diagram", ("erd", "er_diagram", "er-diagram", "entity", "schema", "database")),
    ("architecture_diagram", ("architecture", "arch", "hld", "system", "component", "deployment")),
    ("workflow_diagram", ("flow", "sequence", "workflow", "pipeline", "process")),
    ("diagram", ("diagram", "uml", "graph", "chart")),
    ("screenshot", ("screenshot", "screen", "ui", "demo", "dashboard", "page")),
    ("logo", ("logo", "icon", "badge", "favicon", "banner")),
]


def chunk_image_file(file: SourceFile, settings: Settings) -> list[Chunk]:
    path, ext = file.abs_path, Path(file.path).suffix.lower()
    if path.stat().st_size > settings.max_image_mb * 1024 * 1024:
        raise ValueError(f"image larger than {settings.max_image_mb} MB")

    info = {"format": ext[1:].upper(), "width": 0, "height": 0, "ocr": "", "description": "", "source": ""}
    if ext in TEXT_DIAGRAMS:
        info["source"] = path.read_text(encoding="utf-8", errors="replace")
    elif ext == ".drawio":
        info["source"] = _drawio_labels(path.read_text(encoding="utf-8", errors="replace"))
    elif ext == ".svg":
        info.update(_read_svg(path))
    else:
        info.update(_read_picture(path, settings))

    text_parts = [info["description"], info["source"], info["ocr"]]
    all_text = "\n".join(t for t in text_parts if t)
    kind = _kind(file.path, info["description"], info["width"], info["height"])

    lines = [f"Image: {file.path}", f"Kind: {kind}, {info['format']} {info['width']}x{info['height']}"]
    if info["description"]:
        lines.append("Description:\n" + info["description"])
    if info["source"]:
        lines.append("Text in diagram:\n" + info["source"])
    if info["ocr"]:
        lines.append("Text in image (OCR):\n" + info["ocr"])

    files, _, symbols = find_references(all_text, repo_root(file))
    return [Chunk(
        id=make_chunk_id(Segment.IMAGES, file.path, 0, 0, salt="image"),
        segment=Segment.IMAGES,
        path=file.path,
        text="\n".join(lines)[:MAX_TEXT_CHARS],
        start_line=0,
        end_line=0,
        chunk_type=kind,
        language=file.language,
        symbol=Path(file.path).stem,
        header=f"Image file: {file.path} ({kind})",
        extra={k: v for k, v in {
            "width": info["width"], "height": info["height"],
            "has_ocr": bool(info["ocr"]), "has_description": bool(info["description"]),
            "referenced_files": files,
            "referenced_symbols": list(dict.fromkeys(symbols + code_identifiers(all_text)))[:50],
        }.items() if v not in ("", [])},
    )]


def _read_picture(path: Path, settings: Settings) -> dict:
    with Image.open(path) as probe:
        probe.verify()                          # raises on a corrupt or fake image
    with Image.open(path) as img:
        width, height, fmt = img.width, img.height, img.format or "?"
        if width * height > settings.max_image_pixels:
            raise ValueError("image has too many pixels")
        picture = img.convert("RGB")
    result = {"format": fmt, "width": width, "height": height}
    if min(width, height) < MIN_SIDE:
        return result
    result["ocr"] = _ocr(picture, settings)
    if settings.image_vision:
        result["description"] = _describe(path, picture, fmt, settings)
    return result


def _ocr(picture: Image.Image, settings: Settings) -> str:
    try:
        import pytesseract
        if settings.tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = settings.tesseract_cmd
        gray = ImageOps.grayscale(picture)
        if max(gray.size) < 1000:               # small text reads better when enlarged
            gray = gray.resize((gray.width * 2, gray.height * 2))
        return re.sub(r"\n\s*\n+", "\n", pytesseract.image_to_string(gray, timeout=30)).strip()
    except Exception as error:                  # Tesseract not installed, timeout, ...
        log.info("OCR skipped: %s", error)
        return ""


def _describe(path: Path, picture: Image.Image, fmt: str, settings: Settings) -> str:
    from .vision import describe_image
    if fmt in GEMINI_FORMATS:
        data, mime = path.read_bytes(), GEMINI_FORMATS[fmt]
    else:                                       # GIF, BMP, ... -> send as PNG
        buffer = io.BytesIO()
        picture.save(buffer, format="PNG")
        data, mime = buffer.getvalue(), "image/png"
    try:
        return describe_image(data, mime, settings.vision_model)
    except Exception as error:                  # a description is a bonus: never fail ingestion on it
        log.warning("Gemini description failed for %s: %s", path.name, error)
        return ""


def _read_svg(path: Path) -> dict:
    root = ElementTree.fromstring(path.read_bytes())
    texts = []
    for element in root.iter():
        tag = element.tag.rsplit("}", 1)[-1] if isinstance(element.tag, str) else ""
        if tag in ("text", "tspan", "title", "desc", "div", "span", "p") and element.text and element.text.strip():
            texts.append(element.text.strip())
    width, height = _number(root.get("width")), _number(root.get("height"))
    if not (width and height) and root.get("viewBox"):
        box = re.findall(r"[\d.]+", root.get("viewBox"))
        width, height = (int(float(box[2])), int(float(box[3]))) if len(box) == 4 else (0, 0)
    return {"format": "SVG", "width": width, "height": height, "source": "\n".join(dict.fromkeys(texts))}


def _drawio_labels(xml: str) -> str:
    """Labels of draw.io shapes (value="..."), with their HTML formatting removed."""
    labels = (re.sub(r"<[^>]+>", " ", html.unescape(v)).strip() for v in re.findall(r'value="([^"]*)"', xml))
    return "\n".join(dict.fromkeys(label for label in labels if label))


def _number(value) -> int:
    match = re.match(r"\s*([\d.]+)\s*(px)?\s*$", value or "")
    return int(float(match[1])) if match else 0


def _kind(path: str, description: str, width: int, height: int) -> str:
    if 0 < max(width, height) < MIN_SIDE:
        return "logo"
    name = path.lower()
    for kind, words in KINDS:
        if any(word in name for word in words):
            return kind
    start = description.lower()[:300]
    for kind, phrase in (("er_diagram", "er diagram"), ("architecture_diagram", "architecture"),
                         ("workflow_diagram", "sequence"), ("screenshot", "screenshot")):
        if phrase in start:
            return kind
    return "image"

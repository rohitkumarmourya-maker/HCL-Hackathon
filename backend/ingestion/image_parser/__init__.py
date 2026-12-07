"""Image parser: diagrams, screenshots, SVG / draw.io / PlantUML / Mermaid -> chunks for the `images` segment."""

from .chunker import chunk_image_file

__all__ = ["chunk_image_file"]

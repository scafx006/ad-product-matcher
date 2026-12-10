import io
import os

import pytest
from PIL import Image, ImageDraw

# Local runs use SQLite. CI sets DATABASE_URL to a real PostgreSQL service.
os.environ.setdefault("DATABASE_URL", "sqlite+pysqlite:///./test.db")


def _png(img: Image.Image, fmt: str = "PNG") -> bytes:
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    return buf.getvalue()


def make_product_image(size: int = 256, seed: int = 0) -> Image.Image:
    """A simple synthetic 'product photo': gradient background plus shapes.
    Different seeds give visually different images."""
    img = Image.new("RGB", (size, size))
    draw = ImageDraw.Draw(img)
    for x in range(size):
        shade = (x * 255) // size
        draw.line([(x, 0), (x, size)], fill=(shade, 80 + seed * 40 % 175, 255 - shade))
    offset = (seed * 53) % (size // 2)
    draw.ellipse([offset, offset, offset + size // 2, offset + size // 2], fill=(240, 240, 240))
    draw.rectangle([size - offset - 60, 20, size - offset - 10, size - 20], fill=(10, 10, 10))
    return img


@pytest.fixture
def image_bytes():
    """Factory: image_bytes(seed, size, fmt) -> encoded image."""

    def factory(seed: int = 0, size: int = 256, fmt: str = "PNG") -> bytes:
        # Draw once at a fixed base size, then resize. Drawing directly at `size`
        # would place shapes at different relative positions and produce a
        # different picture, not a resized copy of the same one.
        img = make_product_image(size=512, seed=seed)
        if size != 512:
            img = img.resize((size, size), Image.Resampling.LANCZOS)
        return _png(img, fmt)

    return factory

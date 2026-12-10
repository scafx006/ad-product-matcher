"""Image fingerprinting and matching.

Uses a difference hash (dHash): resize to 9x8 grayscale, compare each pixel
with its right neighbour, pack the 64 results into a hex string. Visually
similar images (resized, recompressed, slightly recoloured) produce hashes
with a small Hamming distance.
"""

from __future__ import annotations

import io
from dataclasses import dataclass

from PIL import Image

HASH_BITS = 64
DEFAULT_THRESHOLD = 0.85


def dhash(image_bytes: bytes) -> str:
    """Return a 64-bit difference hash as a 16-char hex string."""
    with Image.open(io.BytesIO(image_bytes)) as img:
        small = img.convert("L").resize((9, 8), Image.Resampling.LANCZOS)
        pixels = small.tobytes()  # mode L: one byte per pixel

    bits = 0
    for row in range(8):
        for col in range(8):
            left = pixels[row * 9 + col]
            right = pixels[row * 9 + col + 1]
            bits = (bits << 1) | (1 if left > right else 0)
    return f"{bits:016x}"


def similarity(hash_a: str, hash_b: str) -> float:
    """Similarity in [0, 1]. 1.0 means identical hashes."""
    distance = bin(int(hash_a, 16) ^ int(hash_b, 16)).count("1")
    return 1 - distance / HASH_BITS


@dataclass(frozen=True)
class Candidate:
    product_id: int
    score: float


def best_match(
    target_hash: str,
    products: list[tuple[int, str]],
    threshold: float = DEFAULT_THRESHOLD,
) -> Candidate | None:
    """Return the highest-scoring product at or above the threshold, or None.

    `products` is a list of (product_id, image_hash) pairs.
    """
    best: Candidate | None = None
    for product_id, image_hash in products:
        score = similarity(target_hash, image_hash)
        if score >= threshold and (best is None or score > best.score):
            best = Candidate(product_id=product_id, score=round(score, 4))
    return best

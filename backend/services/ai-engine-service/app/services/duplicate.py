"""§7 duplicate detection — perceptual hash + pgvector embedding similarity
against existing issue_media rows, the 'existing check' the gate workflow
already assumes is in ai-engine-service."""

import io

import numpy as np
from PIL import Image

PHASH_SIZE = 16
EMBEDDING_DIM = 128


def compute_phash(image_bytes: bytes) -> str:
    image = Image.open(io.BytesIO(image_bytes)).convert("L").resize((PHASH_SIZE, PHASH_SIZE))
    pixels = np.asarray(image, dtype=np.float32)
    avg = pixels.mean()
    bits = (pixels > avg).flatten()
    return "".join("1" if b else "0" for b in bits)


def compute_embedding(image_bytes: bytes) -> list[float]:
    """Placeholder embedding — a deterministic downsampled grayscale vector,
    standing in for the real MobileNetV3 penultimate-layer output until a
    trained model is wired in via classifier.py. The pgvector column/index
    (§4.2) don't change either way; only what fills them does."""
    image = Image.open(io.BytesIO(image_bytes)).convert("L").resize((16, 8))  # 16*8 = 128
    arr = np.asarray(image, dtype=np.float32).flatten() / 255.0
    return arr.tolist()

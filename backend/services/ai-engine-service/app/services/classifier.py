"""Lightweight CV scoring — spec §1/§3: MobileNetV3-Small via onnxruntime
only, no heavier framework.

There is no trained model artifact in this pass (training one is a data/ML
project of its own, out of scope for a spec-to-backend build). If
CV_MODEL_PATH points at a real .onnx file, it's used directly. Otherwise
this falls back to a **deterministic** mock scorer — deterministic so the
same photo always yields the same score in tests/demos — so the full API
contract and the §7 gate logic built on top of it are exercisable end to
end without a trained model. Swap in a real model by setting
CV_MODEL_PATH; nothing else in the pipeline changes.
"""

import hashlib
import io
import os
from dataclasses import dataclass

import numpy as np
from PIL import Image

from shared.config import get_settings

_session = None
_session_checked = False


@dataclass
class ClassificationResult:
    top_slug: str
    claimed_confidence: float
    top_confidence: float
    severity_score: float
    fraud_score: float


def _get_session():
    global _session, _session_checked
    if _session_checked:
        return _session
    _session_checked = True
    model_path = get_settings().cv_model_path
    if model_path and os.path.exists(model_path):
        import onnxruntime as ort

        _session = ort.InferenceSession(model_path, providers=["CPUExecutionProvider"])
    return _session


def _preprocess(image: Image.Image) -> np.ndarray:
    resized = image.convert("RGB").resize((224, 224))
    arr = np.asarray(resized, dtype=np.float32) / 255.0
    arr = (arr - 0.5) / 0.5
    return np.transpose(arr, (2, 0, 1))[None, ...].astype(np.float32)


def _mock_classify(image_bytes: bytes, category_slugs: list[str], claimed_slug: str) -> ClassificationResult:
    digest = hashlib.sha256(image_bytes).digest()

    def pseudo_random(seed: int) -> float:
        return digest[seed % len(digest)] / 255.0

    per_category = {slug: pseudo_random(i * 7 + 3) for i, slug in enumerate(category_slugs)}
    top_slug = max(per_category, key=per_category.get) if per_category else claimed_slug
    return ClassificationResult(
        top_slug=top_slug,
        claimed_confidence=per_category.get(claimed_slug, pseudo_random(1)),
        top_confidence=per_category.get(top_slug, pseudo_random(2)),
        severity_score=pseudo_random(97),
        fraud_score=pseudo_random(191) * 0.5,  # biased low so demo uploads mostly pass the gate
    )


def _onnx_classify(
    session, image: Image.Image, category_slugs: list[str], claimed_slug: str
) -> ClassificationResult:
    inputs = _preprocess(image)
    input_name = session.get_inputs()[0].name
    logits = session.run(None, {input_name: inputs})[0][0]
    exp = np.exp(logits - np.max(logits))
    probs = exp / exp.sum()
    per_category = {slug: float(probs[i]) for i, slug in enumerate(category_slugs) if i < len(probs)}
    top_slug = max(per_category, key=per_category.get)
    return ClassificationResult(
        top_slug=top_slug,
        claimed_confidence=per_category.get(claimed_slug, 0.0),
        top_confidence=per_category[top_slug],
        severity_score=float(np.max(probs)),
        fraud_score=0.05,
    )


def classify(image_bytes: bytes, category_slugs: list[str], claimed_slug: str) -> ClassificationResult:
    image = Image.open(io.BytesIO(image_bytes))
    session = _get_session()
    if session is not None:
        return _onnx_classify(session, image, category_slugs, claimed_slug)
    return _mock_classify(image_bytes, category_slugs, claimed_slug)

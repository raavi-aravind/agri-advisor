"""
Plant / leaf identification.

Three modes, in priority order:

1. GOOGLE_API_KEY set in .env -> calls the Gemini vision model (Google AI
   Studio / Google Cloud Generative Language API) with the leaf photo and a
   structured prompt, returning a real species guess with the model's own
   confidence estimate.
2. PLANTNET_API_KEY set in .env -> calls the free Pl@ntNet identification API
   (https://plantnet.org), a citizen-science plant ID service.
3. Neither set -> falls back to a leaf-shape heuristic that buckets the leaf
   into a broad structural family (broadleaf / narrow blade / compound-serrated)
   based on aspect ratio and edge density. This is NOT a species guess — it's
   labeled honestly as an approximate leaf-type.
"""

import os
import io
import json
import base64
import time
import requests
import numpy as np
from PIL import Image, ImageFilter

PLANTNET_API_KEY = os.environ.get("PLANTNET_API_KEY", "").strip()
PLANTNET_PROJECT = os.environ.get("PLANTNET_PROJECT", "all").strip()
PLANTNET_URL = f"https://my-api.plantnet.org/v2/identify/{PLANTNET_PROJECT}"

GOOGLE_API_KEY = os.environ.get("GOOGLE_API_KEY", "").strip()
# "gemini-flash-latest" tracks Google's current recommended fast model instead of
# pinning to a specific dated snapshot that Google can retire (a stale pinned name
# is a common cause of a 404 "model not found" that looks like an auth failure).
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-flash-latest").strip()
GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"

GEMINI_MAX_RETRIES = 2
GEMINI_TIMEOUT = 25

LEAF_TYPE_INFO = {
    "broadleaf": {
        "label": "Broadleaf",
        "icon": "🍃",
        "note": "Wide, rounded-to-oval leaf outline — typical of many vegetable and row crops "
                "(e.g. tomato, cotton, bean, cucurbits).",
    },
    "narrow_blade": {
        "label": "Narrow / blade-shaped",
        "icon": "🌾",
        "note": "Long, slender leaf with a high length-to-width ratio — typical of cereals and "
                "grasses (e.g. rice, wheat, sugarcane, maize).",
    },
    "compound_serrated": {
        "label": "Compound / serrated-edge",
        "icon": "🍀",
        "note": "High edge complexity detected — consistent with toothed or lobed margins, or a "
                "compound leaflet structure (e.g. neem, rose family, legumes).",
    },
    "other": {
        "label": "Other / mixed shape",
        "icon": "🌿",
        "note": "Leaf shape didn't cleanly match a standard bucket.",
    },
}


def _detect_leaf_shape(img: Image.Image) -> tuple[str, float]:
    """Cheap structural leaf-shape classifier, shared across all ID modes.
    Returns (leaf_type_key, confidence) — this is shape only, never a species guess."""
    gray = img.convert("L").resize((256, 256))
    arr = np.array(gray).astype(float)

    # crude foreground mask: anything meaningfully different from a flat background
    edges = np.array(gray.filter(ImageFilter.FIND_EDGES)).astype(float)
    edge_density = float((edges > 40).sum()) / edges.size

    # bounding box of "non-background" pixels via local variance as a cheap foreground proxy
    grad_x = np.abs(np.diff(arr, axis=1))
    grad_y = np.abs(np.diff(arr, axis=0))
    mask = np.zeros_like(arr, dtype=bool)
    mask[:, :-1] |= grad_x > 8
    mask[:-1, :] |= grad_y > 8

    ys, xs = np.where(mask)
    if len(xs) > 50:
        w = xs.max() - xs.min() + 1
        h = ys.max() - ys.min() + 1
        aspect_ratio = max(w, h) / max(1, min(w, h))
    else:
        aspect_ratio = 1.0

    if edge_density > 0.16:
        return "compound_serrated", min(0.7, 0.4 + edge_density)
    if aspect_ratio > 2.3:
        return "narrow_blade", min(0.7, 0.35 + (aspect_ratio - 2.3) * 0.1)
    return "broadleaf", 0.55


def _leaf_type_payload(key: str, confidence: float) -> dict:
    info = LEAF_TYPE_INFO.get(key, LEAF_TYPE_INFO["other"])
    return {
        "key": key,
        "label": info["label"],
        "icon": info["icon"],
        "note": info["note"],
        "confidence": round(float(confidence), 2),
    }


def _heuristic_identify(img: Image.Image) -> dict:
    key, confidence = _detect_leaf_shape(img)
    info = LEAF_TYPE_INFO[key]
    return {
        "mode": "heuristic",
        "identified": False,  # no species-level ID engine configured — never dress up the
                               # shape bucket as if it were a plant name
        "name": None,
        "scientific_name": None,
        "confidence": None,
        "note": "No species-ID engine configured, so only the leaf's structural shape is shown "
                "below. Add a free Pl@ntNet or Gemini API key (see .env.example) for real "
                "species identification.",
        "leaf_type": _leaf_type_payload(key, confidence),
    }


def _plantnet_identify(img: Image.Image) -> dict:
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    buf.seek(0)

    resp = requests.post(
        PLANTNET_URL,
        params={"api-key": PLANTNET_API_KEY},
        files={"images": ("leaf.jpg", buf, "image/jpeg")},
        data={"organs": "leaf"},
        timeout=30,
    )
    resp.raise_for_status()
    data = resp.json()
    results = data.get("results") or []
    if not results:
        raise ValueError("Pl@ntNet returned no matches")

    top = results[0]
    species = top.get("species", {})
    common_names = species.get("commonNames") or []
    sci_name = species.get("scientificNameWithoutAuthor", "Unknown species")
    score = top.get("score", 0)

    # Pl@ntNet doesn't report leaf shape directly, so derive it locally.
    shape_key, shape_conf = _detect_leaf_shape(img)

    return {
        "mode": "plantnet",
        "identified": True,
        "name": common_names[0] if common_names else sci_name,
        "scientific_name": sci_name,
        "confidence": round(float(score), 2),
        "note": f"Matched via Pl@ntNet against {len(results)} candidate species.",
        "leaf_type": _leaf_type_payload(shape_key, shape_conf),
    }


def _gemini_identify(img: Image.Image) -> dict:
    # downscale for speed/cost: leaf detail is fully legible well under 1024px,
    # and every extra pixel is extra latency + tokens for no accuracy gain
    # (EXIF rotation is already normalized upstream in app.py before this is called)
    send_img = img.copy()
    send_img.thumbnail((1024, 1024), Image.LANCZOS)

    buf = io.BytesIO()
    send_img.save(buf, format="JPEG", quality=90)
    b64_data = base64.b64encode(buf.getvalue()).decode("ascii")

    prompt = (
        "You are a botanist identifying a plant from a leaf photo. Look at the image and "
        "respond with ONLY a raw JSON object (no markdown fences, no extra text) in exactly "
        "this shape: "
        '{"common_name": "...", "scientific_name": "...", "confidence": 0.0, "note": "...", '
        '"leaf_type": "broadleaf|narrow_blade|compound_serrated|other", "leaf_type_confidence": 0.0}. '
        "confidence is your own estimate between 0 and 1 of how sure you are of the species. "
        "note is one short sentence (under 20 words) on distinguishing features you used. "
        "leaf_type classifies the LEAF SHAPE ONLY (independent of species): "
        "\"broadleaf\" = wide rounded/oval blade, \"narrow_blade\" = long slender grass/cereal-like blade, "
        "\"compound_serrated\" = toothed/lobed margin or compound leaflet structure, \"other\" if none fit. "
        "leaf_type_confidence is 0-1 for that shape call. "
        "If you cannot identify the plant, set common_name to \"Unknown\" and confidence to 0.2."
    )

    last_err = None
    for attempt in range(GEMINI_MAX_RETRIES + 1):
        try:
            resp = requests.post(
                GEMINI_URL,
                headers={
                    "Content-Type": "application/json",
                    "X-goog-api-key": GOOGLE_API_KEY,
                },
                json={
                    "contents": [{
                        "parts": [
                            {"text": prompt},
                            {"inline_data": {"mime_type": "image/jpeg", "data": b64_data}},
                        ]
                    }],
                    "generationConfig": {"temperature": 0.2},  # low temp: consistent, less hallucination-prone
                },
                timeout=GEMINI_TIMEOUT,
            )
            if resp.status_code in (401, 403):
                # auth errors won't fix themselves on retry — fail fast
                resp.raise_for_status()
            resp.raise_for_status()
            data = resp.json()
            break
        except requests.exceptions.RequestException as e:
            last_err = e
            if attempt < GEMINI_MAX_RETRIES:
                time.sleep(0.6 * (attempt + 1))  # small backoff
                continue
            raise
    else:
        raise last_err  # pragma: no cover

    text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
    # strip accidental markdown fences if the model adds them anyway
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
        text = text.strip()

    parsed = json.loads(text)

    leaf_key = parsed.get("leaf_type") or "other"
    if leaf_key not in LEAF_TYPE_INFO:
        leaf_key = "other"
    leaf_conf = parsed.get("leaf_type_confidence", 0.6)
    try:
        leaf_conf = float(leaf_conf)
    except (TypeError, ValueError):
        leaf_conf = 0.6

    common_name = parsed.get("common_name") or "Unknown"
    return {
        "mode": "gemini",
        "identified": common_name.strip().lower() != "unknown",
        "name": common_name,
        "scientific_name": parsed.get("scientific_name") or None,
        "confidence": round(float(parsed.get("confidence", 0.5)), 2),
        "note": parsed.get("note", "Identified via Gemini vision model."),
        "leaf_type": _leaf_type_payload(leaf_key, leaf_conf),
    }


def identify_plant(img: Image.Image) -> dict:
    if GOOGLE_API_KEY:
        try:
            return _gemini_identify(img)
        except Exception as e:
            fallback = _heuristic_identify(img)
            fallback["note"] += f" (Gemini lookup failed: {e})"
            return fallback
    if PLANTNET_API_KEY:
        try:
            return _plantnet_identify(img)
        except Exception as e:
            fallback = _heuristic_identify(img)
            fallback["note"] += f" (Pl@ntNet lookup failed: {e})"
            return fallback
    return _heuristic_identify(img)

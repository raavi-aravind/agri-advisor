"""
Leaf diagnosis engine.

Two modes, chosen automatically:

1. HF_API_TOKEN set in .env  -> calls a real Hugging Face image-classification
   model (any plant-disease model works; set HF_MODEL_ID to pick one).
2. No token set              -> falls back to a built-in color/texture
   heuristic so the app is fully functional with zero setup.

The heuristic is deliberately transparent (not a black box): it measures
green/yellow/brown/necrotic pixel ratios and spot patterning in HSV space,
which mirrors the visual cues an agronomist scans for at a glance. It's a
demo-grade stand-in for a trained CNN, not a substitute for one — the HF
hook is there so you can drop in a real model in ~2 lines of config.
"""

import os
import io
import requests
import numpy as np
from PIL import Image

HF_API_TOKEN = os.environ.get("HF_API_TOKEN", "").strip()
HF_MODEL_ID = os.environ.get("HF_MODEL_ID", "linkanjarad/mobilenet_v2_1.0_224-plant-disease-identification").strip()

# Human-readable guidance keyed by broad diagnosis category.
GUIDANCE = {
    "healthy": {
        "label": "Healthy foliage",
        "summary": "No significant disease signs detected. Leaf shows normal green pigmentation.",
        "treatment": "No treatment needed. Continue routine monitoring and balanced fertilization.",
        "urgency": "low",
    },
    "fungal_leaf_spot": {
        "label": "Likely fungal leaf spot",
        "summary": "Scattered brown/dark lesions consistent with a fungal leaf-spot infection (e.g. Cercospora, Alternaria).",
        "treatment": "Remove and destroy heavily infected leaves. Apply a copper-based or mancozeb fungicide "
                      "per label rate, spraying in the early morning or evening. Improve airflow between plants.",
        "urgency": "medium",
    },
    "blight": {
        "label": "Possible blight (advanced fungal/bacterial spread)",
        "summary": "Large, merging necrotic patches detected — a pattern typical of early or late blight.",
        "treatment": "Isolate/remove severely affected plants to slow spread. Apply a protectant fungicide "
                      "(e.g. copper oxychloride) promptly, and avoid overhead irrigation that keeps foliage wet.",
        "urgency": "high",
    },
    "nutrient_deficiency": {
        "label": "Likely nutrient deficiency (chlorosis)",
        "summary": "Uniform yellowing with minimal spotting — typically nitrogen, iron, or magnesium deficiency rather than disease.",
        "treatment": "Apply a balanced nitrogen-rich fertilizer or foliar micronutrient spray. Confirm with a soil "
                      "test if yellowing persists after feeding.",
        "urgency": "medium",
    },
}


def _heuristic_diagnose(img: Image.Image) -> dict:
    """Analyze pixel color distribution in HSV space to classify leaf condition."""
    img_small = img.resize((256, 256))
    hsv = np.array(img_small.convert("HSV")).astype(float)
    h, s, v = hsv[..., 0] / 255 * 360, hsv[..., 1] / 255, hsv[..., 2] / 255

    # masks tuned for typical leaf-photo hue ranges
    green_mask = (h >= 70) & (h <= 170) & (s > 0.15) & (v > 0.15)
    yellow_mask = (h >= 35) & (h < 70) & (s > 0.2) & (v > 0.25)
    brown_mask = (h >= 10) & (h < 40) & (s > 0.25) & (v < 0.6)
    dark_necrotic_mask = (v < 0.22) & (s > 0.12)

    # Isolate "plant-colored" pixels (leaf) from background (pavement, sky,
    # hands, table, etc). Percentages below are computed relative to THIS
    # region, not the whole frame — otherwise a photo with lots of background
    # dilutes the disease signal and everything looks falsely "healthy".
    leaf_mask = green_mask | yellow_mask | brown_mask | dark_necrotic_mask
    leaf_total = leaf_mask.sum()

    # Fallback: if almost nothing looks plant-like (e.g. a blank or busy
    # photo), don't silently mislabel as healthy — measure against the whole
    # frame instead so at least the numbers are honest, and flag low confidence.
    low_leaf_coverage = leaf_total < 0.03 * h.size
    denom = h.size if low_leaf_coverage else leaf_total

    green_pct = green_mask.sum() / denom
    yellow_pct = yellow_mask.sum() / denom
    brown_pct = brown_mask.sum() / denom
    necrotic_pct = dark_necrotic_mask.sum() / denom

    spot_pct = brown_pct + necrotic_pct

    # classification rules, ordered by severity
    if spot_pct > 0.45:
        category = "blight"
        confidence = min(0.95, 0.55 + spot_pct * 0.5)
    elif spot_pct > 0.15:
        category = "fungal_leaf_spot"
        confidence = min(0.9, 0.5 + spot_pct)
    elif yellow_pct > 0.35:
        category = "nutrient_deficiency"
        confidence = min(0.88, 0.5 + yellow_pct * 0.6)
    else:
        category = "healthy"
        confidence = min(0.92, 0.55 + green_pct * 0.5)

    if low_leaf_coverage:
        confidence = min(confidence, 0.5)

    info = GUIDANCE[category]
    return {
        "category": category,
        "confidence": round(float(confidence), 2),
        "label": info["label"],
        "summary": info["summary"],
        "treatment": info["treatment"],
        "urgency": info["urgency"],
        "signals": {
            "green_pct": round(float(green_pct), 3),
            "yellow_pct": round(float(yellow_pct), 3),
            "brown_pct": round(float(brown_pct), 3),
            "necrotic_pct": round(float(necrotic_pct), 3),
        },
        "engine": "heuristic-v1",
    }


def _map_hf_label_to_category(label: str) -> str:
    l = label.lower()
    if "healthy" in l:
        return "healthy"
    if "blight" in l:
        return "blight"
    if any(k in l for k in ["deficien", "chlorosis", "nutrient"]):
        return "nutrient_deficiency"
    return "fungal_leaf_spot"


def _hf_diagnose(img: Image.Image) -> dict:
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    resp = requests.post(
        f"https://api-inference.huggingface.co/models/{HF_MODEL_ID}",
        headers={"Authorization": f"Bearer {HF_API_TOKEN}"},
        data=buf.getvalue(),
        timeout=30,
    )
    resp.raise_for_status()
    results = resp.json()
    if not isinstance(results, list) or not results:
        raise ValueError("Unexpected model response")

    top = max(results, key=lambda r: r.get("score", 0))
    raw_label = top.get("label", "unknown")
    category = _map_hf_label_to_category(raw_label)
    info = GUIDANCE.get(category, GUIDANCE["fungal_leaf_spot"])

    return {
        "category": category,
        "confidence": round(float(top.get("score", 0.5)), 2),
        "label": f"{info['label']} ({raw_label})",
        "summary": info["summary"],
        "treatment": info["treatment"],
        "urgency": info["urgency"],
        "signals": {"raw_model_label": raw_label, "all_scores": results[:5]},
        "engine": f"huggingface:{HF_MODEL_ID}",
    }


def diagnose_leaf(img: Image.Image) -> dict:
    if HF_API_TOKEN:
        try:
            return _hf_diagnose(img)
        except Exception as e:
            fallback = _heuristic_diagnose(img)
            fallback["engine"] = f"heuristic-v1 (HF call failed: {e})"
            return fallback
    return _heuristic_diagnose(img)

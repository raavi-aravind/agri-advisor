"""
AgriBridge — Field-to-Advisory Webapp
=====================================
Turns a leaf photo + location into an actionable crop advisory:
  1. Diagnose the leaf (built-in image-analysis heuristic, or a real
     Hugging Face plant-disease model if you provide a free API token)
  2. Pull a live 5-day weather forecast for the farmer's location
     (Open-Meteo — free, no API key required)
  3. Fuse both into a plain-language advisory: what's wrong, how to
     treat it, and the next safe window to act (avoiding rain/wind)

Run:  python app.py   ->  http://localhost:5000
"""

import os
import io
import base64
from datetime import datetime, timedelta

import requests
from flask import Flask, render_template, request, jsonify
from PIL import Image, ImageOps
from dotenv import load_dotenv

from disease_model import diagnose_leaf
from plant_id import identify_plant
from weather import geocode_location, get_forecast
from advisory import build_advisory

load_dotenv()

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024  # 8MB upload cap


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/identify-leaf", methods=["POST"])
def identify_leaf():
    """
    Lightweight preview endpoint: identify the plant/leaf type from just the
    photo, with no location/weather round trip. Lets the UI show 'what type
    of leaf is this' the moment a photo is chosen, before the farmer has
    even filled in a location or hit submit.
    """
    if "image" not in request.files:
        return jsonify({"error": "No image uploaded"}), 400

    image_file = request.files["image"]
    try:
        img = Image.open(image_file.stream).convert("RGB")
        img = ImageOps.exif_transpose(img)
    except Exception:
        return jsonify({"error": "Could not read image file"}), 400

    plant_id = identify_plant(img)
    return jsonify({"plant_id": plant_id})


@app.route("/api/analyze", methods=["POST"])
def analyze():
    """
    Accepts multipart/form-data:
      image      -> the leaf photo (required)
      lat, lon   -> coordinates (optional if `place` given)
      place      -> free-text location, e.g. "Guntur, Andhra Pradesh" (optional)
    Returns a single JSON payload the frontend renders into the advisory card.
    """
    if "image" not in request.files:
        return jsonify({"error": "No image uploaded"}), 400

    image_file = request.files["image"]
    try:
        img = Image.open(image_file.stream).convert("RGB")
        # fix phone-camera EXIF rotation once, here, so diagnosis, plant ID,
        # and the thumbnail all see the photo right-side-up
        img = ImageOps.exif_transpose(img)
    except Exception:
        return jsonify({"error": "Could not read image file"}), 400

    # --- resolve location ---
    lat = request.form.get("lat")
    lon = request.form.get("lon")
    place = request.form.get("place", "").strip()
    resolved_name = place or None

    if (not lat or not lon) and place:
        geo = geocode_location(place)
        if geo is None:
            return jsonify({"error": f"Couldn't find location '{place}'"}), 400
        lat, lon, resolved_name = geo["lat"], geo["lon"], geo["name"]

    if not lat or not lon:
        return jsonify({"error": "No location provided"}), 400

    lat, lon = float(lat), float(lon)

    # --- run diagnosis ---
    diagnosis = diagnose_leaf(img)

    # --- identify the plant/leaf type ---
    plant_id = identify_plant(img)

    # --- fetch weather ---
    try:
        forecast = get_forecast(lat, lon)
    except Exception as e:
        return jsonify({"error": f"Weather lookup failed: {e}"}), 502

    # --- fuse into advisory ---
    advisory = build_advisory(diagnosis, forecast)

    # small preview thumbnail sent back so the UI can show what was analyzed
    buf = io.BytesIO()
    img.copy().thumbnail((320, 320))
    img.save(buf, format="JPEG", quality=80)
    thumb_b64 = base64.b64encode(buf.getvalue()).decode("ascii")

    return jsonify({
        "location": {"name": resolved_name or f"{lat:.3f}, {lon:.3f}", "lat": lat, "lon": lon},
        "diagnosis": diagnosis,
        "plant_id": plant_id,
        "forecast": forecast,
        "advisory": advisory,
        "thumbnail": f"data:image/jpeg;base64,{thumb_b64}",
        "generated_at": datetime.utcnow().isoformat() + "Z",
    })


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)

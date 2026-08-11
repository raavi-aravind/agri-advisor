# 🌾 AgriBridge

**A real-time bridge between raw field conditions and expert agronomic guidance.**

Built for the *Agriculture & Climate Resilience* track — PromptWars × InnovX Hackathon.

Upload a photo of a leaf and your location. AgriBridge tells you:
1. **What plant it is** (species identification, with a live confidence score)
2. **What's wrong** with the crop (or that it's healthy)
3. **How to treat it** (concrete, actionable steps)
4. **When it's safe to act**, based on a live 5-day weather forecast (avoiding rain/wind that wastes treatment)

---

## Quick start

```bash
# 1. Create a virtual environment (recommended)
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the app
python app.py
```

Open **http://localhost:5000** in your browser. That's it — no API keys required to run it.

---

## How it works

```
 leaf photo ──┐
              ├──▶  diagnosis engine  ──┐
 location ────┘                         ├──▶  advisory fusion ──▶  action plan
                    weather forecast ───┘
```

| Component | File | What it does |
|---|---|---|
| Web server & routing | `app.py` | Flask app, single `/api/analyze` endpoint |
| Diagnosis engine | `disease_model.py` | Classifies the leaf photo — see below |
| Plant identification | `plant_id.py` | Identifies the plant/leaf — see below |
| Weather + geocoding | `weather.py` | Open-Meteo (free, no key) — resolves place name → coordinates, pulls 5-day forecast |
| Advisory fusion | `advisory.py` | Combines diagnosis + forecast into "what to do and when" |
| Frontend | `templates/index.html`, `static/` | Upload UI, GPS/location input, results dashboard |

### Diagnosis engine — two modes

The app works **out of the box with zero setup**, using a built-in heuristic:
it analyzes the leaf photo in HSV color space, measuring the proportion of
healthy green vs. yellowing vs. brown/necrotic spotting, and classifies the
leaf as healthy, fungal leaf spot, blight, or nutrient deficiency. This mirrors
the visual cues an agronomist scans for, and it's fully transparent (the raw
signal readout is shown in the UI under "Diagnostic signal readout").

**Want a trained CNN instead?** Copy `.env.example` to `.env`, add a free
[Hugging Face](https://huggingface.co/settings/tokens) API token, and the app
will automatically route image analysis through a real plant-disease
classification model instead of the heuristic — no code changes needed.

### Plant identification — three modes

**Best option:** set `GOOGLE_API_KEY` in `.env` (a Gemini API key from
[Google AI Studio](https://aistudio.google.com/apikey) or Google Cloud with the
Generative Language API enabled) and the app sends the leaf photo to Gemini's
vision model with a structured prompt, returning a real species name,
scientific name, and the model's own confidence estimate.

**Alternative:** set `PLANTNET_API_KEY` (free, from [my.plantnet.org](https://my.plantnet.org/))
to use the [Pl@ntNet](https://plantnet.org) citizen-science identification API instead.

**Out of the box (no key):** a shape heuristic buckets the leaf into a broad
structural family (broadleaf / narrow blade / compound-serrated) based on
aspect ratio and edge complexity — labeled honestly as approximate, not a
species guess.

### Weather & safe-action window

Uses [Open-Meteo](https://open-meteo.com) (free, no API key, no rate-limit
headaches during a demo). For each of the next 5 days we check:
- rain probability ≤ 40%
- max wind ≤ 20 km/h
- no significant rainfall that day

The first day meeting all three is flagged as the next safe treatment window,
so a farmer never sprays right before rain washes it away or wind blows it off-target.

---

## Demo tips (for the hackathon)

- Use a real photo of a spotted/yellowing leaf for the most interesting result — a
  healthy green leaf photo will correctly show "no treatment needed."
- Click **"Use GPS"** for instant location, or type a city/village name — both are geocoded live.
- Expand **"Diagnostic signal readout"** in the results panel to show judges the
  underlying pixel-level reasoning — it's a good talking point on explainability.
- To show the "real AI model" path, set up a free Hugging Face token before your
  demo slot (see `.env.example`).

## Extending this further

- Swap the heuristic for a fine-tuned model on a labeled crop-disease dataset (e.g. PlantVillage).
- Add SMS/WhatsApp delivery (e.g. Twilio) so advisories reach farmers without smartphones.
- Add multi-language output (Telugu, Hindi, etc.) for regional accessibility.
- Persist history per farmer/field to track disease trends over a season.

---

*No proprietary APIs or paid services required. Weather data via Open-Meteo (CC-BY 4.0).*

"""
Location + weather lookups via Open-Meteo (free, no API key required).
Docs: https://open-meteo.com/
"""

import requests

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

# Open-Meteo WMO weather codes -> short human label
WEATHER_CODE_LABELS = {
    0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 48: "Depositing rime fog",
    51: "Light drizzle", 53: "Drizzle", 55: "Dense drizzle",
    61: "Slight rain", 63: "Rain", 65: "Heavy rain",
    71: "Slight snow", 73: "Snow", 75: "Heavy snow",
    80: "Slight rain showers", 81: "Rain showers", 82: "Violent rain showers",
    95: "Thunderstorm", 96: "Thunderstorm w/ hail", 99: "Severe thunderstorm w/ hail",
}


def geocode_location(place: str):
    """Resolve a free-text place name to coordinates."""
    resp = requests.get(GEOCODE_URL, params={"name": place, "count": 1}, timeout=15)
    resp.raise_for_status()
    data = resp.json()
    results = data.get("results")
    if not results:
        return None
    top = results[0]
    return {
        "lat": top["latitude"],
        "lon": top["longitude"],
        "name": f"{top.get('name')}, {top.get('admin1', '')} {top.get('country', '')}".strip(),
    }


def get_forecast(lat: float, lon: float, days: int = 5) -> list:
    """Return a list of daily forecast dicts for the next `days` days."""
    resp = requests.get(FORECAST_URL, params={
        "latitude": lat,
        "longitude": lon,
        "daily": ",".join([
            "precipitation_probability_max",
            "precipitation_sum",
            "windspeed_10m_max",
            "temperature_2m_max",
            "temperature_2m_min",
            "weathercode",
        ]),
        "forecast_days": days,
        "timezone": "auto",
    }, timeout=15)
    resp.raise_for_status()
    data = resp.json()
    daily = data.get("daily", {})

    out = []
    dates = daily.get("time", [])
    for i, date in enumerate(dates):
        code = daily.get("weathercode", [None] * len(dates))[i]
        out.append({
            "date": date,
            "precip_probability": daily.get("precipitation_probability_max", [None])[i],
            "precip_mm": daily.get("precipitation_sum", [None])[i],
            "wind_kmh": daily.get("windspeed_10m_max", [None])[i],
            "temp_max": daily.get("temperature_2m_max", [None])[i],
            "temp_min": daily.get("temperature_2m_min", [None])[i],
            "condition": WEATHER_CODE_LABELS.get(code, "Unknown"),
        })
    return out

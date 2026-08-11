"""
Fuses a leaf diagnosis with a weather forecast into a concrete action plan:
which day is safe to spray/treat, and why.

Safety rule of thumb (standard agronomic practice):
  - avoid spraying if rain probability > 40% (gets washed off, wasted)
  - avoid spraying if wind > 20 km/h (drift risk)
  - avoid spraying if it's already raining that day (precip_mm > 2)
"""

RAIN_PROB_LIMIT = 40
WIND_LIMIT_KMH = 20
RAIN_MM_LIMIT = 2.0


def _is_safe_day(day: dict) -> bool:
    return (
        (day.get("precip_probability") or 0) <= RAIN_PROB_LIMIT
        and (day.get("wind_kmh") or 0) <= WIND_LIMIT_KMH
        and (day.get("precip_mm") or 0) <= RAIN_MM_LIMIT
    )


def build_advisory(diagnosis: dict, forecast: list) -> dict:
    days = []
    first_safe = None
    for day in forecast:
        safe = _is_safe_day(day)
        if safe and first_safe is None:
            first_safe = day["date"]
        days.append({**day, "safe_to_act": safe})

    category = diagnosis["category"]

    if category == "healthy":
        action_text = "No treatment window needed right now — crop looks healthy. Re-check in 5–7 days."
    elif first_safe is None:
        action_text = (
            "No fully calm, dry window in the next 5 days. If treatment can't wait, choose the "
            "lowest-wind, lowest-rain day below and apply in early morning before wind picks up."
        )
    elif first_safe == days[0]["date"]:
        action_text = "Conditions are safe today — go ahead and treat now."
    else:
        action_text = f"Hold off until {first_safe} — that's the next day with low rain and calm wind."

    return {
        "category": category,
        "urgency": diagnosis["urgency"],
        "recommended_action": action_text,
        "next_safe_date": first_safe,
        "days": days,
    }

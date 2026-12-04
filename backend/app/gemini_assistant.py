"""Optional Gemini API assistant for natural-language query parsing and route explanation.

If GEMINI_API_KEY is not set, all endpoints degrade gracefully without breaking the app.
"""

from __future__ import annotations

import json
import re

import httpx

from app.config import get_gemini_api_key, load_config
from app.models import JourneyOption, ParseQueryResponse


async def parse_natural_query(query: str) -> ParseQueryResponse:
    """Use Gemini (if configured) to extract from_text, to_text, departure_time, and preference."""
    api_key = get_gemini_api_key()
    if not api_key:
        # Lightweight deterministic regex fallback when no API key is configured
        m = re.search(r"from\s+(.+?)\s+to\s+(.+?)(?:\s+at\s+(\d{1,2}(?::\d{2})?\s*(?:am|pm)?))?$", query, re.I)
        pref = None
        ql = query.lower()
        if "cheap" in ql or "budget" in ql:
            pref = "cheapest"
        elif "fast" in ql or "quick" in ql:
            pref = "fastest"
        elif "balanc" in ql:
            pref = "balanced"
        if m:
            return ParseQueryResponse(
                from_text=m.group(1).strip(),
                to_text=m.group(2).strip(),
                departure_time=m.group(3).strip() if m.group(3) else None,
                preference=pref,
                raw_query=query,
            )
        return ParseQueryResponse(raw_query=query, preference=pref)

    model = load_config()["external_apis"]["gemini_model"]
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    prompt = (
        "Extract Pune travel intent from this sentence into strict JSON with keys: "
        'from_text (string or null), to_text (string or null), departure_time (HH:MM 24h string or null), '
        'preference ("cheapest" | "fastest" | "balanced" | null). '
        "Return ONLY valid JSON, no markdown.\n"
        f"Sentence: {query}"
    )

    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.post(
                url,
                json={"contents": [{"parts": [{"text": prompt}]}]},
            )
            if resp.status_code == 200:
                text = resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
                text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.S)
                parsed = json.loads(text)
                return ParseQueryResponse(
                    from_text=parsed.get("from_text"),
                    to_text=parsed.get("to_text"),
                    departure_time=parsed.get("departure_time"),
                    preference=parsed.get("preference"),
                    raw_query=query,
                )
    except Exception:
        pass

    return ParseQueryResponse(raw_query=query)


async def explain_journey(journey: JourneyOption, preference: str = "balanced") -> tuple[str, bool]:
    """Generate a concise plain-English explanation for the selected journey."""
    api_key = get_gemini_api_key()
    legs_desc = "; ".join(
        f"{l.mode.upper()} from {l.from_name} to {l.to_name} ({l.duration_min} min, ₹{int(l.fare_inr)})"
        for l in journey.legs
    )
    fallback_text = (
        f"This {preference} option ({journey.summary}) takes about {round(journey.total_time_min)} minutes "
        f"({journey.time_label}) and costs ₹{int(journey.total_fare_inr)} ({journey.fare_label}), "
        f"with {journey.transfers} transfer(s) and {round(journey.walking_distance_m)} m of walking."
    )
    if not api_key:
        return fallback_text, False

    model = load_config()["external_apis"]["gemini_model"]
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    prompt = (
        "Explain this Pune commute option in 2-3 clear, helpful sentences in English for a daily commuter. "
        "Mention cost, time, transfers, and whether fares/times are official, scheduled, or estimated. "
        "Do not invent any extra stops or prices.\n"
        f"Preference: {preference}\n"
        f"Total fare: INR {journey.total_fare_inr} ({journey.fare_label})\n"
        f"Total time: {journey.total_time_min} min ({journey.time_label})\n"
        f"Transfers: {journey.transfers}, Walking: {journey.walking_distance_m} m\n"
        f"Legs: {legs_desc}"
    )

    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.post(url, json={"contents": [{"parts": [{"text": prompt}]}]})
            if resp.status_code == 200:
                text = resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
                if text:
                    return text, True
    except Exception:
        pass

    return fallback_text, False

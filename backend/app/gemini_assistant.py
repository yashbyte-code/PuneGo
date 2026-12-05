"""Optional Gemini API assistant for natural-language query parsing and route explanation.

If GEMINI_API_KEY is not set, all endpoints degrade gracefully without breaking the app.
"""

from __future__ import annotations

import json
import re

import httpx

from app.config import get_gemini_api_key, load_config
from app.models import JourneyOption, ParseQueryResponse


def _normalize_time_24h(hour_str: str, min_str: str | None, ampm: str | None) -> str | None:
    try:
        h = int(hour_str)
        m = int(min_str) if min_str else 0
    except ValueError:
        return None
    if ampm:
        ap = ampm.lower()
        if ap == "pm" and h < 12:
            h += 12
        elif ap == "am" and h == 12:
            h = 0
    if 0 <= h <= 23 and 0 <= m <= 59:
        return f"{h:02d}:{m:02d}"
    return None


def _regex_parse_query(query: str) -> ParseQueryResponse:
    """Deterministic parser for queries like 'cheapest way from Hinjewadi to Swargate at 9 pm'."""
    ql = query.lower()
    pref = None
    if any(w in ql for w in ("cheap", "budget", "affordable", "lowest")):
        pref = "cheapest"
    elif any(w in ql for w in ("fast", "quick", "urgent", "earliest")):
        pref = "fastest"
    elif "balanc" in ql:
        pref = "balanced"

    cleaned = query.strip()
    dep_time: str | None = None

    # Extract time expression anywhere in the sentence
    time_re = re.compile(
        r"\b(?:at|by|around|@)?\s*(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b|\b(?:at|by|around|@)\s*(\d{1,2}):(\d{2})\b",
        re.I,
    )
    tm = time_re.search(cleaned)
    if tm:
        if tm.group(1):
            dep_time = _normalize_time_24h(tm.group(1), tm.group(2), tm.group(3))
        else:
            dep_time = _normalize_time_24h(tm.group(4), tm.group(5), None)
        cleaned = (cleaned[: tm.start()] + " " + cleaned[tm.end() :]).strip()

    # Strip leading intent words like "cheapest way", "find", "route", "go"
    cleaned = re.sub(
        r"^(?:(?:find|show|get|give|plan)\s+(?:me\s+)?|(?:the\s+)?(?:cheapest|fastest|balanced|best|quickest)\s+(?:way|route|option|bus|metro)?\s*)+",
        "",
        cleaned,
        flags=re.I,
    ).strip()

    # Match "from X to Y" or "X to Y"
    m = re.search(r"(?:^|\bfrom\s+)(.+?)\s+\bto\b\s+(.+?)(?:[,.!?]|$)", cleaned, re.I)
    if m:
        from_text = re.sub(r"^(?:from)\s+", "", m.group(1), flags=re.I).strip(" ,.-")
        to_text = m.group(2).strip(" ,.-")
        return ParseQueryResponse(
            from_text=from_text or None,
            to_text=to_text or None,
            departure_time=dep_time,
            preference=pref,
            raw_query=query,
        )

    return ParseQueryResponse(departure_time=dep_time, preference=pref, raw_query=query)


async def parse_natural_query(query: str) -> ParseQueryResponse:
    """Use Gemini (if configured) to extract from_text, to_text, departure_time, and preference."""
    api_key = get_gemini_api_key()
    if not api_key:
        return _regex_parse_query(query)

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

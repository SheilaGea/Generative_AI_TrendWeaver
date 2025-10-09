# src/analytics.py
import os
import re
import math
import requests
from typing import List, Dict, Tuple, Iterable, Optional
from dotenv import load_dotenv

GUARDIAN_ENDPOINT = "https://content.guardianapis.com/search"

def _get_guardian_key() -> str:
    load_dotenv()
    key = os.getenv("GUARDIAN_API_KEY", "").strip()
    if not key:
        raise RuntimeError("GUARDIAN_API_KEY missing in .env")
    return key

def _fetch_guardian_page(
    query: str,
    from_date: str,
    to_date: str,
    page: int,
    page_size: int = 50,
    section: str = "fashion",
) -> dict:
    """
    Fetch a single page of Guardian search results with body text included.
    Dates format: 'YYYY-MM-DD'
    """
    params = {
        "q": query or "",
        "section": section,
        "from-date": from_date,
        "to-date": to_date,
        "page": page,
        "page-size": page_size,
        "show-fields": "headline,bodyText",
        "api-key": _get_guardian_key(),
    }
    resp = requests.get(GUARDIAN_ENDPOINT, params=params, timeout=20)
    resp.raise_for_status()
    return resp.json()

def guardian_texts(
    query: str,
    from_date: str,
    to_date: str,
    max_articles: int = 120,
    section: str = "fashion",
) -> List[str]:
    """
    Pull up to `max_articles` fulltext bodies from the Guardian within dates.
    Returns a list of bodyText strings (some may be empty if article lacked body).
    """
    texts: List[str] = []
    page = 1
    page_size = 50  # Guardian max per page is 50

    while len(texts) < max_articles:
        data = _fetch_guardian_page(query, from_date, to_date, page, page_size, section)
        resp = data.get("response", {})
        results = resp.get("results", []) or []

        if not results:
            break

        for item in results:
            fields = item.get("fields", {}) or {}
            body = fields.get("bodyText", "") or ""
            if body:
                texts.append(body)
                if len(texts) >= max_articles:
                    break

        # stop if we've reached the last available page
        current_page = resp.get("currentPage", page)
        pages = resp.get("pages", page)
        if current_page >= pages:
            break
        page += 1

    return texts

def _tokenize(text: str) -> Iterable[str]:
    """
    Lowercase, simple tokenization that keeps words (letters+hyphens).
    """
    for m in re.finditer(r"[a-zA-Z]+(?:-[a-zA-Z]+)*", text.lower()):
        yield m.group(0)

def count_color_mentions(texts: List[str], colors: List[str]) -> Dict[str, int]:
    """
    Count case-insensitive, whole-word (or whole-phrase) mentions of each color in `colors`.
    Handles multi-word colors (e.g., 'dusty blue') and hyphenated forms (e.g., 'blue-green').

    Returns a dict: {color_label: count}
    """
    # Precompile regexes for each color phrase
    # Use word boundaries around each word to avoid partial matches (e.g., 'red' in 'redesign')
    patterns: Dict[str, re.Pattern] = {}
    for c in colors:
        c_norm = c.strip().lower()
        if not c_norm:
            continue
        # Build a pattern that matches the phrase across whitespace or hyphens between words
        # e.g., "dusty blue" -> r"\bdusty[-\s]+blue\b"
        words = re.findall(r"[a-zA-Z]+", c_norm)
        if not words:
            continue
        if len(words) == 1:
            pat = rf"\b{re.escape(words[0])}\b"
        else:
            joined = r"[-\s]+".join(re.escape(w) for w in words)
            pat = rf"\b{joined}\b"
        patterns[c] = re.compile(pat, flags=re.IGNORECASE)

    counts: Dict[str, int] = {c: 0 for c in patterns.keys()}

    for text in texts:
        if not text:
            continue
        lower = text.lower()
        for label, pat in patterns.items():
            # count non-overlapping matches
            matches = re.findall(pat, lower)
            counts[label] += len(matches)

    return counts

# Optional: small helper to pick top N colors
def top_colors(counts: Dict[str, int], n: int = 10) -> List[Tuple[str, int]]:
    return sorted(counts.items(), key=lambda kv: kv[1], reverse=True)[:n]


# ---- Timeseries: Guardian article counts over time ----
from datetime import datetime, timedelta, timezone, date

def _parse_guardian_date(s: str) -> date:
    """
    Guardian publishes ISO8601 like '2025-10-01T10:25:00Z'.
    Convert to a naive date (UTC).
    """
    if not s:
        return None
    s = s.replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(s)
    except Exception:
        # fallback: trim millis if present
        try:
            s2 = re.sub(r"\.\d+", "", s)
            dt = datetime.fromisoformat(s2)
        except Exception:
            return None
    if dt.tzinfo is None:
        return dt.date()
    return dt.astimezone(timezone.utc).date()

def guardian_timeseries(
    query: str,
    from_date: str,
    to_date: str,
    section: str = "fashion",
    bucket: str = "W",          # 'D' for daily, 'W' for weekly
    max_articles: int = 1000,   # safety cap
) -> list[tuple[date, int]]:
    """
    Return a list of (bucket_date, count) pairs sorted by date.
    - Pulls Guardian search results between from_date/to_date (YYYY-MM-DD).
    - Counts per day, then aggregates to weeks if bucket='W'.
    """
    # We’ll page through results similar to guardian_texts(), but we only need dates.
    texts_collected = 0
    page = 1
    page_size = 50
    counts_daily: dict[date, int] = {}

    while texts_collected < max_articles:
        data = _fetch_guardian_page(query, from_date, to_date, page, page_size, section)
        resp = data.get("response", {})
        results = resp.get("results", []) or []
        if not results:
            break

        for item in results:
            pub = item.get("webPublicationDate") or item.get("webPublicationDateTime")
            d = _parse_guardian_date(pub)
            if d:
                counts_daily[d] = counts_daily.get(d, 0) + 1
            texts_collected += 1
            if texts_collected >= max_articles:
                break

        curr = resp.get("currentPage", page)
        pages = resp.get("pages", page)
        if curr >= pages:
            break
        page += 1

    if not counts_daily:
        return []

    # Ensure continuous daily range (fill zeros) for nicer charts
    start = min(counts_daily.keys())
    end = max(counts_daily.keys())
    day = start
    while day <= end:
        counts_daily.setdefault(day, 0)
        day += timedelta(days=1)

    # Aggregate if weekly
    if bucket.upper() == "W":
        weekly: dict[date, int] = {}
        for d, c in counts_daily.items():
            # normalize to Monday of that ISO week
            monday = d - timedelta(days=d.weekday())
            weekly[monday] = weekly.get(monday, 0) + c
        return sorted(weekly.items(), key=lambda x: x[0])

    # Otherwise daily
    return sorted(counts_daily.items(), key=lambda x: x[0])

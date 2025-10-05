import os
import re
import requests
from typing import List, Dict, Optional
from dotenv import load_dotenv

# --- Color helpers ---
COLOR_MAP = {
    "white": "#FFFFFF", "black": "#000000", "beige": "#F5F5DC", "stone": "#D3CEC4",
    "cream": "#FFFDD0", "ivory": "#FFFFF0", "taupe": "#8B8589", "grey": "#808080",
    "gray": "#808080", "charcoal": "#4B4B4D", "navy": "#001F54", "blue": "#1E90FF",
    "light blue": "#ADD8E6", "sky": "#87CEEB", "denim": "#2A3F6D", "brown": "#8B4513",
    "tan": "#D2B48C", "camel": "#C19A6B", "khaki": "#C3B091", "olive": "#808000",
    "green": "#228B22", "sage": "#B2AC88", "pink": "#FFC0CB", "blush": "#E6A4B4",
    "red": "#C62828", "burgundy": "#800020", "maroon": "#800000", "orange": "#FF7F50",
    "rust": "#B7410E", "yellow": "#FFD700", "mustard": "#D6A300", "purple": "#6A0DAD",
}
def hex_to_rgb(h: str):
    h = h.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
def color_distance(hex1: str, hex2: str) -> float:
    r1,g1,b1 = hex_to_rgb(hex1); r2,g2,b2 = hex_to_rgb(hex2)
    return ((r1-r2)**2 + (g1-g2)**2 + (b1-b2)**2) ** 0.5

# Pexels accepts only these color names in the 'color' param:
PEXELS_ALLOWED_COLORS = {
    "white": "#FFFFFF", "black": "#000000", "gray": "#808080", "brown": "#8B4513",
    "red": "#FF0000", "orange": "#FFA500", "yellow": "#FFD700", "green": "#008000",
    "turquoise": "#40E0D0", "blue": "#0000FF", "violet": "#8F00FF", "pink": "#FFC0CB"
}

def nearest_pexels_color_name(hex_code: str | None) -> str | None:
    """
    Map a specific HEX (e.g., beige) to the closest Pexels-supported color
    name (white/black/gray/brown/red/orange/yellow/green/turquoise/blue/violet/pink).
    """
    if not hex_code:
        return None
    target = hex_code.upper()
    best_name, best_d = None, 1e9
    for name, hx in PEXELS_ALLOWED_COLORS.items():
        d = color_distance(target, hx)  # uses your existing helper
        if d < best_d:
            best_name, best_d = name, d
    return best_name


def search_best_image_by_color(query: str, preferred_hex: str | None, keywords: list[str] | None = None) -> dict | None:
    """
    Use Pexels color filter (coarse) + rank by:
      1) keyword hits in alt text
      2) closeness of avg_color to preferred_hex
      3) fallback: first result
    Returns {url, alt, photographer, photographer_url} or None.
    """
    load_dotenv()
    key = _load_key()
    headers = {"Authorization": key}

    # coarse color filter accepted by Pexels
    color_name = nearest_pexels_color_name(preferred_hex) if preferred_hex else None
    params = {"query": query, "per_page": 15}
    if color_name:
        params["color"] = color_name

    resp = requests.get(PEXELS_ENDPOINT, headers=headers, params=params, timeout=20)
    resp.raise_for_status()
    data = resp.json()
    photos = data.get("photos", [])
    if not photos:
        return None

    # helpers for color distance
    def _hex_to_rgb(h): 
        h = h.lstrip("#"); 
        return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
    def _dist(a, b):
        ra,ga,ba = _hex_to_rgb(a); rb,gb,bb = _hex_to_rgb(b)
        return ((ra-rb)**2 + (ga-gb)**2 + (ba-bb)**2) ** 0.5

    kw = [k.lower() for k in (keywords or []) if k]
    best, best_score = None, -1e9

    for p in photos:
        src = p.get("src", {})
        url = src.get("large") or src.get("medium") or src.get("original")
        if not url:
            continue

        alt = (p.get("alt") or "").lower()
        avg = (p.get("avg_color") or "").upper()

        # 1) keyword matches in alt/title
        kscore = sum(1 for k in kw if k in alt)

        # 2) color closeness (higher is better)
        cscore = 0.0
        if preferred_hex and avg.startswith("#") and len(avg) == 7:
            cscore = 500.0 - _dist(preferred_hex, avg)

        # total score: weight keywords strongly, then color
        score = (kscore * 100.0) + cscore

        if score > best_score:
            best_score = score
            best = {
                "url": url,
                "alt": p.get("alt") or query,
                "photographer": p.get("photographer") or "",
                "photographer_url": p.get("photographer_url") or "",
            }

    return best



PEXELS_ENDPOINT = "https://api.pexels.com/v1/search"

def _load_key() -> str:
    load_dotenv()
    key = os.getenv("PEXELS_API_KEY")
    if not key:
        raise RuntimeError("PEXELS_API_KEY missing in .env")
    return key

def _clean_item_name(item: str) -> str:
    """
    Turn a capsule item line into a concise image search query.
    e.g., 'Boxy linen blazer (stone) — layers over...' -> 'boxy linen blazer stone'
    """
    if not item:
        return ""
    # keep only before em dash/— if present
    item = item.split("—")[0]
    # remove parentheses
    item = re.sub(r"\([^)]*\)", "", item)
    # remove weird punctuation
    item = re.sub(r"[^a-zA-Z0-9\s-]", " ", item)
    # collapse spaces, lowercase
    item = re.sub(r"\s+", " ", item).strip().lower()
    return item

def build_search_query_from_capsule_item(item: str, fallback: str = "fashion clothing") -> str:
    """
    Build a Pexels-friendly search query from a capsule item line.
    Adds helpful keywords to bias results toward product/fashion imagery.
    """
    core = _clean_item_name(item)
    if not core:
        return fallback
    # Add fashion cues to improve relevance
    return f"{core} fashion outfit clothing street style"

def search_images(query: str, per_page: int = 1) -> List[Dict[str, str]]:
    """
    Query Pexels and return a list of simple image dicts:
    [{ 'url': <image_url>, 'alt': <alt>, 'photographer': <name>, 'photographer_url': <url> }]
    """
    key = _load_key()
    headers = {"Authorization": key}
    params = {"query": query, "per_page": per_page}

    resp = requests.get(PEXELS_ENDPOINT, headers=headers, params=params, timeout=20)
    if resp.status_code == 429:
        raise RuntimeError("Pexels rate limit hit (HTTP 429). Try again later or reduce requests.")
    resp.raise_for_status()

    data = resp.json()
    results = []
    for p in data.get("photos", []):
        src = p.get("src", {})
        # Prefer 'large' then 'medium'
        url = src.get("large") or src.get("medium") or src.get("original")
        if not url:
            continue
        results.append({
            "url": url,
            "alt": p.get("alt") or query,
            "photographer": p.get("photographer") or "",
            "photographer_url": p.get("photographer_url") or "",
        })
    return results

# Optional: quick manual test if you run this file directly
if __name__ == "__main__":
    load_dotenv()
    q = input("Search term for Pexels (e.g., 'boxy linen blazer'): ").strip() or "linen blazer fashion"
    print(f"Searching Pexels for: {q}")
    try:
        imgs = search_images(q, per_page=2)
        for i, im in enumerate(imgs, 1):
            print(f"{i}. {im['url']}  (by {im['photographer']})")
    except Exception as e:
        print("Error:", e)

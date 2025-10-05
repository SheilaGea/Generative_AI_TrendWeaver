from typing import Dict, List
import os
import requests
from dotenv import load_dotenv
from trend_parser import extract_article_text  # fallback for non-Guardian URLs

GUARDIAN_ENDPOINT = "https://content.guardianapis.com/search"

def article_from_url(url: str) -> Dict[str, str]:
    """
    Given a public article URL, return a dict with minimal fields for downstream AI processing.
    Uses scraping (fallback) for arbitrary sites.
    """
    text = extract_article_text(url)
    return {
        "title": "Article",
        "url": url,
        "text": text
    }

def fetch_guardian_fashion(query: str = "fashion", page_size: int = 3) -> List[Dict[str, str]]:
    """
    Fetch recent Guardian articles for a query (default: 'fashion').
    Returns a list of {title, url, text}.
    Requires GUARDIAN_API_KEY in .env.
    """
    load_dotenv()
    api_key = os.getenv("GUARDIAN_API_KEY")
    if not api_key:
        raise RuntimeError("GUARDIAN_API_KEY missing in .env")

    params = {
        "api-key": api_key,
        "q": query,
        "section": "fashion",
        "page-size": page_size,
        "show-fields": "headline,bodyText"
    }

    resp = requests.get(GUARDIAN_ENDPOINT, params=params, timeout=20)
    resp.raise_for_status()
    data = resp.json()

    results = []
    for item in data.get("response", {}).get("results", []):
        title = item.get("fields", {}).get("headline") or item.get("webTitle")
        url = item.get("webUrl")
        text = item.get("fields", {}).get("bodyText", "")
        results.append({
            "title": title or "Untitled",
            "url": url or "",
            "text": (text or "")[:20000]
        })
    return results

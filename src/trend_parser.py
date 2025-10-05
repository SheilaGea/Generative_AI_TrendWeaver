import re
import requests
from bs4 import BeautifulSoup

HEADERS = {"User-Agent": "Mozilla/5.0"}

def _clean_text(text: str) -> str:
    if not text:
        return ""
    # collapse whitespace
    text = re.sub(r"\s+", " ", text).strip()
    return text

def extract_article_text(url: str) -> str:
    """
    Fetch a public article URL and try to extract readable text.
    Works for many news/blog sites; paywalled sites may fail.
    """
    resp = requests.get(url, headers=HEADERS, timeout=20)
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "html.parser")

    # Try common containers first
    candidates = [
        "article",
        "main",
        "div[itemprop='articleBody']",
        "div[class*='article']",
        "section[class*='content']",
    ]
    texts = []
    for sel in candidates:
        node = soup.select_one(sel)
        if node:
            ps = node.find_all("p")
            if ps:
                texts = [p.get_text(" ", strip=True) for p in ps]
                break

    # Fallback: all <p> on the page
    if not texts:
        texts = [p.get_text(" ", strip=True) for p in soup.find_all("p")]

    article = _clean_text(" ".join(texts))
    return article[:20000]  # keep within safe size

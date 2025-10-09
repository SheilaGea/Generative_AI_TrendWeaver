
from __future__ import annotations
from urllib.parse import quote_plus, urljoin, urlencode, urlparse, parse_qs
import re
import requests
from bs4 import BeautifulSoup

from retailer_links import parse_product  # JSON-LD parser for product pages

# --- HTTP settings ---
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
}
TIMEOUT = 20


# ---------- low-level helpers ----------
def _get_html(url: str) -> str:
    r = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
    r.raise_for_status()
    return r.text


def _head_ok(url: str) -> str | None:
    """
    Follow redirects and return a final, reachable URL if status is 200.
    We use GET (not HEAD) because some CDNs don't like HEAD.
    """
    try:
        r = requests.get(url, headers=HEADERS, timeout=TIMEOUT, allow_redirects=True)
        if 200 <= r.status_code < 300:
            return r.url
    except Exception:
        pass
    return None


def _unwrap_duckduckgo(url: str) -> str:
    """
    DuckDuckGo result links often look like:
    https://duckduckgo.com/l/?uddg=<encoded_target>&rut=...
    Return the 'uddg' target if present; otherwise original.
    """
    try:
        p = urlparse(url)
        qs = parse_qs(p.query)
        if "uddg" in qs and qs["uddg"]:
            return qs["uddg"][0]
    except Exception:
        pass
    return url

def hm_has_results(query: str, market: str = "sv_se") -> bool:
    """
    Returns True if H&M search results page shows product links.
    We simply look for '/productpage.' hrefs in the HTML.
    """
    try:
        url = hm_search_link(query, market=market)
        html = _get_html(url)
        return "/productpage." in html
    except Exception:
        return False



# ---------- deterministic H&M search (always works) ----------
def hm_search_link(query: str, market: str = "sv_se") -> str:
    """
    Example: https://www2.hm.com/sv_se/search-results.html?q=pleated+trousers+beige
    """
    return f"https://www2.hm.com/{market}/search-results.html?q={quote_plus(query)}"


# ---------- primary: DuckDuckGo site search for real product URLs ----------
def _duckduckgo_candidates(site: str, query: str, want_productpage: bool = True) -> list[str]:
    """
    Get a list of candidate links from DuckDuckGo HTML results.
    We prefer URLs that contain 'productpage.' (H&M product pages).
    """
    params = {"q": f"site:{site} {query}", "ia": "web"}
    url = f"https://google.com/?{urlencode(params)}"
    try:
        html = _get_html(url)
    except Exception:
        return []

    soup = BeautifulSoup(html, "html.parser")
    hrefs: list[str] = []
    for a in soup.select("a.result__a, a[href]"):
        href = a.get("href")
        if not href:
            continue
        clean = _unwrap_duckduckgo(href)
        if clean.startswith("//"):
            clean = "https:" + clean
        # keep only H&M links
        if "hm.com" not in clean or "google" in clean:
            continue
        hrefs.append(clean)

    # Prefer product pages if requested
    if want_productpage:
        product_like = [h for h in hrefs if "productpage" in h]
        if product_like:
            return product_like
    return hrefs


def _normalize_hm_url(url: str) -> str:
    """
    Normalize to https and strip obvious tracker params.
    """
    if url.startswith("//"):
        url = "https:" + url
    # strip DDG and other params
    p = urlparse(url)
    url = f"{p.scheme}://{p.netloc}{p.path}"
    return url


def _looks_like_hm_product(url: str) -> bool:
    # H&M product pages usually have /productpage.<digits>.html
    return bool(re.search(r"/productpage\.\d+\.html", url))


def search_hm(query: str, market: str = "sv_se") -> str | None:
    """
    Robust H&M product finder.
      1) Try several DuckDuckGo queries → unwrap → normalize
      2) Keep only H&M links; prefer /productpage.<id>.html
      3) Validate each candidate with a quick GET and JSON-LD parse
      4) If nothing validated, return None (export will fall back to search link)
    """
    # Try a few variants, in Swedish market context first
    ddg_queries = [
        f"{query} productpage {market}",
        f"{query} productpage",
        f"{query} site:www2.hm.com",
        f"{query} site:hm.com",
    ]

    candidates: list[str] = []
    for q in ddg_queries:
        cands = _duckduckgo_candidates("hm.com", q, want_productpage=True)
        candidates.extend(cands)
        if len(candidates) >= 8:
            break

    # Deduplicate and normalize
    seen = set()
    normed: list[str] = []
    for c in candidates:
        n = _normalize_hm_url(c)
        if n not in seen:
            seen.add(n)
            normed.append(n)

    # Put product-looking URLs first
    normed.sort(key=lambda u: (0 if _looks_like_hm_product(u) else 1, len(u)))

    # Validate a few candidates
    for url in normed[:6]:
        final_url = _head_ok(url)
        if not final_url:
            continue
        try:
            prod = parse_product(final_url)
            if prod.get("name") and (prod.get("image") or prod.get("price")):
                return prod.get("url") or final_url
        except Exception:
            continue

    # Nothing validated → let caller use hm_search_link(query)
    return None


# ---------- quick CLI test ----------
if __name__ == "__main__":
    q = input("H&M search term (e.g., 'pleated trousers beige'): ").strip()
    url = search_hm(q) or "(no product found; use hm_search_link)"
    print("Product URL:", url)
    print("Search URL :", hm_search_link(q, market="sv_se"))

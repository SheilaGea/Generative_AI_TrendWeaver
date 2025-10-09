# src/retailer_links.py
"""
Generic product parser for retailer pages using JSON-LD (schema.org/Product).
Works with many stores (H&M, Zara, COS, etc.) that expose product metadata for SEO.

Returns a normalized dict:
{
  "brand": str | None,
  "name": str | None,
  "price": str | None,
  "currency": str | None,
  "color": str | None,
  "image": str | None,        # main product image URL
  "url": str,                 # the canonical URL you passed in (or discovered)
  "source": str               # 'json-ld' | 'opengraph' | 'fallback'
}

Usage:
from retailer_links import parse_product, parse_many
p = parse_product("https://www2.hm.com/.../productpage.123.html")
"""

from __future__ import annotations
import json
import re
from typing import Any, Dict, List, Optional

import requests
from bs4 import BeautifulSoup

# --- HTTP settings ---
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
}
TIMEOUT = 20


# ---------- Low-level helpers ----------
def _get_html(url: str) -> str:
    resp = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
    resp.raise_for_status()
    return resp.text


def _soup(html: str) -> BeautifulSoup:
    return BeautifulSoup(html, "html.parser")


def _json_loads_safe(text: str) -> Optional[Any]:
    try:
        return json.loads(text)
    except Exception:
        # Some sites wrap multiple JSON-LD blocks or add invalid trailing commas.
        # Try common fixes:
        try:
            # Remove script comments
            cleaned = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
            return json.loads(cleaned)
        except Exception:
            return None


def _first_str(x) -> Optional[str]:
    if not x:
        return None
    if isinstance(x, list):
        for v in x:
            if isinstance(v, str) and v.strip():
                return v.strip()
        return None
    if isinstance(x, str):
        return x.strip() or None
    return None


# ---------- JSON-LD extraction ----------
def _extract_jsonld_products(soup: BeautifulSoup) -> List[Dict[str, Any]]:
    """Return list of JSON-LD dicts that look like schema.org/Product."""
    products: List[Dict[str, Any]] = []
    for tag in soup.find_all("script", attrs={"type": "application/ld+json"}):
        data = _json_loads_safe(tag.string or tag.text or "")
        if not data:
            continue

        # JSON-LD can be a dict or a list of dicts
        candidates = data if isinstance(data, list) else [data]

        for obj in candidates:
            if not isinstance(obj, dict):
                continue

            # Some sites wrap everything under "@graph"
            if "@graph" in obj and isinstance(obj["@graph"], list):
                for g in obj["@graph"]:
                    if _looks_like_product(g):
                        products.append(g)
                continue

            if _looks_like_product(obj):
                products.append(obj)
    return products


def _looks_like_product(obj: Dict[str, Any]) -> bool:
    t = obj.get("@type")
    if isinstance(t, list):
        return any(str(x).lower() == "product" for x in t)
    if isinstance(t, str):
        return t.lower() == "product"
    return False


# ---------- Field extraction from JSON-LD ----------
def _get_brand(obj: Dict[str, Any]) -> Optional[str]:
    b = obj.get("brand")
    if isinstance(b, dict):
        return _first_str(b.get("name")) or _first_str(b.get("brand"))
    if isinstance(b, list):
        for item in b:
            if isinstance(item, dict):
                n = _first_str(item.get("name")) or _first_str(item.get("brand"))
                if n:
                    return n
    return _first_str(b)


def _get_name(obj: Dict[str, Any]) -> Optional[str]:
    return _first_str(obj.get("name") or obj.get("headline") or obj.get("title"))


def _get_images(obj: Dict[str, Any]) -> List[str]:
    imgs = []
    img = obj.get("image")
    if isinstance(img, str):
        imgs.append(img)
    elif isinstance(img, list):
        for i in img:
            if isinstance(i, str) and i.strip():
                imgs.append(i.strip())
            elif isinstance(i, dict):
                u = _first_str(i.get("url"))
                if u:
                    imgs.append(u)
    # Some sites put images under "hasVariant" / "offers" variants
    if not imgs:
        for key in ("hasVariant", "offers", "additionalProperty"):
            v = obj.get(key)
            if isinstance(v, list):
                for it in v:
                    if isinstance(it, dict):
                        u = _first_str(it.get("image") or it.get("url"))
                        if u:
                            imgs.append(u)
    # Deduplicate while keeping order
    seen = set()
    out = []
    for u in imgs:
        if u not in seen:
            seen.add(u)
            out.append(u)
    return out


def _get_offers(obj: Dict[str, Any]) -> Dict[str, Optional[str]]:
    # Offers can be dict or list; we try first non-empty price
    offers = obj.get("offers")
    if isinstance(offers, dict):
        price = _first_str(offers.get("price"))
        currency = _first_str(
            offers.get("priceCurrency") or offers.get("pricecurrency")
        )
        return {"price": price, "currency": currency}
    if isinstance(offers, list):
        for off in offers:
            if isinstance(off, dict):
                price = _first_str(off.get("price"))
                currency = _first_str(off.get("priceCurrency") or off.get("pricecurrency"))
                if price or currency:
                    return {"price": price, "currency": currency}
    return {"price": None, "currency": None}


def _get_color(obj: Dict[str, Any]) -> Optional[str]:
    """
    Color is often under:
      - color
      - additionalProperty[{name: 'Color', value: 'Beige'}]
      - variations/hasVariant[{ color: '...' }]
    """
    c = _first_str(obj.get("color"))
    if c:
        return c

    # additionalProperty
    addp = obj.get("additionalProperty")
    ap_list = addp if isinstance(addp, list) else [addp] if isinstance(addp, dict) else []
    for ap in ap_list:
        if isinstance(ap, dict):
            name = str(ap.get("name") or "").strip().lower()
            if name in ("color", "colour"):
                val = _first_str(ap.get("value"))
                if val:
                    return val

    # variants
    for key in ("hasVariant", "variations", "offers"):
        v = obj.get(key)
        if isinstance(v, list):
            for it in v:
                if isinstance(it, dict):
                    val = _first_str(it.get("color"))
                    if val:
                        return val
    return None


def _get_canonical_url(obj: Dict[str, Any], fallback: str) -> str:
    u = _first_str(obj.get("url") or obj.get("mainEntityOfPage"))
    return u or fallback


# ---------- OpenGraph/meta fallbacks ----------
def _og(soup: BeautifulSoup, prop: str) -> Optional[str]:
    t = soup.find("meta", property=prop) or soup.find("meta", attrs={"name": prop})
    if t and t.get("content"):
        return t["content"].strip()
    return None


def _fallback_from_meta(soup: BeautifulSoup, page_url: str) -> Dict[str, Optional[str]]:
    # Not perfect, but gives us something even if JSON-LD missing.
    return {
        "brand": None,
        "name": _og(soup, "og:title"),
        "price": None,
        "currency": None,
        "color": None,
        "image": _og(soup, "og:image"),
        "url": _og(soup, "og:url") or page_url,
        "source": "opengraph",
    }


# ---------- Public API ----------
def parse_product(url: str) -> Dict[str, Optional[str]]:
    """
    Fetch a retailer product page and return a normalized product dict.
    Tries JSON-LD first; falls back to OpenGraph/meta.
    """
    html = _get_html(url)
    s = _soup(html)

    products = _extract_jsonld_products(s)
    if products:
        # Use the first Product-like object
        obj = products[0]

        brand = _get_brand(obj)
        name = _get_name(obj)
        imgs = _get_images(obj)
        offers = _get_offers(obj)
        color = _get_color(obj)
        canonical = _get_canonical_url(obj, url)

        return {
            "brand": brand,
            "name": name,
            "price": offers.get("price"),
            "currency": offers.get("currency"),
            "color": color,
            "image": imgs[0] if imgs else None,
            "url": canonical,
            "source": "json-ld",
        }

    # Fallback to OpenGraph/meta if no JSON-LD Product found
    return _fallback_from_meta(s, url)


def parse_many(urls: List[str]) -> List[Dict[str, Optional[str]]]:
    out: List[Dict[str, Optional[str]]] = []
    for u in urls:
        u = u.strip()
        if not u:
            continue
        try:
            out.append(parse_product(u))
        except Exception as e:
            out.append({
                "brand": None,
                "name": None,
                "price": None,
                "currency": None,
                "color": None,
                "image": None,
                "url": u,
                "source": f"error: {e}",
            })
    return out


# ---------- Quick CLI test ----------
if __name__ == "__main__":
    test_url = input("Paste a product URL (H&M / Zara / COS): ").strip()
    prod = parse_product(test_url)
    print(json.dumps(prod, indent=2, ensure_ascii=False))

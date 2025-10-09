
import re
import os
from pathlib import Path
from typing import List, Optional
from dotenv import load_dotenv
from retailer_search import search_hm, hm_search_link, hm_has_results
from retailer_links import parse_product


# -------------------------------
# Helpers
# -------------------------------
def _extract_capsule_items(styling_md: str) -> List[str]:
    """
    Extract bullet lines under '## Capsule' from the Styling Output markdown.
    Returns list of item strings (no leading '- ').
    """
    capsule_lines = []
    capture = False
    for line in styling_md.splitlines():
        if line.strip().lower().startswith("## capsule"):
            capture = True
            continue
        if capture:
            if line.strip().startswith("## "):  # next section reached
                break
            if line.strip().startswith("-"):
                capsule_lines.append(line.strip().lstrip("-").strip())
    return capsule_lines


def _clean_item_for_query(item: str) -> str:
    """
    Turn a capsule item into a concise store-search query.
    e.g., 'Boxy linen blazer (white) — layers...' -> 'boxy linen blazer white women'
    """
    if not item:
        return ""
    # Keep only before em dash/— if present
    item = item.split("—")[0]
    # Capture color(s) in parentheses
    paren = re.findall(r"\(([^)]+)\)", item)
    colors = " ".join(paren) if paren else ""
    # Remove parentheses content from main text
    item = re.sub(r"\([^)]*\)", "", item)
    # Remove non-word except spaces/hyphens
    item = re.sub(r"[^a-zA-Z0-9\s\-]", " ", item)
    # Collapse spaces
    item = re.sub(r"\s+", " ", item).strip().lower()
    # Append colors at end to bias search and push womenswear
    tokens = [item]
    if colors:
        tokens.append(colors.lower())
    tokens.append("women")
    return " ".join(t for t in tokens if t).strip()


def _max_items_from_env(default: int = 10) -> int:
    load_dotenv()
    try:
        val = int(os.getenv("MAX_CAPSULE_ITEMS", str(default)))
        return max(1, val)
    except Exception:
        return default
    


GARMENT_SYNONYMS = {
    "denim": "jeans",
    "trousers": "pants",
    "slacks": "pants",
    "sneakers": "trainers",
}

GARMENT_WORDS = {
    "jeans","denim","trousers","pants","skirt","dress","blazer","jacket","coat",
    "top","shirt","tee","t-shirt","camisole","shorts","cardigan","sweater","knit",
    "hoodie","sneakers","trainers","heels","flats","boots"
}

def _split_item_parts(item: str) -> tuple[str, list[str]]:
    """Return (base_text_without_parens, colors_in_parens[])"""
    paren = re.findall(r"\(([^)]+)\)", item)
    colors = []
    for p in paren:
        colors.extend([w.strip() for w in re.split(r"[,/ ]+", p) if w.strip()])
    base = re.sub(r"\([^)]*\)", "", item)  # strip parens
    base = base.split("—")[0]              # strip after em-dash
    base = re.sub(r"[^a-zA-Z0-9\s\-]", " ", base).strip()
    return base, [c.lower() for c in colors]

def _noun_only_query(base: str) -> str:
    words = re.findall(r"[a-zA-Z]+", base.lower())
    nouns = [w for w in words if w in GARMENT_WORDS]
    # map synonyms (denim -> jeans, etc.)
    nouns = [GARMENT_SYNONYMS.get(w, w) for w in nouns]
    # if nothing matched, keep 1–2 meaningful words
    if not nouns:
        nouns = words[:2]
    return " ".join(nouns).strip()

def _query_variants_for_item(item: str) -> list[str]:
    """
    Generate progressively broader queries for H&M.
    Example for 'Slouchy denim (light wash)':
      1) 'slouchy denim light wash women'
      2) 'slouchy denim'
      3) 'slouchy'
    """
    base, colors = _split_item_parts(item)
    base_clean = re.sub(r"\s+", " ", base).lower().strip()

    # (1) Full (include color + 'women')
    full = " ".join([base_clean] + colors + ["women"]).strip()

    # (2) Broader: drop color and 'women' — just main clothing phrase
    broader = base_clean

    # (3) Minimal: first meaningful word (e.g., "slouchy")
    short = re.findall(r"[a-zA-Z]+", base_clean)
    minimal = short[0] if short else base_clean

    # remove duplicates, keep order
    seen, variants = set(), []
    for q in [full, broader, minimal]:
        if q and q not in seen:
            seen.add(q)
            variants.append(q)
    return variants

# -------------------------------
# Main exporter (H&M links first)
# -------------------------------
def save_report_with_retail_links(
    report_md: str,
    styling_md: str,
    out_path: str = "trend_report.md",
    market: str = "sv_se",
):
    """
    Build a Markdown report with:
      - Trend Analysis (report_md)
      - Styling Output (styling_md)
      - Capsule section with a 'Ready-to-Buy (H&M)' block per item.
    For each item:
      1) Try to resolve a real H&M product URL (search_hm + JSON-LD validation).
      2) If not found, ALWAYS provide a deterministic H&M search link.
    """
    max_items = _max_items_from_env()
    capsule_items = _extract_capsule_items(styling_md)[:max_items]

    md = "# TrendWeaver Report\n\n"
    md += "## Trend Analysis\n\n" + report_md + "\n\n"
    md += "## Styling Output\n\n" + styling_md + "\n\n"

    md += "## Ready-to-Buy\n"
    if not capsule_items:
        md += "_No capsule items detected._\n"
    else:
        for item in capsule_items:
            md += f"- {item}\n\n"

            # Build multiple variants and pick the first that actually returns results
            #variants = _query_variants_for_item(item)
            #picked_query = None
            # for q in variants:
            #     if hm_has_results(q, market=market):
            #         picked_query = q
            #         break
            #picked_query = picked_query or variants[-1]  # fallback to the broadest

            # Try to resolve a concrete product first (optional; may return None)
            #product_url: Optional[str] = search_hm(picked_query, market=market)
            product_url = hm_search_link(item.split(" (")[0], market=market)

            md += "  **Ready-to-Buy (H&M):**\n\n"
            try:
                if product_url:
                #     prod = parse_product(product_url)
                #     name = (prod.get("name") or "View product").strip()
                #     price = (prod.get("price") or "").strip()
                #     currency = (prod.get("currency") or "").strip()
                #     color = (prod.get("color") or "").strip()
                #     image = (prod.get("image") or "").strip()
                #     url = (prod.get("url") or product_url).strip()

                #     if image:
                #         md += f'  <img src="{image}" alt="{name}" width="360"/>\n\n'
                #     md += f"  • **{name}**"
                #     if color:
                #         md += f" · {color}"
                #     if price:
                #         md += f" · {price} {currency}".rstrip()
                #     md += f"\n\n  [Buy →]({url})\n\n"
                # else:
                #     # Deterministic search link using the best query that returns results
                    md += f"  [Search on H&M →]({product_url})\n\n"
            except Exception:
                md += f"  Link not found\n\n"


    Path(out_path).write_text(md, encoding="utf-8")
    print(f"\n✅ Report saved to {out_path}.")

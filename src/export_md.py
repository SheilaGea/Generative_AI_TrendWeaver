import re
import os
from pathlib import Path
from typing import List
from dotenv import load_dotenv

from ai_image_ranker import pick_best_image
from image_api import (
    build_search_query_from_capsule_item,
    search_best_image_by_color,
    search_images,
    COLOR_MAP,
)

def _get_rerank_settings():
    """
    Read optional toggles from .env:
      ENABLE_VISION_RERANK=true|false
      MAX_RERANK_ITEMS=10
      CANDIDATES_PER_ITEM=6
    """
    load_dotenv()
    enable = os.getenv("ENABLE_VISION_RERANK", "true").lower() == "true"
    max_items = int(os.getenv("MAX_RERANK_ITEMS", "10"))
    per_item = int(os.getenv("CANDIDATES_PER_ITEM", "6"))
    return enable, max_items, per_item

def _extract_capsule_items(styling_md: str) -> List[str]:
    """
    Extract the lines under the '## Capsule' section in the styling Markdown.
    Returns a list of item strings (without the leading '- ').
    """
    capsule_lines = []
    capture = False
    for line in styling_md.splitlines():
        # Start capturing after the '## Capsule' header
        if line.strip().lower().startswith("## capsule"):
            capture = True
            continue
        if capture:
            # Stop if next section header starts
            if line.strip().startswith("## "):
                break
            # Collect bullet lines
            if line.strip().startswith("-"):
                capsule_lines.append(line.strip().lstrip("-").strip())
    return capsule_lines

def _extract_color_from_item(item: str) -> str | None:
    """
    Try to find a color token, preferably inside parentheses e.g. '(white)'.
    Falls back to scanning the text for known color words.
    Returns a HEX (e.g., '#FFFFFF') or None.
    """
    # prefer anything inside parentheses first
    in_paren = re.findall(r"\(([^)]+)\)", item.lower())
    candidates = []
    if in_paren:
        # split on spaces to allow 'light blue' or take whole token
        for tok in in_paren:
            candidates.extend(tok.split())
        candidates.append(" ".join(in_paren))  # also keep the full phrase

    # add any color words that appear directly in the item
    color_vocab = sorted(COLOR_MAP.keys(), key=len, reverse=True)  # match longer names first
    pattern = r"\b(" + "|".join(map(re.escape, color_vocab)) + r")\b"
    candidates.extend(re.findall(pattern, item.lower()))

    # return the first match available in COLOR_MAP
    for cand in candidates:
        cand = cand.strip()
        if cand in COLOR_MAP:
            return COLOR_MAP[cand]
    return None

def _keywords_from_item(item: str) -> list[str]:
    """
    Pull helpful garment words + modifiers to bias Pexels results.
    """
    nouns = {
        "trousers","pants","jeans","blazer","jacket","coat","dress","skirt","top","camisole",
        "kaftan","swimwear","bikini","sneakers","heels","flats","espadrilles","cardigan","cover","cover-up","shorts"
    }
    words = re.findall(r"[a-zA-Z]+", item.lower())
    hits = [w for w in words if w in nouns]
    # add descriptive modifiers when present
    for w in ["pleated","linen","crochet","denim","maxi","mini","boxy","oversized","beige","white","black","charcoal","stone","taupe"]:
        if w in words and w not in hits:
            hits.append(w)
    return hits

def save_report_with_images(report_md: str, styling_md: str, out_path: str = "trend_report.md"):
    """
    Save combined report + styling + capsule images to a Markdown file.
    For each capsule item, fetch Pexels images; optionally re-rank with OpenAI vision,
    then embed the best image for each item.
    """
    enable_rerank, max_rerank_items, candidates_per_item = _get_rerank_settings()

    capsule_items = _extract_capsule_items(styling_md)

    reranked_count = 0
    enriched_capsule_md = "## Capsule (with images)\n"
    for item in capsule_items:
        # Build query + extract preferred color + helpful keywords
        query = build_search_query_from_capsule_item(item)
        preferred_hex = _extract_color_from_item(item)
        keywords = _keywords_from_item(item)

        chosen = None
        try:
            # Use OpenAI vision re-ranking if enabled and within limit
            if enable_rerank and reranked_count < max_rerank_items:
                # fetch multiple candidates (URLs only)
                cand = search_images(query, per_page=candidates_per_item)
                urls = [c["url"] for c in cand if c.get("url")]
                if len(urls) >= 2:
                    idx = pick_best_image(item, urls)  # asks OpenAI to pick best
                    if isinstance(idx, int) and 0 <= idx < len(urls):
                        chosen = {"url": urls[idx], "alt": item, "photographer": "", "photographer_url": ""}
                        reranked_count += 1

            # Fallback to color-aware picker if no chosen image yet
            if not chosen:
                chosen = search_best_image_by_color(query, preferred_hex, keywords=keywords)

            if chosen:
                enriched_capsule_md += f"- {item}\n\n  ![{item}]({chosen['url']})\n\n"
            else:
                enriched_capsule_md += f"- {item}\n\n  _(no image found)_\n\n"

        except Exception as e:
            enriched_capsule_md += f"- {item}\n\n  _(error fetching image: {e})_\n\n"

    md = "# TrendWeaver Report\n\n"
    md += "## Trend Analysis\n\n" + report_md + "\n\n"
    md += "## Styling Output\n\n" + styling_md + "\n\n"
    md += enriched_capsule_md

    Path(out_path).write_text(md, encoding="utf-8")
    print(f"\n✅ Report with images saved to {out_path}")


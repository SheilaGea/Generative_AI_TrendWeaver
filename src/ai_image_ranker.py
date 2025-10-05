import os
from typing import List, Dict, Optional
from dotenv import load_dotenv
from openai import OpenAI

SYSTEM_PROMPT = """You are a meticulous fashion visual matcher.
Given:
- a target item description (e.g., 'Loosely pleated trousers (beige)')
- several candidate images (URLs)

Choose the single best image that matches the garment TYPE and COLOR.
If none match well, pick the closest. Return ONLY the index (0-based)."""

def _client() -> OpenAI:
    load_dotenv()
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        raise RuntimeError("OPENAI_API_KEY missing in .env")
    return OpenAI(api_key=key)

def pick_best_image(item_text: str, candidate_urls: List[str]) -> Optional[int]:
    """
    Ask OpenAI Vision to pick the best-matching image index for item_text.
    Returns an integer index (0..n-1) or None if it fails.
    """
    if not candidate_urls:
        return None

    client = _client()

    # Build a vision-friendly message: text + up to 8 images to control cost
    urls = candidate_urls[:8]

    content = [{"type": "text", "text": f"Item: {item_text}\n\nReturn ONLY the best index (0-based)."}]
    for i, u in enumerate(urls):
        content.append({"type": "image_url", "image_url": {"url": u}})

    try:
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": content}
            ],
            temperature=0.0,
            max_tokens=5,
        )
        txt = (resp.choices[0].message.content or "").strip()
        # Expect just a small integer like "0", "1", etc.
        idx = int("".join(ch for ch in txt if ch.isdigit()))
        if 0 <= idx < len(urls):
            return idx
        return None
    except Exception:
        return None

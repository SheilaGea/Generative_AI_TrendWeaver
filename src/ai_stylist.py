import os
from dotenv import load_dotenv
from openai import OpenAI

# Stable name used by the app
def make_styling_output(report_md: str, persona: str | None = None) -> str:
    return generate_styling(report_md, persona)


SYSTEM_PROMPT = """You are a senior fashion stylist and merchandiser.
Given a Trend Report (Markdown), generate practical styling output in Markdown with the following exact sections:

# Styling Output
## Outfit Combos
- 4–6 complete looks. Mix day/evening, casual/work.
- Each line: Occasion — Top + Bottom (or Dress) + Layer + Shoes + Accessories. Keep it wearable.

## Seasonal Palettes
- SS (Spring/Summer): 5–7 colors with short names AND HEX codes.
- AW (Autumn/Winter): 5–7 colors with short names AND HEX codes.
- Make sure palettes align with the Trend Report (silhouettes, colors, fabrics).

## Capsule (10–12 Items)
- List 10–12 wardrobe items (e.g., “Boxy linen blazer (stone) — layers over silk camisoles and handkerchief tops”).
- Each item has 1 short reason WHY it fits the trend and how it combines with others.

## Notes
- 3–5 short tips: who this suits, what to avoid, how to balance bold prints, budget options.

Rules:
- Keep it concise, practical, and fashion-literate.
- Use plain Markdown bullets.
- No brand endorsements, unless the report clearly references specific houses (then generalize the idea).
"""

def _load_openai_client():
    load_dotenv()
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        raise RuntimeError("OPENAI_API_KEY missing in .env")
    return OpenAI(api_key=key)

def generate_styling(report_md: str, persona: str | None = None) -> str:
    """
    Turn a Trend Report (Markdown) into styling output:
    - Outfit Combos
    - Seasonal Palettes (SS/AW) with HEX
    - Capsule items (10–12) with reasons
    Optional `persona` (e.g., 'minimalist professional', 'streetwear, petite, warm undertone')
    """
    client = _load_openai_client()

    user_prompt = f"""TREND REPORT (Markdown):
{report_md[:12000]}

PERSONA (optional): {persona or "none"}

Task: Produce 'Styling Output' exactly with the sections specified."""
    resp = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.6,
        max_tokens=900,
    )
    return resp.choices[0].message.content.strip()



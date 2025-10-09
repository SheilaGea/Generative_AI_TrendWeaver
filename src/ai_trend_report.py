import os
from dotenv import load_dotenv
from openai import OpenAI

SYSTEM_PROMPT = """You are a senior fashion editor.
Given raw article text, produce a concise, structured Trend Report in Markdown with these sections:

# Trend Report
## Key Silhouettes
- 3–6 bullets of silhouettes or shapes (e.g., boxy blazers, column gowns, puff sleeves)

## Color Directions
- 3–6 notable colors/palettes (e.g., saturated reds, muted earths, optic white)

## Key Designers / Houses
- 3–6 names and how they relate to the trend

## Fabrics & Textures
- 3–6 bullets (e.g., silk faille, technical nylon, open crochet)

## Styling Notes (How to Wear)
- 3–5 practical tips for everyday wear

## Quick Insight
- Summarize the overall theme in 2–3 sentences.
"""

def _load_openai_client():
    load_dotenv()
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        raise RuntimeError("OPENAI_API_KEY missing in .env")
    return OpenAI(api_key=key)

def generate_trend_report(article_text: str, hint: str | None = None) -> str:
    """
    Produce a structured trend report from article text.
    Optional `hint` can be a query/topic string to steer the tone.
    """
    client = _load_openai_client()

    user_prompt = f"""ARTICLE TEXT (truncated if long):
{article_text[:12000]}

OPTIONAL HINT/TOPIC: {hint or "none"}

Task: Write the Trend Report exactly in the requested Markdown sections."""
    resp = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role":"system","content": SYSTEM_PROMPT},
            {"role":"user","content": user_prompt}
        ],
        temperature=0.5,
        max_tokens=700,
    )
    return resp.choices[0].message.content.strip()


def make_trend_report(article_text: str, topic_hint: str | None = None) -> str:
    """
    Wrapper so the Streamlit app can pass topic_hint even if the underlying
    generator doesn't support it. Adjust here if you add topic_hint support later.
    """
    # If your generator supports topic_hint, you can pass it through.
    # For now we ignore it and call your existing function.
    return generate_trend_report(article_text)

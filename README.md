# 👗 TrendWeaver – AI Fashion Trend & Styling Assistant

**TrendWeaver** transforms fashion news into actionable wardrobe inspiration.  
It pulls real articles from *The Guardian* fashion section, analyzes them with **OpenAI**, and creates an AI-powered **Trend Report**, **Styling Output**, and **Capsule Wardrobe** — with a Markdown export that can include representative images.

---

## ✨ Features

- 📰 **News Integration** — Fetches current fashion articles via **The Guardian API**
- 💬 **Trend Summarization** — Uses **OpenAI (GPT-4o-mini)** to extract silhouettes, colors, fabrics, designers
- 👠 **Styling Generation** — Builds ready-to-wear outfit ideas, seasonal color palettes, and a capsule wardrobe
- 🖼️ **Visual Export** — Outputs a Markdown report (`trend_report.md`) with representative **Pexels** images (plus optional OpenAI Vision re-rank for better matches)
- 🔒 **Secure Setup** — API keys stored in `.env` (ignored by Git)
- ⚙️ **Modular Design** — Separate modules for news, parsing, AI reports, image search, and export

---

## 🧠 Architecture

```
The Guardian API  ──►  news_api.py
                          │
                          ▼
                   ai_trend_report.py  ──►  Trend Report (Markdown)
                          │
                          ▼
                     ai_stylist.py     ──►  Styling + Capsule (Markdown)
                          │
                          ▼
  Pexels API + (optional) OpenAI Vision ──►  export_md.py ──► trend_report.md
```

---

## 🚀 Quickstart

### 1) Create & activate a virtual environment
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### 2) Add a `.env` file (do NOT commit this)
```bash
OPENAI_API_KEY=your_openai_key
GUARDIAN_API_KEY=your_guardian_key
PEXELS_API_KEY=your_pexels_key

# Optional toggles for image re-ranking (safe defaults shown)
ENABLE_VISION_RERANK=true
MAX_RERANK_ITEMS=10
CANDIDATES_PER_ITEM=6
```

### 3) Run TrendWeaver
```bash
python src/main.py
```

**Demo flow:**
1. Choose **2** (Search The Guardian Fashion API)  
2. Pick an article → AI generates the **Trend Report**  
3. Generate **Styling Output** (outfits, palettes, capsule)  
4. Choose **y** to save a Markdown report with images → open `trend_report.md`

---

## 🧰 Tech Stack

| Layer        | Technology                |
|--------------|---------------------------|
| Data Source  | The Guardian Open API     |
| Core AI      | OpenAI (GPT-4o-mini)      |
| Images       | Pexels REST API           |
| Re-ranking   | OpenAI Vision (optional)  |
| Language     | Python 3.11+              |
| Output       | Markdown (`trend_report.md`) |

---

## 📁 Project Structure

```
trendweaver/
├─ src/
│  ├─ main.py
│  ├─ news_api.py
│  ├─ trend_parser.py
│  ├─ ai_trend_report.py
│  ├─ ai_stylist.py
│  ├─ image_api.py
│  ├─ ai_image_ranker.py
│  └─ export_md.py
├─ .env              # your API keys (never commit)
├─ .gitignore
├─ requirements.txt
└─ README.md
```

---

## 🔍 Known Limitations

- Pexels images are **representative** (not guaranteed to match garment type/color perfectly)
- Color filtering can bias to solid-color images
- No “ready to buy” product links yet (this is a content/inspiration demo)
- Article text may be truncated for token safety

---

## 🚧 Next Steps

- **Retailer links (Ready-to-Buy):** add 2–3 store sources (e.g., Zara, H&M, COS) per capsule item  
- **Better visual matching:** combine Pexels/Unsplash with OpenAI Vision re-rank and allow manual overrides  
- **Streamlit UI:** simple web UI to select article, persona, and download report  
- **Caching & cost controls:** cache Guardian results and image URLs; throttle re-rank calls  
- **Tests:** unit tests for parsing and capsule extraction

---


## 📜 License
MIT License © 2025 Sheila Géa

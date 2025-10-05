# 👗 TrendWeaver – AI Fashion Trend & Styling Assistant

**TrendWeaver** transforms fashion news into actionable wardrobe inspiration.  
It pulls real articles from *The Guardian* fashion section, analyzes them with **OpenAI**, and creates an AI-powered **Trend Report**, **Styling Output**, and **Capsule Wardrobe** — complete with curated visuals.

---

## ✨ Features

- 📰 **News Integration** – Fetches live fashion articles via **The Guardian API**  
- 💬 **Trend Summarization** – Uses **OpenAI GPT-4o-mini** to identify key silhouettes, colors, fabrics, and designers  
- 👠 **Styling Generation** – Produces ready-to-wear outfit ideas, seasonal color palettes, and capsule wardrobes  
- 🖼️ **Visual Export** – Automatically builds a Markdown report with representative **Pexels** images  
- 🔒 **Secure Setup** – API keys handled via `.env` (never committed)  
- ⚙️ **Modular Design** – Independent modules for News, Trend Parsing, AI Styling, Image Fetching, and Markdown Export

---

## 🧠 Architecture Overview

The Guardian API ──► trend_parser.py
│
▼
ai_trend_report.py ──► Trend Report
│
▼
ai_stylist.py ──► Styling + Capsule
│
▼
Pexels API + OpenAI Vision (optional) ──► export_md.py ──► trend_report.md


---

## 🚀 Quickstart

### 1️⃣ Clone and set up environment
```bash
git clone https://github.com/<yourusername>/TrendWeaver.git
cd TrendWeaver
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt


### 2️⃣ Create a .env file

OPENAI_API_KEY=your_openai_key
GUARDIAN_API_KEY=your_guardian_key
PEXELS_API_KEY=your_pexels_key

# optional vision controls
ENABLE_VISION_RERANK=true
MAX_RERANK_ITEMS=10
CANDIDATES_PER_ITEM=6


### 3️⃣ Run TrendWeaver

python src/main.py


Flow demo:

Choose 2 (Search The Guardian Fashion API)

Select an article → AI generates the Trend Report

Generate Styling Output

Choose y to save Markdown with images

Open trend_report.md – your AI fashion magazine ✨


🪄 Example Output

# Trend Report
## Key Silhouettes
- Minidresses
- Flowing maxi skirts
- Relaxed blazers

## Color Directions
- Psychedelic prints
- Bright pinks (#FF4F81)
- Bold greens (#4CAF50)
...

🧰 Tech Stack


| Layer        | Technology                                |
| ------------ | ----------------------------------------- |
| Data Sources | The Guardian Open API                     |
| Core AI      | OpenAI GPT-4o-mini                        |
| Image Search | Pexels REST API                           |
| Environment  | Python 3.11+, VSCode on macOS             |
| Output       | Markdown Report (`trend_report.md`)       |
| Optional     | OpenAI Vision reranker for image accuracy |


📁 Project Structure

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
├─ .env              # your API keys (not committed)
├─ .gitignore
├─ requirements.txt
└─ README.md


🔍 Known Limitations

Pexels images are representative only (color bias possible)

Color filtering sometimes returns monochrome results

No real product links yet (for demo only)

Markdown layout – not yet a web UI

Occasional Guardian article text truncation for token control


🚧 Next Steps

| Planned Feature         | Description                                                                                            |
| ----------------------- | ------------------------------------------------------------------------------------------------------ |
| 🛍️ Retail Integrations | Connect to **Zara**, **H&M**, or **COS** product APIs for “Ready-to-Buy” items under each capsule look |
| 🧠 Vision Ranking 2.0   | Combine **OpenAI Vision** + garment detection (CLIP-based) to pick better matching outfits             |
| 🖥️ Streamlit UI        | Upload links, pick personas (e.g., “minimalist professional”), download styled reports                 |
| 📦 Caching              | Save Guardian results and Pexels URLs locally to cut costs                                             |
| 🎨 Style Variations     | Add “Streetwear”, “Workwear”, “Vacation” modes using fine-tuned prompts                                |
| 🧪 Testing              | Add unit tests for data parsers, style generator, and image modules                                    |



📜 License

MIT License © 2025 Sheila Géa


💌 Contact

Created by Sheila Géa
🌍 Stockholm, Sweden
💡  Data Analytics | AI Projects | Architecture | UX/UI 
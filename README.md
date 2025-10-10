# 👗 TrendWeaver — Fashion Trend & Styling Assistant  

**TrendWeaver** transforms real-world fashion journalism into **AI-powered trend analysis, styling output, and live dashboards** — all inside an interactive Streamlit app.  

Built with **OpenAI GPT-4o**, **The Guardian API**, and **H&M Web Search**, the app connects data, storytelling, and design — turning runway insights into wearable ideas.  

🌐 **Live App:** [trendweaver-sheilagea.streamlit.app](https://trendweaver-sheilagea.streamlit.app)  
📂 **Repository:** [github.com/SheilaGea/Generative_AI_TrendWeaver](https://github.com/SheilaGea/Generative_AI_TrendWeaver)

---

## ✨ Features  

### 📰 **Trend Report**
AI-generated reports summarizing silhouettes, color directions, designers, and fabrics — based on fashion articles from *The Guardian*.  

### 👗 **Styling Output**
Practical outfit combinations, seasonal palettes (SS/AW), capsule wardrobes, and **Ready-to-Buy (H&M)** recommendations — all exported as PDF.  

### 📊 **Dashboards**
Explore fashion data in real time:
- **Color Buzz:** Detect the most mentioned colors in fashion media.  
- **Trend Detector:** Visualize how often key fashion terms appear in articles over time.  

### 💡 **Interactive UI**
- Modern Streamlit interface with tabs for each section.  
- Automatic AI generation once an article is selected.  
- Real-time Guardian keyword filters.  

---

## ⚙️ Tech Stack  

| Category | Tools |
|-----------|-------|
| **AI / NLP** | OpenAI GPT-4o |
| **Data Source** | The Guardian Open Platform API |
| **Retail Links** | H&M Web Search (scraped JSON) |
| **Web App** | Streamlit |
| **Visualization** | Plotly, Matplotlib |
| **PDF Export** | ReportLab |
| **Environment** | Python 3.11, `venv`, `.env` / Streamlit Secrets |

---

## 🧠 Powered by  

- **OpenAI GPT-4o** — trend & styling analysis  
- **The Guardian API** — live fashion journalism  
- **H&M Retail Search (Web)** — ready-to-buy links  
- **Streamlit** — UI & interactivity  
- **Plotly** — data dashboards  
- **ReportLab** — PDF export  

---

## 🚀 Run Locally  

```bash
# 1️⃣ Clone the repository
git clone https://github.com/SheilaGea/Generative_AI_TrendWeaver.git
cd Generative_AI_TrendWeaver

# 2️⃣ Create a virtual environment
python3 -m venv .venv
source .venv/bin/activate  # macOS/Linux
# or .venv\Scripts\activate  # Windows

# 3️⃣ Install dependencies
pip install -r requirements.txt

# 4️⃣ Add your .env file
OPENAI_API_KEY=your_openai_key
GUARDIAN_API_KEY=your_guardian_key

# 5️⃣ Run the Streamlit app
streamlit run app.py

---

##🌈 Streamlit Cloud Deployment

Deployed at trendweaver-sheilagea.streamlit.app

Secrets managed securely via Streamlit → Settings → Secrets

Python version: 3.11

---

 ## 💬 About

## 👩🏻‍💻 Built by:

Sheila Géa — Multidisciplinary Designer & Data Analyst

🌐 sheiladgea.com

💼 linkedin.com/in/sheilagea

📂 github.com/sheilagea

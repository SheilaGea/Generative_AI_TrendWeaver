
import os, sys, re, io
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))
import streamlit as st
import datetime as dt  # for date pickers
import matplotlib.pyplot as plt  # for charts
import plotly.graph_objects as go
import plotly.io as pio
pio.templates.default = "plotly_white"



# Page config early
st.set_page_config(page_title="TrendWeaver", page_icon="👗", layout="wide")



# ---------- Red Titles ----------

st.markdown(
    """
    <style>
    h1, h2, h3 {
        color: #d62828 !important; /* red titles */
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------- Spacing Below Tabs ----------

st.markdown(
    """
    <style>
    div[data-baseweb="tab-list"] {
        margin-bottom: 2rem;  /* space between tabs and content */
    }
    </style>
    """,
    unsafe_allow_html=True,
)

def success_box(text: str):
    st.markdown(f'<div class="tw-success">{text}</div>', unsafe_allow_html=True)



# ---------- Safe imports ----------

try:
    import news_api
    import ai_trend_report as tr
    import ai_stylist as sty
    from export_md import save_report_with_retail_links
    import analytics
except Exception as e:
    st.error("Couldn't import project modules from ./src")
    st.exception(e)
    st.stop()

# Resolve function names safely
make_trend_report = (
    getattr(tr, "make_trend_report", None)
    or getattr(tr, "generate_trend_report", None)
    or getattr(tr, "create_trend_report", None)
)
if not make_trend_report:
    st.error("`ai_trend_report.py` must expose make_trend_report()/generate_/create_")
    st.stop()

make_styling_output = (
    getattr(sty, "make_styling_output", None)
    or getattr(sty, "generate_styling_output", None)
    or getattr(sty, "create_styling_output", None)
)
if not make_styling_output:
    st.error("`ai_stylist.py` must expose make_styling_output()/generate_/create_")
    st.stop()

# ---------- Title & Subtitle ----------

st.markdown('<h1 class="tw-title">TrendWeaver </h1>', unsafe_allow_html=True)
st.markdown(" ")
st.markdown(" ")
st.markdown(" ")


# ----------------------------------------------
# ---------- Sidebar 
# ----------------------------------------------

st.sidebar.header(" ")
st.sidebar.header(" ")
st.sidebar.header("Fashion Trend  &amp;  Styling Assistant")
st.sidebar.header(" ")
mode = st.sidebar.radio("Source", ["Guardian Search", "Paste Article URL"], index=0)
st.sidebar.header(" ")
query = st.sidebar.text_input("Guardian query", value="fashion")
st.sidebar.header(" ")
results_n = st.sidebar.slider("Results to fetch", 1, 10, 3)
st.sidebar.header(" ")
run = st.sidebar.button("Run ▶️")
st.sidebar.header(" ")
persona = ""
market = "sv_se"

# ---------- Session state ----------

ss = st.session_state
if "articles" not in ss: ss.articles = []
if "picked" not in ss: ss.picked = None
if "report_md" not in ss: ss.report_md = ""
if "styling_md" not in ss: ss.styling_md = ""
if "rendered_md_path" not in ss: ss.rendered_md_path = ""
if "gen_in_progress" not in ss: ss.gen_in_progress = False
if "gen_done_for_url" not in ss: ss.gen_done_for_url = None

# ---------- Tabs ----------

tab_how, tab_report, tab_style, tab_dash, tab_about = st.tabs(["How it works", "Trend Report", "Styling Output", "Dashboards", "About"])


# ----------------------------------------------
#  How it works 
# ----------------------------------------------

with tab_how:
    left, spacer, right = st.columns([1, 0.10, 1.5], gap="large")
    with spacer: st.empty()

    with left:
        st.header("📝 How it works:")
        st.markdown("""
1. Use the **sidebar** to select the source:
   - **Guardian Search**: enter a query and click **Run**.
   - **Paste Article URL**: switch the source, paste a public article, click **Run**.
2. Results appear **on the right**.
3. Use the **dropdown at the bottom** of the results to choose an article.
4. The app automatically generates:
   - a **Trend Report** (AI: silhouettes, colors, designers)
   - a **Styling Output** (outfits, palettes, capsule)  
   and fills the **Styling Output** tab with **Ready-to-Buy (H&M)** links.
""")

        # Fashion.jpg below intro
        for p in [
            os.path.join(os.path.dirname(__file__), "assets", "Fashion.jpg"),
            os.path.join(os.path.dirname(__file__), "Fashion.jpg"),
        ]:
            if os.path.exists(p):
                st.image(p, use_container_width=True)
                break

        # Trigger fetch on Run
        if run:
            ss.picked = None; ss.report_md = ""; ss.styling_md = ""; ss.rendered_md_path = ""
            ss.gen_done_for_url = None; ss.gen_in_progress = False
            try:
                if mode == "Guardian Search":
                    with st.spinner("Searching The Guardian…"):
                        ss.articles = news_api.fetch_guardian_fashion(query=query, page_size=results_n)
                    if not ss.articles: st.warning("No results. Try another query.")
                else:
                    ss.articles = []
            except Exception as e:
                st.error("Fetch failed."); st.exception(e)

    with right:
        if mode == "Guardian Search":
            if ss.articles:
                st.header("Results")
                for i, a in enumerate(ss.articles, start=1):
                    st.markdown(f"**{i}. {a['title']}**")
                    st.caption(a["url"])
                    preview = (a["text"][:300] + "…") if len(a["text"]) > 300 else a["text"]
                    st.write(preview)

                options = [f"{i}. {a['title']}" for i, a in enumerate(ss.articles, start=1)]
                choice = st.selectbox("Choose one article", options, index=0)
                if st.button("Select Article"):
                    sel_idx = options.index(choice)
                    ss.picked = ss.articles[sel_idx]
                    ss.report_md = ""; ss.styling_md = ""; ss.rendered_md_path = ""
                    ss.gen_done_for_url = None; ss.gen_in_progress = False
                    success_box(f"Selected: {ss.picked['title']}")
            else:
                st.info("Run a Guardian search from the sidebar to see results here.")
        else:
            st.header("Paste Article URL")
            pasted_url = st.text_input("Public fashion article URL", value="", placeholder="https://…")
            if st.button("Load URL"):
                try:
                    with st.spinner("Fetching and parsing the article…"):
                        a = news_api.article_from_url(pasted_url)
                    if not a.get("text"):
                        st.error("Could not extract text. Try a different public article.")
                    else:
                        ss.picked = a
                        ss.report_md = ""; ss.styling_md = ""; ss.rendered_md_path = ""
                        ss.gen_done_for_url = None; ss.gen_in_progress = False
                        success_box("Article loaded.")
                except Exception as e:
                    st.error("Load failed."); st.exception(e)

    if ss.report_md and ss.styling_md:
        st.success("✅ Your Trend Report and Styling Output are ready! Open the **Trend Report** and **Styling Output** tabs.")

# ---------- Auto-generate (guarded) ----------

def _auto_generate_if_needed():
    if not ss.picked: return
    current_url = ss.picked.get("url") or "(no-url)"
    if ss.gen_done_for_url == current_url and ss.report_md and ss.styling_md: return
    if ss.gen_in_progress: return

    ss.gen_in_progress = True
    try:
        if not ss.report_md:
            with st.spinner("Generating Trend Report…"):
                ss.report_md = make_trend_report(ss.picked["text"], topic_hint=(persona or None))
        if ss.report_md and not ss.styling_md:
            with st.spinner("Generating Styling Output…"):
                ss.styling_md = make_styling_output(ss.report_md, persona=(persona or None))
        if ss.report_md and ss.styling_md and not ss.rendered_md_path:
            try:
                with st.spinner("Generating Final Report..."):
                    out_path = "trend_report.md"
                    save_report_with_retail_links(ss.report_md, ss.styling_md, out_path=out_path, market=market)
                    ss.rendered_md_path = out_path
            except Exception as e:
                st.error("Failed to render Ready-to-Buy links."); st.exception(e)
        if ss.report_md and ss.styling_md:
            ss.gen_done_for_url = current_url
    finally:
        ss.gen_in_progress = False
_auto_generate_if_needed()

# ---------- Helpers ----------

def strip_top_report_heading(md: str) -> str:
    lines = md.splitlines()
    if lines and lines[0].strip().startswith("#"): return "\n".join(lines[1:]).lstrip()
    return md

def md_links_to_html(text: str) -> str:
    return re.sub(r"\[(.+?)\]\((https?://[^\)]+)\)", r'<a href="\\2">\\1</a>', text)

def build_pdf_bytes(styling_md: str, capsule_md: str) -> bytes:
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
        from reportlab.lib.units import cm
    except Exception:
        st.caption("PDF export needs `reportlab` (install with `pip install reportlab`).")
        return b""
    def md_to_paras(md: str):
        lines = md.splitlines(); paras = []; styles = getSampleStyleSheet()
        styles.add(ParagraphStyle(name="RedH", parent=styles["Heading3"], textColor="#D00000"))
        for ln in lines:
            s = ln.strip()
            if s.startswith("## "): paras.append(Paragraph(s[3:], styles["RedH"]))
            elif s.startswith("- "): paras.append(Paragraph("• " + s[2:], styles["BodyText"]))
            elif s == "": paras.append(Spacer(1, 0.2*cm))
            else: paras.append(Paragraph(md_links_to_html(s), styles["BodyText"]))
        return paras
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, title="TrendWeaver Styling")
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="TitleRed", parent=styles["Title"], textColor="#D00000"))
    story = [Paragraph("TrendWeaver — Styling Output", styles["TitleRed"]), Spacer(1, 0.3*cm)]
    for p in md_to_paras(styling_md): story.append(p)
    story += [Spacer(1, 0.5*cm), Paragraph("Ready-to-Buy", styles["Heading2"]), Spacer(1, 0.2*cm)]
    for p in md_to_paras(capsule_md): story.append(p)
    doc.build(story)
    return buf.getvalue()

def extract_palette_color_names(palettes_md: str) -> list[str]:
    """
    Pull color names from a 'Seasonal Palettes' block (ignores HEX).
    Accepts lines like:
      - Lilac — #BDA0E1
      - Deep Teal - #004D4D
      - Black (#000000)
      - Just words (fallback)
    Returns a deduped list of names (capitalized as in the text if possible).
    """
    if not palettes_md:
        return []

    names: list[str] = []
    seen = set()

    # split into SS/AW chunks roughly
    text = palettes_md.replace("—", "-").replace("–", "-")
    for raw in text.splitlines():
        s = raw.strip()
        if not s or s.lower().startswith(("ss (", "aw (", "spring/summer", "autumn/winter")):
            continue

        # remove bullets
        s = re.sub(r'^[\-\*\u2022]\s*', '', s)

        # try Name - #HEX
        m = re.search(r'^(.+?)\s*[-:]\s*#[0-9A-Fa-f]{6}\b', s)
        if not m:
            # try Name (#HEX)
            m = re.search(r'^(.+?)\s*\(\s*#[0-9A-Fa-f]{6}\s*\)', s)
        if m:
            name = m.group(1).strip()
        else:
            # fallback: take the text before any hex code if present
            name = re.split(r'\s*#[0-9A-Fa-f]{6}\b', s)[0].strip()

        if name and name.lower() not in seen:
            seen.add(name.lower())
            names.append(name)

    return names


# ----------------------------------------------
#  Trend Report tab 
# ----------------------------------------------

with tab_report:
    st.header("Trend Report:")

    if ss.report_md:
        c1, c2 = st.columns([1.5, 1])

        with c1:
            st.markdown(strip_top_report_heading(ss.report_md))

        with c2:
            img_url = None
            placeholder_path = None

            # Find a local placeholder if present
            for p in [
                os.path.join(os.path.dirname(__file__), "assets", "no_image.jpg"),
                os.path.join(os.path.dirname(__file__), "no_image.jpg"),
                os.path.join(os.path.dirname(__file__), "assets", "no_image.png"),
                os.path.join(os.path.dirname(__file__), "no_image.png"),
            ]:
                if os.path.exists(p):
                    placeholder_path = p
                    break

            with st.spinner("Loading article image…"):
                # Case 1 — Guardian article dict already carries an image
                if ss.picked and ss.picked.get("image"):
                    img_url = ss.picked["image"]

                # Case 2 — Try to scrape og:image from the page
                elif ss.picked and ss.picked.get("url"):
                    try:
                        import requests, re
                        resp = requests.get(ss.picked["url"], timeout=6)
                        if resp.ok:
                            m = re.search(
                                r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']',
                                resp.text, flags=re.IGNORECASE
                            )
                            if m:
                                img_url = m.group(1)
                    except Exception:
                        pass

            # Render result (URL, then placeholder, then a tiny note)
            if img_url:
                st.image(img_url, caption="From The Guardian", use_container_width=True)
            elif placeholder_path:
                st.image(placeholder_path, caption="Image unavailable", use_container_width=True)
            else:
                st.caption("No image found for this article.")
    else:
        st.info("Use the **How it works** tab to run a search and select an article.")
 




# ----------------------------------------------
#  Styling Output tab 
# ----------------------------------------------

with tab_style:
    st.header("Styling Output:")
    if ss.styling_md:
        # Rename display only
        styling_view = re.sub(r'(?mi)^##\s*Capsule\s*\(10–12 Items\)', '## Capsule', ss.styling_md)

        # Section helpers
        def section(md: str, header: str) -> str:
            m = re.search(rf"(?ms)^##\s+{re.escape(header)}\s*\n(.*?)(?=^\#\#\s+|\Z)", md)
            return m.group(0).strip() if m else ""
        def inner_after_header(md: str, header: str) -> str:
            s = section(md, header); 
            return re.sub(rf'(?mi)^##\s+{re.escape(header)}\s*', '', s, count=1).strip() if s else ""

        combos_md   = inner_after_header(styling_view, "Outfit Combos")
        palettes_md = inner_after_header(styling_view, "Seasonal Palettes")
        capsule_md  = inner_after_header(styling_view, "Capsule")

        # Outfit Combos + image
        st.subheader("👗 Outfit Combos")
        c1, c2 = st.columns([1.2, 0.8], gap="large")
        with c1:
            st.markdown(combos_md if combos_md else "_No combos found._")
        with c2:
            for p in [
                os.path.join(os.path.dirname(__file__), "assets", "Styling.jpg"),
                os.path.join(os.path.dirname(__file__), "Styling.jpg"),
                os.path.join(os.path.dirname(__file__), "assets", "Styling.png"),
                os.path.join(os.path.dirname(__file__), "Styling.png"),
            ]:
                if os.path.exists(p):
                    st.image(p, use_container_width=True); break

        st.markdown("---")

        # Seasonal Palettes (text left, swatch grid right)

        st.subheader("🎨 Seasonal Palettes")
        p1, p2 = st.columns([1.2, 1.2], gap="large")
        with p1:
            st.markdown(palettes_md if palettes_md else "_No palette found._")

        # -------- Robust palette split + parse --------
        def split_palettes_block(md_text: str):
            """
            Split a Seasonal Palettes block into SS and AW.
            Works even if headings are inline or formatting is loose.
            """
            if not md_text:
                return "", ""

            orig = md_text
            # Flatten to reliably find 'AW' regardless of punctuation/spacing
            flat = orig.replace("—", "-").replace("–", "-")
            flat = re.sub(r"\s+", " ", flat)

            # Tolerant AW detector: finds 'AW' optionally followed by '(Autumn/Winter)'
            m_aw = re.search(r"\bAW\b(?:\s*\(.*?Autumn.*?Winter.*?\))?", flat, flags=re.IGNORECASE)

            if m_aw:
                # Find 'AW' position back in the original text (case-insensitive)
                m2 = re.search(r"\baw\b", orig, flags=re.IGNORECASE)
                aw_start = m2.start() if m2 else len(orig)
                ss_block = orig[:aw_start].strip()
                aw_block = orig[aw_start:].strip()
            else:
                ss_block = orig.strip()
                aw_block = ""

            # Ensure hex codes end lines to help the line-based parser
            ss_block = re.sub(r"(#[0-9A-Fa-f]{6})\b", r"\1\n", ss_block)
            aw_block = re.sub(r"(#[0-9A-Fa-f]{6})\b", r"\1\n", aw_block)
            return ss_block, aw_block

        def parse_palette_lines(block: str):
            """
            Return list of (name, HEX) pairs.
            Accepts:
              - 'Name — #HEX'  |  'Name - #HEX'  |  'Name: #HEX'
              - 'Name (#HEX)'
              - bare '#HEX'
            """
            items = []
            if not block:
                return items

            for raw in block.splitlines():
                s = raw.strip()
                if not s:
                    continue

                # Remove bullet markers -, *, •
                s = re.sub(r'^[\-\*\•]\s*', '', s)

                # Name — #HEX | Name - #HEX | Name: #HEX
                m = re.search(r'^(?P<name>[^#\(\n]+?)\s*(?:[—–\-:])\s*#(?P<hex>[0-9A-Fa-f]{6})\b', s)
                if not m:
                    # Name (#HEX)
                    m = re.search(r'^(?P<name>[^#\(\n]+?)\s*\(\s*#(?P<hex>[0-9A-Fa-f]{6})\s*\)', s)

                if m:
                    name = m.group('name').strip(" \t:—–-")
                    hexcode = m.group('hex').upper()
                    items.append((name, hexcode))
                    continue

                # Fallback: bare #HEX
                m2 = re.search(r'#([0-9A-Fa-f]{6})\b', s)
                if m2:
                    items.append(("Color", m2.group(1).upper()))

            return items

        ss_block, aw_block = split_palettes_block(palettes_md)
        ss_items = parse_palette_lines(ss_block)
        aw_items = parse_palette_lines(aw_block)

        # Render swatch grids (swatch above, name below)
        def render_palette_grid(items, title):
            if not items:
                st.caption(f"_No {title.split()[0]} colors parsed._"); return
            st.markdown(f"**{title}**")
            pieces = []
            pieces.append('<div style="display:flex;flex-wrap:wrap;gap:22px 36px;align-items:flex-start;">')
            for name, hexcode in items:
                pieces.append(
                    '<div style="display:flex;flex-direction:column;align-items:center;width:110px;">'
                    f'<div style="width:56px;height:40px;background-color:#{hexcode};border-radius:6px;border:1px solid #aaa;"></div>'
                    f'<div style="text-align:center;margin-top:6px;font-weight:600;">{name}</div>'
                    '</div>'
                )
            pieces.append('</div>')
            st.markdown("".join(pieces), unsafe_allow_html=True)

        with p2:
            render_palette_grid(ss_items, "Spring/Summer")
            st.markdown("&nbsp;", unsafe_allow_html=True)
            render_palette_grid(aw_items, "Autumn/Winter")

        st.markdown("---")

        # Capsule + image

        st.subheader("🧥 Capsule")
        cap1, cap2 = st.columns([1.2, 0.8], gap="large")
        with cap1: st.markdown(capsule_md if capsule_md else "_No capsule found._")
        with cap2:
            for p in [
                os.path.join(os.path.dirname(__file__), "assets", "Capsule.png"),
                os.path.join(os.path.dirname(__file__), "Capsule.png"),
            ]:
                if os.path.exists(p):
                    st.image(p, use_container_width=True); break

        # Ready-to-Buy (from exported MD)
        # ---- Show only Ready-to-Buy from exported MD (if present) ----
        st.markdown("---")
        embedded_capsule_md = ""
        def extract_ready_to_buy(md_text: str) -> str:
            """
            Find a '## Ready-to-Buy' section in markdown, tolerant of:
            - 'Ready-to-Buy', 'Ready – to – Buy', 'Ready — to — Buy', 'Ready to Buy'
            - extra suffix like '(H&M)' or other text on the same line
            - case-insensitive
            Returns the whole section starting at the header down to (but not including) the next '## '.
            """
            # Accept hyphen/en dash/em dash/space as separators between words
            sep = r"(?:\s*[-–—]\s*|\s+)"
            header_pat = rf"(?im)^##\s+ready{sep}to{sep}buy(?:[^\n]*)?\s*$"

            # Find header line position
            m = re.search(header_pat, md_text)
            if not m:
                return ""  # not found

            start = m.start()
            # Slice from header to end, then stop at next '## ' header (or EOF)
            tail = md_text[start:]
            m2 = re.search(r"(?m)^\s*##\s+", tail[1:])  # search after first char to avoid matching same header
            end = (start + 1 + m2.start()) if m2 else len(md_text)
            return md_text[start:end].strip()

        if ss.rendered_md_path and os.path.exists(ss.rendered_md_path):
            try:
                with open(ss.rendered_md_path, "r", encoding="utf-8") as f:
                    exported = f.read()
                embedded_capsule_md = extract_ready_to_buy(exported)
                if embedded_capsule_md:
                    st.markdown(embedded_capsule_md)
                else:
                    st.info("No **Ready-to-Buy** section found in exported markdown.")
            except Exception as e:
                st.error("Could not display Ready-to-Buy.")
                st.exception(e)


        # ----- Export PDF ------   
        
        st.markdown("---"); st.subheader("📥 Export")
        pdf_bytes = build_pdf_bytes(styling_view, embedded_capsule_md or "")
        if pdf_bytes:
            st.download_button("Download PDF", data=pdf_bytes, file_name="TrendWeaver_Styling.pdf", mime="application/pdf")
        else:
            st.caption("PDF export not available (install `reportlab`).")
    else:
        st.info("Use the **How it works** tab to run a search and select an article. The Styling Output will appear here automatically.")


# ----------------------------------------------
#  Dashboards tab 
# ----------------------------------------------
with tab_dash:
    st.header("Dashboards:")

    # ---------------- Color Buzz — Top Colors Mentioned ----------------
    st.subheader("📊 Color Buzz")

    # Date range JUST for Color Buzz
    from datetime import date, timedelta
    cb_col1, cb_col2 = st.columns(2)
    with cb_col1:
        cb_from_date = st.date_input("From (Color Buzz only)", date.today() - timedelta(days=90), key="cb_from")
    with cb_col2:
        cb_to_date = st.date_input("To (Color Buzz only)", date.today(), key="cb_to")

    dash_query = st.text_input(
        "Guardian keyword filter (Color Buzz)",
        value="fashion color",
        help="Try: 'runway', 'autumn winter', 'street style'…",
        key="cb_query",
    )
    max_articles = st.slider("Max articles", 50, 500, 150, key="cb_max")
    run_colorbuzz = st.button("Run Color Buzz", key="cb_run")

    if run_colorbuzz:
        try:
            with st.spinner("Fetching Guardian articles…"):
                texts = analytics.guardian_texts(
                    query=dash_query,
                    from_date=str(cb_from_date),
                    to_date=str(cb_to_date),
                    max_articles=int(max_articles),
                    section="fashion",
                )

            if not texts:
                st.warning("No articles found for this query.")
            else:
                from collections import Counter
                import re

                words = re.findall(r"\b[A-Za-z]+\b", " ".join(texts).lower())
                common_colors = [w for w in words if w in [
                    "red","blue","black","white","green","beige","pink","grey","brown","yellow","purple","orange"
                ]]
                counts = Counter(common_colors).most_common(10)

                if counts:
                    names, values = zip(*counts)

                    # Map each color name to its visual color
                    color_map = {
                        "red": "#D00000",
                        "blue": "#1E90FF",
                        "black": "#333333",
                        "white": "#E0E0E0",
                        "green": "#228B22",
                        "beige": "#F5F5DC",
                        "pink": "#FF69B4",
                        "grey": "#A9A9A9",
                        "brown": "#8B4513",
                        "yellow": "#FFD700",
                        "purple": "#800080",
                        "orange": "#FFA500",
                        # extras if they appear in text
                        "lilac": "#D8B2E2",
                        "teal": "#007C92",
                        "mint": "#98FF98",
                        "olive": "#556B2F",
                        "charcoal": "#4B4B4D",
                        "rust": "#B65A2D",
                    }
                    bar_colors = [color_map.get(name.lower(), "#D00000") for name in names]

                    fig = go.Figure([go.Bar(
                        x=names,
                        y=values,
                        marker_color=bar_colors,
                        hovertemplate="%{x}: %{y} mentions<extra></extra>"
                    )])
                    fig.update_layout(
                        title="Top Colors in Fashion Articles",
                        xaxis_title="Color",
                        yaxis_title="Mentions",
                        template="plotly_white",
                        margin=dict(l=40, r=20, t=60, b=40),
                    )
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info("No color terms detected in these articles.")
        except Exception as e:
            st.error("Color Buzz failed.")
            st.exception(e)

    st.divider()


    # ---------------- Trend Detector — Volume Over Time ----------------
    st.subheader("📊 Trend Detector")

    # Default Trend Detector query = Color Buzz query if set
    default_td_query = st.session_state.get("cb_query", "fashion")
    trend_query = st.text_input(
        "Guardian keyword filter (Trend Detector)",
        value=default_td_query,
        help="Examples: fashion week, sustainable, blazer, H&M",
        key="td_query",
    )

    # Only bucket selector (no button, no checkbox)
    bucket = st.radio("Bucket", ["Weekly", "Daily"], horizontal=True, index=0, key="td_bucket")

    def _run_trend_detector():
        try:
            # Always fetch a large, fixed window (last 365 days)
            from datetime import date, timedelta
            td_to = date.today()
            td_from = td_to - timedelta(days=365)

            with st.spinner("Computing article volume over time…"):
                series = analytics.guardian_timeseries(
                    query=trend_query,
                    from_date=str(td_from),
                    to_date=str(td_to),
                    section="fashion",
                    bucket=("W" if bucket == "Weekly" else "D"),
                    max_articles=1000,
                )

            if not series:
                st.warning("No data found for this window/query.")
                return

            x_dates = [d for d, c in series]
            y_counts = [c for d, c in series]

            total_articles = sum(y_counts)
            peak_idx = max(range(len(y_counts)), key=lambda i: y_counts[i])
            peak_date = x_dates[peak_idx]
            peak_count = y_counts[peak_idx]
            avg_count = round(total_articles / max(len(y_counts), 1), 2)

            k1, k2, k3 = st.columns(3)
            k1.metric("Total articles", f"{total_articles}")
            k2.metric("Peak period", f"{peak_count}", help=str(peak_date))
            k3.metric(f"Avg per {bucket.lower()}", f"{avg_count}")

            # Interactive line chart
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=x_dates, y=y_counts,
                mode="lines+markers",
                name="Articles",
                line=dict(color="#D00000", width=3),
                marker=dict(color="#D00000", size=6),
                hovertemplate="Date: %{x}<br>Articles: %{y}<extra></extra>"
            ))

            buttons = [
                dict(count=30,  label="1m", step="day",  stepmode="backward"),
                dict(count=90,  label="3m", step="day",  stepmode="backward"),
                dict(count=180, label="6m", step="day",  stepmode="backward"),
                dict(step="all", label="All"),
            ]

            fig.update_layout(
                title=dict(
                    text=f"Guardian Fashion — {trend_query or 'all'} ({bucket})",
                    x=0.01, xanchor="left",
                    y=0.98, yanchor="top",
                    pad=dict(b=10)
                ),
                xaxis=dict(
                    rangeselector=dict(
                        buttons=buttons,
                        y=1.20,
                        yanchor="top"
                    ),
                    rangeslider=dict(visible=True),
                    type="date"
                ),
                yaxis_title="Articles",
                xaxis_title="Time",
                margin=dict(l=40, r=20, t=90, b=40),
                hovermode="x unified",
                template="plotly_white",
            )

            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": True})
            st.success("✅ Trend Detector ready! Use the range slider and buttons to explore.")
        except Exception as e:
            st.error("Trend Detector failed.")
            st.exception(e)

    # Always auto-run on page load or input change
    _run_trend_detector()



# ----------------------------------------------
#  About tab 
# ----------------------------------------------

with tab_about:
    st.header("About TrendWeaver:")  
    col_at1, col_at2 = st.columns([1.2, 0.8], gap="large")
    with col_at1:            
        st.markdown("""

        **TrendWeaver** transforms real-world fashion journalism into **actionable insights** and **style inspiration**.  
        It uses AI to analyze runway coverage, designer interviews, and cultural signals — translating them into clear **trend reports**, **outfit ideas**, and **seasonal palettes** you can actually wear.  

        Designed for **fashion creatives, stylists, and data-driven trend lovers**, TrendWeaver blends **AI analysis**, **storytelling**, and **retail context** to bridge the gap between **editorial trends** and **everyday style**.

        """)

    with col_at2:
            for p in [
                os.path.join(os.path.dirname(__file__), "assets", "about.jpg"),
                os.path.join(os.path.dirname(__file__), "about.jpg"),
            ]:
                if os.path.exists(p):
                    st.image(p, use_container_width=True); break
                
    st.markdown("---")
               

    st.subheader("🧠 **Powered by:**")
    st.markdown("""
    - **OpenAI GPT-4o** — for fashion trend and styling analysis  
    - **The Guardian Open Platform API** — for live fashion journalism and keyword analytics  
    - **H&M Retail Search (Web)** — for ready-to-buy product matching  
    - **Plotly** — for interactive data visualizations in dashboards   
    - **Streamlit** — for the web interface and user interaction  
    - **ReportLab** — for PDF export  
    """)

    st.markdown("---")
    

    st.header("👩🏻‍💻 **Built by:** ")

    st.subheader("Sheila Géa")
    st.markdown("""
    Multidisciplinary Designer & Data Analyst  

    🌐 [sheiladgea.com](https://www.sheiladgea.com/)  
    💼 [linkedin.com/in/sheilagea](https://www.linkedin.com/in/sheilagea)  
    📂 [github.com/sheilagea](https://github.com/sheilagea)
    """)


st.markdown("---")
st.markdown("Built by **Sheila Géa**.")

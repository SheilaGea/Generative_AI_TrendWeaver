import os
from dotenv import load_dotenv
from news_api import article_from_url, fetch_guardian_fashion
from ai_trend_report import generate_trend_report
from ai_stylist import generate_styling
from export_md import save_report_with_retail_links



def main():
    load_dotenv()

    print("\nTrendWeaver — Get article text")
    print("1) Paste a public fashion article URL (scrape)")
    print("2) Search The Guardian Fashion via API (free key)")
    choice = input("> Choose 1 or 2: ").strip()

    if choice == "1":
        print("\n🔗 Paste a public fashion article URL:")
        url = input("> ").strip()
        if not url.startswith("http"):
            print("Please paste a valid URL starting with http or https.")
            return
        print("\n📰 Fetching and parsing article...")
        article = article_from_url(url)
        if not article["text"]:
            print("Could not extract text from this page. Try a different public article.")
            return
        preview = article["text"][:500]
        print(f"\n✅ Extracted from: {article['url']}\n\n{preview}{'...' if len(article['text'])>500 else ''}")

        go = input("\n✨ Generate Trend Report from this article? (y/n): ").strip().lower()
        if go == "y":
            hint = input("Optional topic hint (press Enter to skip): ").strip() or None
            print("\n🧵 Generating Trend Report with OpenAI...")
            report = generate_trend_report(article["text"], hint=hint)
            print("\n" + report)

            go_style = input("\n👗 Generate Styling Output (outfits, palettes, capsule)? (y/n): ").strip().lower()
            if go_style == "y":
                persona = input("Optional persona (e.g., 'minimalist professional'; Enter to skip): ").strip() or None
                print("\n🎨 Generating Styling Output...")
                styling = generate_styling(report, persona=persona)
                print("\n" + styling)

    elif choice == "2":
        query = input("\n🔎 Guardian query (press Enter for 'fashion'): ").strip() or "fashion"
        print("\n🗞️ Searching The Guardian Fashion API...")
        articles = fetch_guardian_fashion(query=query, page_size=3)
        if not articles:
            print("No results returned. Try a different query.")
            return

        print(f"\n✅ Found {len(articles)} article(s):\n")
        for i, a in enumerate(articles, start=1):
            preview = a["text"][:300].replace("\n", " ")
            print(f"{i}) {a['title']}\n   {a['url']}\n   Preview: {preview}{'...' if len(a['text'])>300 else ''}\n")

        sel = input("Pick an article number to analyze (or press Enter to cancel): ").strip()
        if not sel:
            return
        try:
            idx = int(sel) - 1
            article = articles[idx]
        except Exception:
            print("Invalid choice.")
            return

        hint = input("Optional topic hint (e.g., 'Paris SS25 colors'; Enter to skip): ").strip() or None
        print("\n🧵 Generating Trend Report with OpenAI...")
        report = generate_trend_report(article["text"], hint=hint)
        print("\n" + report)

        go_style = input("\n👗 Generate Styling Output (outfits, palettes, capsule)? (y/n): ").strip().lower()
        if go_style == "y":
            persona = input("Optional persona (e.g., 'minimalist professional'; Enter to skip): ").strip() or None
            print("\n🎨 Generating Styling Output...")
            styling = generate_styling(report, persona=persona)
            print("\n" + styling)

            save = input("\n💾 Save report with H&M links to Markdown file? (y/n): ").strip().lower()
            if save == "y":
                from export_md import save_report_with_retail_links
                # Swedish site (works well): 'sv_se'; change if needed ('en_gb', 'en_us', etc.)
                save_report_with_retail_links(report, styling, out_path="trend_report.md", market="sv_se")


    else:
        print("Please choose 1 or 2.")

if __name__ == "__main__":
    main()

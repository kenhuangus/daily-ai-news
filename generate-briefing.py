#!/usr/bin/env python3
"""
Daily News Briefing Generator
Fetches news from Google News RSS and generates a professional HTML briefing.
"""

import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

# Configuration
NEWS_SOURCES = [
    "https://news.google.com/rss?hl=en-US&gl=US&ceid=US:en",
    "https://news.google.com/rss/search?q=AI+OR+artificial+intelligence+when:1d&hl=en-US&gl=US&ceid=US:en",
]

TEMPLATE_FILE = Path(__file__).parent / "templates" / "briefing-template.html"
OUTPUT_FILE = Path(__file__).parent / "latest.html"
HEADLINES_FILE = Path(__file__).parent / "today-headlines.json"

def fetch_rss(url):
    """Fetch RSS feed using curl."""
    try:
        result = subprocess.run(
            ["curl", "-s", "--max-time", "30", url],
            capture_output=True,
            text=True,
            timeout=35
        )
        return result.stdout
    except Exception as e:
        print(f"Error fetching {url}: {e}")
        return ""

def extract_titles(xml_content):
    """Extract titles from RSS XML."""
    titles = re.findall(r'<title>(.*?)</title>', xml_content, re.DOTALL)
    # Remove the channel title (first one) and clean up
    titles = titles[1:] if titles else []
    return [t.strip() for t in titles if t.strip() and not t.startswith('"')]

def categorize_news(titles):
    """Simple categorization based on keywords."""
    categories = {
        "AI & Technology": [],
        "Politics & Government": [],
        "Business & Markets": [],
        "World & International": [],
        "Science & Health": []
    }

    ai_keywords = ["ai", "artificial intelligence", "openai", "anthropic", "google", "microsoft", "tech", "software", "芯片"]
    politics_keywords = ["congress", "senate", "president", "government", "white house", "election", "vote", "bill", "law"]
    business_keywords = ["market", "stock", "economy", "business", "company", "earnings", "financial", "investment"]
    world_keywords = ["ukraine", "russia", "china", "israel", "iran", "international", "global", "war", "peace"]
    science_keywords = ["science", "research", "study", "health", "medical", "doctor", "hospital", "vaccine"]

    for title in titles:
        title_lower = title.lower()

        if any(kw in title_lower for kw in ai_keywords):
            categories["AI & Technology"].append(title)
        elif any(kw in title_lower for kw in politics_keywords):
            categories["Politics & Government"].append(title)
        elif any(kw in title_lower for kw in business_keywords):
            categories["Business & Markets"].append(title)
        elif any(kw in title_lower for kw in world_keywords):
            categories["World & International"].append(title)
        elif any(kw in title_lower for kw in science_keywords):
            categories["Science & Health"].append(title)
        else:
            # Default to AI & Technology if unclear
            categories["AI & Technology"].append(title)

    # Limit to top 3 per category
    return {k: v[:3] for k, v in categories.items() if v}

def generate_html(categories):
    """Generate HTML from template and categories."""
    if not TEMPLATE_FILE.exists():
        print(f"Error: Template file not found: {TEMPLATE_FILE}")
        sys.exit(1)

    with open(TEMPLATE_FILE, 'r', encoding='utf-8') as f:
        template = f.read()

    today = datetime.now().strftime("%B %d, %Y")
    date_short = datetime.now().strftime("%Y-%m-%d")

    # Generate sections
    sections_html = ""
    for i, (category, headlines) in enumerate(categories.items(), 1):
        if not headlines:
            continue

        cards_html = ""
        for headline in headlines:
            cards_html += f"""
      <div class="card">
        <h3>{headline}</h3>
        <div class="badge"><span class="date">{today}</span></div>
      </div>"""

        sections_html += f"""
  <section class="theme" id="section-{i}">
    <div class="theme-head">
      <span class="no">Theme {i}</span>
      <h2>{category}</h2>
    </div>
    {cards_html}
  </section>"""

    # Replace placeholders in template
    html = template.replace("{{DATE}}", today)
    html = html.replace("{{DATE_SHORT}}", date_short)
    html = html.replace("{{SECTIONS}}", sections_html)
    html = html.replace("{{TOTAL_STORIES}}", str(sum(len(v) for v in categories.values())))

    return html

def main():
    print("🚀 Generating daily news briefing...")

    # Fetch news from all sources
    all_titles = []
    for url in NEWS_SOURCES:
        print(f"📡 Fetching: {url}")
        xml = fetch_rss(url)
        titles = extract_titles(xml)
        all_titles.extend(titles)
        print(f"   Found {len(titles)} headlines")

    # Remove duplicates while preserving order
    seen = set()
    unique_titles = []
    for title in all_titles:
        if title not in seen:
            seen.add(title)
            unique_titles.append(title)

    print(f"📰 Total unique headlines: {len(unique_titles)}")

    if not unique_titles:
        print("❌ No headlines found. Aborting.")
        sys.exit(1)

    # Categorize
    print("🏷️  Categorizing news...")
    categories = categorize_news(unique_titles)

    # Generate HTML
    print("🎨 Generating HTML...")
    html = generate_html(categories)

    # Write output
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        f.write(html)

    print(f"✅ Briefing generated: {OUTPUT_FILE}")

    # Save headlines for database check
    with open(HEADLINES_FILE, 'w', encoding='utf-8') as f:
        json.dump(unique_titles[:15], f, indent=2, ensure_ascii=False)

    print(f"✅ Headlines saved: {HEADLINES_FILE}")

if __name__ == "__main__":
    main()
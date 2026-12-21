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

# Configuration - Focus on agentic AI news only
NEWS_SOURCES = [
    "https://news.google.com/rss/search?q=%22agentic+AI%22+OR+%22AI+agent%22+OR+%22autonomous+agent%22+OR+%22multi-agent%22+when:1d&hl=en-US&gl=US&ceid=US:en",
    "https://news.google.com/rss/search?q=OpenAI+agent+OR+Anthropic+agent+OR+Claude+agent+when:1d&hl=en-US&gl=US&ceid=US:en",
    "https://news.google.com/rss/search?q=%22AI+agent%22+autonomy+OR+%22agent+framework%22+OR+%22agent+orchestration%22+when:1d&hl=en-US&gl=US&ceid=US:en",
]

TEMPLATE_FILE = Path(__file__).parent / "templates" / "briefing-template.html"
OUTPUT_FILE = Path(__file__).parent / "latest.html"
ARCHIVE_DIR = Path(__file__).parent / "archive"
HEADLINES_FILE = Path(__file__).parent / "today-headlines.json"
RETENTION_DAYS = 60  # Keep 60 days of history

def fetch_rss(url):
    """Fetch RSS feed using curl."""
    try:
        result = subprocess.run(
            ["curl", "-s", "--max-time", "30", url],
            capture_output=True,
            timeout=35
        )
        # Decode with UTF-8, ignoring errors for problematic characters
        return result.stdout.decode('utf-8', errors='ignore')
    except Exception as e:
        print(f"Error fetching {url}: {e}")
        return ""

def extract_titles_and_links(xml_content):
    """Extract titles and links from RSS XML."""
    # Extract titles
    titles = re.findall(r'<title>(.*?)</title>', xml_content, re.DOTALL)
    # Remove the channel title (first one) and clean up
    titles = titles[1:] if titles else []
    titles = [t.strip() for t in titles if t.strip() and not t.startswith('"')]

    # Extract links
    links = re.findall(r'<link>(.*?)</link>', xml_content, re.DOTALL)
    links = links[1:] if links else []  # Remove channel link
    links = [l.strip() for l in links if l.strip()]

    # Pair titles with links (some RSS feeds may have fewer links than titles)
    results = []
    for i, title in enumerate(titles):
        link = links[i] if i < len(links) else ""
        results.append({"title": title, "link": link})

    return results

def categorize_news(news_items):
    """Simple categorization based on keywords. Returns list of items with title and link."""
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

    for item in news_items:
        title = item["title"]
        title_lower = title.lower()

        if any(kw in title_lower for kw in ai_keywords):
            categories["AI & Technology"].append(item)
        elif any(kw in title_lower for kw in politics_keywords):
            categories["Politics & Government"].append(item)
        elif any(kw in title_lower for kw in business_keywords):
            categories["Business & Markets"].append(item)
        elif any(kw in title_lower for kw in world_keywords):
            categories["World & International"].append(item)
        elif any(kw in title_lower for kw in science_keywords):
            categories["Science & Health"].append(item)
        else:
            # Default to AI & Technology if unclear
            categories["AI & Technology"].append(item)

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
    for i, (category, news_items) in enumerate(categories.items(), 1):
        if not news_items:
            continue

        cards_html = ""
        for item in news_items:
            title = item["title"]
            link = item.get("link", "")

            # Make title a clickable link if link exists
            if link:
                title_html = f'<a href="{link}" target="_blank">{title}</a>'
            else:
                title_html = title

            cards_html += f"""
      <div class="news-card">
        <h3>{title_html}</h3>
        <div class="meta">
          <span class="badge">{category}</span>
          <span>{today}</span>
        </div>
      </div>"""

        sections_html += f"""
  <div class="section-header" id="section-{i}">
    <div class="container">
      <h2><span class="category-num">{i}</span>{category}</h2>
    </div>
  </div>
  <div class="news-grid">
    {cards_html}
  </div>"""

    # Replace placeholders in template
    html = template.replace("{{DATE}}", today)
    html = html.replace("{{DATE_SHORT}}", date_short)
    html = html.replace("{{SECTIONS}}", sections_html)
    html = html.replace("{{TOTAL_STORIES}}", str(sum(len(v) for v in categories.values())))

    return html

def save_to_archive(html, date_short):
    """Save HTML to archive with date-based filename."""
    ARCHIVE_DIR.mkdir(exist_ok=True)
    archive_file = ARCHIVE_DIR / f"briefing-{date_short}.html"
    with open(archive_file, 'w', encoding='utf-8') as f:
        f.write(html)
    print(f"Archived: {archive_file}")
    return archive_file

def generate_archive_index():
    """Generate an HTML index page listing all archived briefings."""
    if not ARCHIVE_DIR.exists():
        return

    # Get all archived briefing files
    archive_files = sorted(ARCHIVE_DIR.glob("briefing-*.html"), reverse=True)

    # Build index HTML
    index_html = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Agentic AI News Archive</title>
<style>
  :root {
    --ink: #0f172a;
    --body: #334155;
    --muted: #64748b;
    --accent: #2563eb;
    --accent-soft: #eff6ff;
    --line: #e2e8f0;
    --bg: #f6f8fb;
    --card: #ffffff;
  }
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body {
    font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, Roboto, "Helvetica Neue", Arial, sans-serif;
    background: var(--bg);
    color: var(--body);
    line-height: 1.6;
    font-size: 24px;
  }
  .container { max-width: 980px; margin: 0 auto; padding: 0 24px; }
  .hero {
    background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 100%);
    color: #fff;
    padding: 48px 0 36px;
  }
  .hero h1 { font-size: 64px; line-height: 1.15; font-weight: 800; }
  .hero p { font-size: 28px; color: #cbd5e1; margin-top: 12px; }
  .archive-list { margin: 36px 0; }
  .archive-item {
    background: var(--card);
    border: 1px solid var(--line);
    border-radius: 12px;
    padding: 20px 24px;
    margin-bottom: 16px;
    box-shadow: 0 1px 2px rgba(15,23,42,0.04);
    transition: transform .2s, box-shadow .2s;
  }
  .archive-item:hover {
    transform: translateY(-2px);
    box-shadow: 0 4px 12px rgba(15,23,42,0.1);
  }
  .archive-item a {
    color: var(--accent);
    text-decoration: none;
    font-size: 28px;
    font-weight: 700;
  }
  .archive-item a:hover { text-decoration: underline; }
  .archive-date { color: var(--muted); font-size: 20px; margin-top: 8px; }
  .back-link {
    display: inline-block;
    margin: 24px 0;
    color: var(--accent);
    text-decoration: none;
    font-size: 24px;
    font-weight: 600;
  }
  .back-link:hover { text-decoration: underline; }
</style>
</head>
<body>
<header class="hero">
  <div class="container">
    <h1>📰 Agentic AI News Archive</h1>
    <p>Browse past daily briefings (last 60 days)</p>
  </div>
</header>
<main class="container">
  <a href="../latest.html" class="back-link">← Back to Today's Briefing</a>
  <div class="archive-list">
"""

    for archive_file in archive_files:
        # Extract date from filename (briefing-2026-12-21.html)
        date_str = archive_file.stem.replace("briefing-", "")
        try:
            date_obj = datetime.strptime(date_str, "%Y-%m-%d")
            display_date = date_obj.strftime("%B %d, %Y")
        except:
            display_date = date_str

        index_html += f"""
    <div class="archive-item">
      <a href="{archive_file.name}">Agentic AI News - {display_date}</a>
      <div class="archive-date">Published: {display_date}</div>
    </div>"""

    index_html += """
  </div>
</main>
</body>
</html>"""

    # Write index file
    index_file = ARCHIVE_DIR / "index.html"
    with open(index_file, 'w', encoding='utf-8') as f:
        f.write(index_html)

    print(f"Archive index generated: {index_file}")

def cleanup_old_archives():
    """Remove archived files older than RETENTION_DAYS."""
    if not ARCHIVE_DIR.exists():
        return

    cutoff_date = datetime.now() - __import__('datetime').timedelta(days=RETENTION_DAYS)
    removed_count = 0

    for archive_file in ARCHIVE_DIR.glob("briefing-*.html"):
        # Extract date from filename
        date_str = archive_file.stem.replace("briefing-", "")
        try:
            file_date = datetime.strptime(date_str, "%Y-%m-%d")
            if file_date < cutoff_date:
                archive_file.unlink()
                removed_count += 1
                print(f"Removed old archive: {archive_file.name}")
        except:
            pass  # Skip files with invalid dates

    if removed_count > 0:
        print(f"Cleaned up {removed_count} old archives (keeping last {RETENTION_DAYS} days)")
    else:
        print(f"No old archives to clean up")

def main():
    print("Generating daily agentic AI news briefing...")

    # Fetch news from all sources
    all_news = []
    for url in NEWS_SOURCES:
        print(f"Fetching: {url}")
        xml = fetch_rss(url)
        news_items = extract_titles_and_links(xml)
        all_news.extend(news_items)
        print(f"   Found {len(news_items)} headlines")

    # Remove duplicates while preserving order (by title)
    seen = set()
    unique_news = []
    for item in all_news:
        if item["title"] not in seen:
            seen.add(item["title"])
            unique_news.append(item)

    print(f"Total unique headlines: {len(unique_news)}")

    if not unique_news:
        print("ERROR: No headlines found. Aborting.")
        sys.exit(1)

    # Categorize
    print("Categorizing news...")
    categories = categorize_news(unique_news)

    # Generate HTML
    print("Generating HTML...")
    html = generate_html(categories)

    # Write output (latest.html)
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        f.write(html)

    print(f"Briefing generated: {OUTPUT_FILE}")

    # Save to archive
    date_short = datetime.now().strftime("%Y-%m-%d")
    save_to_archive(html, date_short)

    # Generate archive index
    generate_archive_index()

    # Clean up old archives
    cleanup_old_archives()

    # Save headlines for database check (just titles)
    headlines = [item["title"] for item in unique_news[:15]]
    with open(HEADLINES_FILE, 'w', encoding='utf-8') as f:
        json.dump(headlines, f, indent=2, ensure_ascii=False)

    print(f"Headlines saved: {HEADLINES_FILE}")

if __name__ == "__main__":
    main()
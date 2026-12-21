#!/usr/bin/env python3
"""
Daily News Briefing Generator
Fetches news from Google News RSS and generates a professional HTML briefing.
"""

import json
import re
import subprocess
import sys
import urllib.parse
from datetime import datetime
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import hashlib

# Configuration - Focus on agentic AI news across multiple domains
NEWS_SOURCES = [
    # Core agentic AI
    "https://news.google.com/rss/search?q=%22agentic+AI%22+OR+%22AI+agent%22+when:1d&hl=en-US&gl=US&ceid=US:en",
    # Agentic AI Security
    "https://news.google.com/rss/search?q=%22AI+agent+security%22+OR+%22agentic+AI+security%22+when:1d&hl=en-US&gl=US&ceid=US:en",
    # Physical AI & Humanoid Robots
    "https://news.google.com/rss/search?q=%22physical+AI%22+OR+%22humanoid+robot%22+AI+when:1d&hl=en-US&gl=US&ceid=US:en",
    # AI for Science
    "https://news.google.com/rss/search?q=%22AI+agent%22+science+discovery+OR+%22AI+research%22+agent+when:1d&hl=en-US&gl=US&ceid=US:en",
    # AI Economic Impact & Commerce
    "https://news.google.com/rss/search?q=%22AI+agent%22+economy+OR+%22agent+commerce%22+OR+%22AI+economic%22+when:1d&hl=en-US&gl=US&ceid=US:en",
    # Enterprise & Payment
    "https://news.google.com/rss/search?q=%22agentic+enterprise%22+OR+%22AI+payment%22+OR+%22agentic+payment%22+when:1d&hl=en-US&gl=US&ceid=US:en",
    # Finance & Health
    "https://news.google.com/rss/search?q=%22AI+agent%22+finance+OR+%22AI+agent%22+healthcare+when:1d&hl=en-US&gl=US&ceid=US:en",
    # Education & Retail
    "https://news.google.com/rss/search?q=%22AI+agent%22+education+OR+%22AI+agent%22+retail+when:1d&hl=en-US&gl=US&ceid=US:en",
    # Personal Agents (Muse, Grok bot, Dots, Instinct, etc.)
    "https://news.google.com/rss/search?q=%22personal+agent%22+OR+%22AI+assistant%22+OR+%22Muse+AI%22+OR+%22Grok+bot%22+when:1d&hl=en-US&gl=US&ceid=US:en",
    "https://news.google.com/rss/search?q=%22Dots+AI%22+OR+%22Instinct+AI%22+OR+%22personal+AI+agent%22+when:1d&hl=en-US&gl=US&ceid=US:en",
    # Daily Models Update (new LLMs, diffusion models, local models, open source, world models)
    "https://news.google.com/rss/search?q=%22new+LLM%22+OR+%22new+model%22+OR+%22diffusion+model%22+OR+%22world+model%22+AI+when:1d&hl=en-US&gl=US&ceid=US:en",
    "https://news.google.com/rss/search?q=%22open+source+model%22+OR+%22local+model%22+OR+%22AI+research%22+model+when:1d&hl=en-US&gl=US&ceid=US:en",
]

TEMPLATE_FILE = Path(__file__).parent / "templates" / "briefing-template.html"
OUTPUT_FILE = Path(__file__).parent / "latest.html"
ARCHIVE_DIR = Path(__file__).parent / "archive"
HEADLINES_FILE = Path(__file__).parent / "today-headlines.json"
RETENTION_DAYS = 60  # Keep 60 days of history
IMAGES_DIR = Path(__file__).parent / "images"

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
    """Extract titles and links from RSS XML, filtering out channel titles and 'Google News'."""
    # Extract titles
    titles = re.findall(r'<title>(.*?)</title>', xml_content, re.DOTALL)
    # Remove the channel title (first one) and filter out "Google News" entries
    titles = titles[1:] if titles else []
    # Filter out empty titles, titles starting with quotes, and "Google News" channel titles
    titles = [t.strip() for t in titles if t.strip() and not t.startswith('"') and 'google news' not in t.lower()]

    # Extract links
    links = re.findall(r'<link>(.*?)</link>', xml_content, re.DOTALL)
    links = links[1:] if links else []  # Remove channel link
    links = [l.strip() for l in links if l.strip()]

    # Pair titles with links (some RSS feeds may have fewer links than titles)
    results = []
    for i, title in enumerate(titles):
        link = links[i] if i < len(links) else ""
        # Generate a brief summary based on the title
        summary = generate_summary(title)
        results.append({"title": title, "link": link, "summary": summary})

    return results

def generate_summary(title):
    """Generate a brief summary based on the news title."""
    # Extract key information from the title
    # Remove common suffixes like "- BBC", "- Reuters", etc.
    title_clean = re.sub(r'\s*-\s*[^-]+$', '', title)  # Remove " - Source" suffix

    # Create a summary based on the title length
    if len(title_clean) > 100:
        # Truncate and add ellipsis
        summary = title_clean[:97] + "..."
    else:
        summary = title_clean

    return summary

def generate_image_for_news(title, category):
    """Generate a unique procedural image for each news item using Pillow."""
    # Create a unique hash from the title to ensure consistency
    title_hash = hashlib.md5(title.encode()).hexdigest()

    # Category-specific color schemes
    color_schemes = {
        "Agentic AI": {"bg": (30, 58, 138), "accent": (59, 130, 246)},
        "AI Security": {"bg": (127, 29, 29), "accent": (239, 68, 68)},
        "Physical AI & Robotics": {"bg": (88, 28, 7), "accent": (249, 115, 22)},
        "AI for Science": {"bg": (20, 83, 45), "accent": (34, 197, 94)},
        "AI Economy & Commerce": {"bg": (120, 53, 15), "accent": (251, 191, 36)},
        "Enterprise & Finance": {"bg": (30, 41, 59), "accent": (100, 116, 139)},
        "Healthcare & Education": {"bg": (6, 78, 59), "accent": (16, 185, 129)},
        "Personal Agents": {"bg": (76, 29, 149), "accent": (168, 85, 247)},
        "Daily Models Update": {"bg": (15, 23, 42), "accent": (148, 163, 184)}
    }

    # Get color scheme for category
    colors = color_schemes.get(category, {"bg": (30, 58, 138), "accent": (59, 130, 246)})

    # Create image (400x300)
    img = Image.new('RGB', (400, 300), colors["bg"])
    draw = ImageDraw.Draw(img)

    # Use hash to create unique patterns for each news item
    hash_int = int(title_hash[:8], 16)

    # Draw geometric patterns based on hash
    for i in range(5):
        x = (hash_int * (i + 1) * 37) % 400
        y = (hash_int * (i + 2) * 53) % 300
        size = 30 + (hash_int * (i + 3)) % 50

        # Draw circles or rectangles
        if (hash_int + i) % 2 == 0:
            draw.ellipse([x-size//2, y-size//2, x+size//2, y+size//2],
                        fill=colors["accent"], outline=None)
        else:
            draw.rectangle([x-size//2, y-size//2, x+size//2, y+size//2],
                         fill=colors["accent"], outline=None)

    # Draw category text at bottom
    try:
        # Try to use a font, fallback to default if not available
        font = ImageFont.truetype("arial.ttf", 20)
    except:
        font = ImageFont.load_default()

    # Add category label at bottom
    draw.rectangle([0, 260, 400, 300], fill=colors["accent"])
    draw.text((10, 270), category[:30], fill=(255, 255, 255), font=font)

    # Convert to base64 data URI
    import base64
    from io import BytesIO
    buffer = BytesIO()
    img.save(buffer, format='PNG')
    img_str = base64.b64encode(buffer.getvalue()).decode()

    return f"data:image/png;base64,{img_str}"

def categorize_news(news_items):
    """Categorize news into agentic AI domains. Returns at least 20 items total."""
    categories = {
        "Agentic AI": [],
        "AI Security": [],
        "Physical AI & Robotics": [],
        "AI for Science": [],
        "AI Economy & Commerce": [],
        "Enterprise & Finance": [],
        "Healthcare & Education": [],
        "Personal Agents": [],
        "Daily Models Update": []
    }

    # Keywords for each category
    agentic_keywords = ["agentic", "ai agent", "autonomous agent", "multi-agent", "agent framework", "agent orchestration"]
    security_keywords = ["security", "safety", "vulnerability", "threat", "risk", "hack", "breach"]
    physical_keywords = ["physical ai", "robot", "humanoid", "embodied", "robotics", "automation"]
    science_keywords = ["science", "discovery", "research", "scientific", "breakthrough", "study"]
    economy_keywords = ["economy", "economic", "commerce", "market", "business", "enterprise", "payment"]
    finance_keywords = ["finance", "banking", "trading", "investment", "financial", "fintech"]
    health_keywords = ["health", "healthcare", "medical", "doctor", "hospital", "patient", "education", "learning", "school"]
    personal_keywords = ["personal agent", "muse", "grok bot", "dots", "instinct", "assistant", "consumer", "lifestyle"]
    models_keywords = ["new model", "llm", "diffusion model", "local model", "open source model", "world model", "model release", "model update", "model research"]

    for item in news_items:
        title = item["title"]
        title_lower = title.lower()

        # Check each category in priority order
        if any(kw in title_lower for kw in agentic_keywords):
            item["image_url"] = generate_image_for_news(title, "Agentic AI")
            categories["Agentic AI"].append(item)
        elif any(kw in title_lower for kw in security_keywords):
            item["image_url"] = generate_image_for_news(title, "AI Security")
            categories["AI Security"].append(item)
        elif any(kw in title_lower for kw in physical_keywords):
            item["image_url"] = generate_image_for_news(title, "Robotics")
            categories["Physical AI & Robotics"].append(item)
        elif any(kw in title_lower for kw in science_keywords):
            item["image_url"] = generate_image_for_news(title, "Science")
            categories["AI for Science"].append(item)
        elif any(kw in title_lower for kw in economy_keywords):
            item["image_url"] = generate_image_for_news(title, "Economy")
            categories["AI Economy & Commerce"].append(item)
        elif any(kw in title_lower for kw in finance_keywords):
            item["image_url"] = generate_image_for_news(title, "Finance")
            categories["Enterprise & Finance"].append(item)
        elif any(kw in title_lower for kw in health_keywords):
            item["image_url"] = generate_image_for_news(title, "Healthcare")
            categories["Healthcare & Education"].append(item)
        elif any(kw in title_lower for kw in models_keywords):
            item["image_url"] = generate_image_for_news(title, "Models")
            categories["Daily Models Update"].append(item)
        elif any(kw in title_lower for kw in personal_keywords):
            item["image_url"] = generate_image_for_news(title, "Personal Agents")
            categories["Personal Agents"].append(item)
        else:
            # Default to Agentic AI if unclear
            item["image_url"] = generate_image_for_news(title, "AI Technology")
            categories["Agentic AI"].append(item)

    # Get top items from each category, ensuring at least 20 total
    result = {}
    total = 0
    for category, items in categories.items():
        if items:
            # Take up to 4 from each category to ensure diversity
            result[category] = items[:4]
            total += len(result[category])

    # If we still don't have 20, fill from the largest category
    if total < 20:
        for category, items in categories.items():
            if total >= 20:
                break
            # Add more items from this category if available
            current_count = len(result.get(category, []))
            if len(items) > current_count:
                result[category] = items[:current_count + (20 - total)]
                total = sum(len(v) for v in result.values())

    return result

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
            image_url = item.get("image_url", "")
            summary = item.get("summary", "")

            # Make title a clickable link if link exists
            if link:
                title_html = f'<a href="{link}" target="_blank">{title}</a>'
            else:
                title_html = title

            cards_html += f"""
      <div class="news-card">
        <img src="{image_url}" alt="{title}" class="news-image" loading="lazy">
        <h3>{title_html}</h3>
        <p class="news-summary">{summary}</p>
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
    """Generate an HTML index page listing all archived briefings with navigation."""
    if not ARCHIVE_DIR.exists():
        return

    # Get all archived briefing files (sorted newest first)
    archive_files = sorted(ARCHIVE_DIR.glob("briefing-*.html"), reverse=True)

    if not archive_files:
        return

    # Build navigation HTML
    nav_html = ""
    if len(archive_files) > 1:
        # Find the newest and oldest
        newest = archive_files[0]
        oldest = archive_files[-1]

        nav_html = f"""
  <div style="display: flex; justify-content: space-between; margin: 24px 0; gap: 16px;">
    <a href="../{newest.name}" style="flex: 1; padding: 16px; background: #2563eb; color: white; text-decoration: none; border-radius: 8px; text-align: center; font-weight: 600; font-size: 20px;">
      ← Latest News
    </a>
    <a href="../{oldest.name}" style="flex: 1; padding: 16px; background: #64748b; color: white; text-decoration: none; border-radius: 8px; text-align: center; font-weight: 600; font-size: 20px;">
      Oldest News →
    </a>
  </div>
"""

    # Build index HTML
    index_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Agentic AI News Archive</title>
<style>
  :root {{
    --ink: #0f172a;
    --body: #334155;
    --muted: #64748b;
    --accent: #2563eb;
    --accent-soft: #eff6ff;
    --line: #e2e8f0;
    --bg: #f6f8fb;
    --card: #ffffff;
  }}
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  body {{
    font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, Roboto, "Helvetica Neue", Arial, sans-serif;
    background: var(--bg);
    color: var(--body);
    line-height: 1.6;
    font-size: 18px;
  }}
  .container {{ max-width: 980px; margin: 0 auto; padding: 0 24px; }}
  .hero {{
    background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 100%);
    color: #fff;
    padding: 48px 0 36px;
  }}
  .hero h1 {{ font-size: 48px; line-height: 1.15; font-weight: 800; }}
  .hero p {{ font-size: 22px; color: #cbd5e1; margin-top: 12px; }}
  .archive-list {{ margin: 36px 0; }}
  .archive-item {{
    background: var(--card);
    border: 1px solid var(--line);
    border-radius: 12px;
    padding: 20px 24px;
    margin-bottom: 16px;
    box-shadow: 0 1px 2px rgba(15,23,42,0.04);
    transition: transform .2s, box-shadow .2s;
  }}
  .archive-item:hover {{
    transform: translateY(-2px);
    box-shadow: 0 4px 12px rgba(15,23,42,0.1);
  }}
  .archive-item a {{
    color: var(--accent);
    text-decoration: none;
    font-size: 22px;
    font-weight: 700;
  }}
  .archive-item a:hover {{ text-decoration: underline; }}
  .archive-date {{ color: var(--muted); font-size: 16px; margin-top: 8px; }}
  .back-link {{
    display: inline-block;
    margin: 24px 0;
    color: var(--accent);
    text-decoration: none;
    font-size: 18px;
    font-weight: 600;
  }}
  .back-link:hover {{ text-decoration: underline; }}
</style>
</head>
<body>
<header class="hero">
  <div class="container">
    <h1>📰 Agentic AI News Archive</h1>
    <p>Browse past daily briefings</p>
  </div>
</header>
<main class="container">
  <a href="../latest.html" class="back-link">← Back to Today's Briefing</a>
  {nav_html}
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

    # Add bottom navigation
    bottom_nav = ""
    if len(archive_files) > 1:
        newest = archive_files[0]
        oldest = archive_files[-1]
        bottom_nav = f"""
  <div style="display: flex; justify-content: space-between; margin: 24px 0; gap: 16px;">
    <a href="../{newest.name}" style="flex: 1; padding: 16px; background: #2563eb; color: white; text-decoration: none; border-radius: 8px; text-align: center; font-weight: 600; font-size: 18px;">
      ← Latest News
    </a>
    <a href="../{oldest.name}" style="flex: 1; padding: 16px; background: #64748b; color: white; text-decoration: none; border-radius: 8px; text-align: center; font-weight: 600; font-size: 18px;">
      Oldest News →
    </a>
  </div>"""

    index_html += f"""
  </div>
  {bottom_nav}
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
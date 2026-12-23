#!/usr/bin/env python3
"""
Daily Agentic AI News Briefing Generator
Fetches news from Bing News RSS, extracts real article images, hosts them locally,
and generates a professional CNN-style HTML briefing.
"""

import difflib
import hashlib
import html as html_lib
import json
import os
import re
import subprocess
import sys
import urllib.parse
from datetime import datetime, timedelta
from pathlib import Path

# Configuration - Focus on agentic AI news across multiple domains
# Bing News RSS provides direct article links, real images, and descriptions
def bing_rss(query):
    q = urllib.parse.quote(query)
    return f"https://www.bing.com/news/search?q={q}&qft=sortbydate%3d%221%22&format=rss"

NEWS_SOURCES = [
    bing_rss('"agentic AI" OR "AI agent"'),
    bing_rss('"AI agent security" OR "agentic AI security"'),
    bing_rss('"physical AI" OR "humanoid robot" AI'),
    bing_rss('"AI agent" science discovery OR "AI research" agent'),
    bing_rss('"AI agent" economy OR "agent commerce" OR "AI economic"'),
    bing_rss('"agentic enterprise" OR "AI payment" OR "agentic payment"'),
    bing_rss('"AI agent" finance OR "AI agent" healthcare'),
    bing_rss('"AI agent" education OR "AI agent" retail'),
    bing_rss('"personal agent" OR "AI assistant" OR "Muse AI" OR "Grok bot"'),
    bing_rss('"Dots AI" OR "Instinct AI" OR "personal AI agent"'),
    bing_rss('"new LLM" OR "new AI model" OR "diffusion model" OR "world model" OR "frontier model"'),
    bing_rss('"open source LLM" OR "open-weight model" OR "local LLM" OR "vision language model" AI release'),
]

TEMPLATE_FILE = Path(__file__).parent / "templates" / "briefing-template.html"
OUTPUT_FILE = Path(__file__).parent / "latest.html"
INDEX_FILE = Path(__file__).parent / "index.html"
ARCHIVE_DIR = Path(__file__).parent / "archive"
HEADLINES_FILE = Path(__file__).parent / "today-headlines.json"
RETENTION_DAYS = 300  # Keep 300 days of archive & history
IMAGES_DIR = Path(__file__).parent / "images"
HISTORY_FILE = Path(__file__).parent / "news-history.json"
DATABASE_FILE = Path(__file__).parent / "news-database.json"

# ---------------------------------------------------------------------------
# 60-day history + same-story detection
# ---------------------------------------------------------------------------
# We keep a local record of every headline published in the last 60 days.
# Before publishing a story we compare it against that history (and against
# the other stories picked the same day) using a similarity judge, so we never
# publish the same story twice - even when different sources word it
# differently ("OpenAI releases GPT-5" vs "OpenAI unveils new GPT-5 model").

STOPWORDS = {
    'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of',
    'with', 'by', 'from', 'as', 'is', 'are', 'was', 'were', 'be', 'been', 'it',
    'its', 'this', 'that', 'these', 'those', 'new', 'after', 'into', 'over',
    'how', 'why', 'what', 'will', 'can', 'could', 'would', 'has', 'have', 'had',
    'says', 'said', 'about', 'than', 'then', 'their', 'they', 'he', 'she', 'his',
    'her', 'you', 'your', 'we', 'our', 'us', 'not', 'no', 'yes', 'do', 'does',
}


def normalize_title(title):
    """Reduce a headline to its meaningful content words for comparison."""
    t = re.sub(r'[^a-z0-9\s]', ' ', (title or "").lower())
    return [w for w in t.split() if w not in STOPWORDS and len(w) > 1]


def title_similarity(words_a, words_b):
    """Judge how similar two headlines are (0.0 = unrelated, 1.0 = identical).

    Combines token overlap (Jaccard) with sequence similarity so that reworded
    versions of the same story still match.
    """
    if not words_a or not words_b:
        return 0.0
    set_a, set_b = set(words_a), set(words_b)
    jaccard = len(set_a & set_b) / len(set_a | set_b)
    ratio = difflib.SequenceMatcher(None, ' '.join(words_a), ' '.join(words_b)).ratio()
    return max(jaccard, ratio)


def is_same_story(words, entries, threshold=0.62):
    """True if these words match any entry in the history/selection."""
    for entry_words in entries:
        if title_similarity(words, entry_words) >= threshold:
            return True
    return False


def load_history():
    """Load the 60-day headline history, seeding it from archives on first run."""
    if HISTORY_FILE.exists():
        try:
            with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
            entries = data.get("entries", [])
        except Exception:
            entries = []
    else:
        entries = seed_history_from_archives()

    # Attach normalized words and prune anything older than RETENTION_DAYS
    cutoff = datetime.now() - timedelta(days=RETENTION_DAYS)
    fresh = []
    for entry in entries:
        try:
            entry_date = datetime.strptime(entry.get("date", ""), "%Y-%m-%d")
        except Exception:
            continue
        if entry_date >= cutoff:
            entry["_words"] = normalize_title(entry.get("title", ""))
            fresh.append(entry)

    if not HISTORY_FILE.exists():
        save_history(fresh)
    return fresh


def seed_history_from_archives():
    """Build initial history from existing archive briefings + old database."""
    entries = []
    seen = set()

    # From archive briefing HTML files (extract <h3> headline text)
    if ARCHIVE_DIR.exists():
        for html_file in ARCHIVE_DIR.glob("briefing-*.html"):
            date_str = html_file.stem.replace("briefing-", "")
            try:
                content = html_file.read_text(encoding='utf-8', errors='ignore')
            except Exception:
                continue
            for h3 in re.findall(r'<h3>(.*?)</h3>', content, re.DOTALL):
                title = clean_text(re.sub(r'<[^>]+>', '', h3))
                if title and title not in seen:
                    seen.add(title)
                    entries.append({"date": date_str, "title": title})

    # From the legacy news-database.json (recent entries only)
    if DATABASE_FILE.exists():
        try:
            with open(DATABASE_FILE, 'r', encoding='utf-8') as f:
                db = json.load(f)
            cutoff = (datetime.now() - timedelta(days=RETENTION_DAYS)).strftime("%Y-%m-%d")
            for article in db.get("articles", []):
                if article.get("date", "") >= cutoff:
                    for headline in article.get("headlines", []):
                        if headline not in seen:
                            seen.add(headline)
                            entries.append({"date": article["date"], "title": headline})
        except Exception:
            pass

    print(f"Seeded history with {len(entries)} existing headlines")
    return entries


def save_history(entries):
    """Persist history, dropping anything older than RETENTION_DAYS."""
    cutoff = datetime.now() - timedelta(days=RETENTION_DAYS)
    keep = []
    for entry in entries:
        entry.pop("_words", None)
        try:
            entry_date = datetime.strptime(entry.get("date", ""), "%Y-%m-%d")
            if entry_date >= cutoff:
                keep.append(entry)
        except Exception:
            pass
    with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
        json.dump({"version": 1, "entries": keep}, f, indent=2, ensure_ascii=False)


def select_and_dedup(categories, history):
    """Pick top stories per category, skipping anything that repeats a story
    already in the 60-day history OR already picked today."""
    history_words = [e["_words"] for e in history if e.get("_words")]
    today_words = []
    result = {}
    total = 0

    for category, items in categories.items():
        picked = []
        for item in items:
            words = normalize_title(item["title"])
            if is_same_story(words, history_words + today_words):
                continue  # same story already published (history) or picked today
            picked.append(item)
            today_words.append(words)
            if len(picked) >= 4:
                break
        if picked:
            result[category] = picked
            total += len(picked)

    # Fill up to 20 total from the largest categories, still deduplicating
    if total < 20:
        for category, items in categories.items():
            if total >= 20:
                break
            current = len(result.get(category, []))
            for item in items[current:]:
                if total >= 20:
                    break
                words = normalize_title(item["title"])
                if is_same_story(words, history_words + today_words):
                    continue
                result.setdefault(category, []).append(item)
                today_words.append(words)
                total += 1

    return result


# ---------------------------------------------------------------------------
# Env-driven LLM judge (same-story detection): local Qwen preferred, Spark fallback
# ---------------------------------------------------------------------------
# Endpoint URLs and model names are NEVER hardcoded — resolved at runtime from
# Windows User env vars (process env -> HKCU\Environment):
#   Primary : ANTHROPIC_BASE_URL / ANTHROPIC_MODEL (or LOCAL_LLM_BASE_URL / LOCAL_LLM_MODEL)
#   Fallback: DGX_LLM_URL / DGX_LLM_MODEL (OpenAI-compatible chat/completions)
def _read_env(name):
    val = (os.environ.get(name) or "").strip()
    if val:
        return val
    if sys.platform == "win32":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
                v, _ = winreg.QueryValueEx(key, name)
                return str(v).strip()
        except Exception:
            pass
    return ""


def _llm_candidates():
    """Return ordered list of (protocol, url, model, api_key): local Qwen first, Spark fallback."""
    api_key = _read_env("LOCAL_LLM_API_KEY") or _read_env("ANTHROPIC_API_KEY") or ""
    cands = []

    base = _read_env("ANTHROPIC_BASE_URL").rstrip("/")
    model = _read_env("ANTHROPIC_MODEL")
    if not base or not model:
        lan_base = _read_env("LOCAL_LLM_BASE_URL").rstrip("/")
        if lan_base.endswith("/chat/completions"):
            lan_base = lan_base[: -len("/chat/completions")]
        base = base or lan_base
        model = model or _read_env("LOCAL_LLM_MODEL")
    if base and model:
        if base.endswith("/messages"):
            msg_url = base
        elif base.endswith("/v1"):
            msg_url = base + "/messages"
        else:
            msg_url = base + "/v1/messages"
        cands.append(("anthropic", msg_url, model, api_key))

    dgx_url = _read_env("DGX_LLM_URL").rstrip("/")
    dgx_model = _read_env("DGX_LLM_MODEL")
    if dgx_url and dgx_model:
        chat_url = dgx_url if dgx_url.endswith("/chat/completions") else (
            dgx_url + "/chat/completions" if dgx_url.endswith("/v1") else dgx_url + "/v1/chat/completions"
        )
        cands.append(("openai", chat_url, dgx_model, _read_env("DGX_API_KEY") or api_key))
    return cands


def resolve_local_llm():
    """Return primary (url, model) purely from env vars, or (None, None) if unset."""
    cands = _llm_candidates()
    return (cands[0][1], cands[0][2]) if cands else (None, None)


def qwen_ask(prompt, max_tokens=2048, timeout=180):
    """Call env-configured LLM (local Qwen preferred, DGX Spark fallback). Returns text or ''."""
    for proto, api_url, model, api_key in _llm_candidates():
        payload = json.dumps({
            "model": model,
            "max_tokens": max_tokens,
            "messages": [{"role": "user", "content": prompt}],
        })
        if proto == "anthropic":
            headers = ["-H", "Content-Type: application/json", "-H", "anthropic-version: 2023-06-01"]
            if api_key:
                headers += ["-H", f"x-api-key: {api_key}"]
        else:
            headers = ["-H", "Content-Type: application/json"]
            if api_key:
                headers += ["-H", f"Authorization: Bearer {api_key}"]
        try:
            result = subprocess.run(
                ["curl", "-s", "--connect-timeout", "5", "--max-time", str(timeout), api_url] + headers + ["-d", payload],
                capture_output=True, timeout=timeout + 10
            )
            if result.returncode != 0 or not result.stdout:
                continue
            resp = json.loads(result.stdout.decode('utf-8', errors='ignore'))
            if proto == "anthropic":
                text = "".join(b.get("text", "") for b in resp.get("content", []) if b.get("type") == "text")
            else:
                choices = resp.get("choices") or []
                text = (choices[0].get("message") or {}).get("content", "") if choices else ""
                text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
            if text.strip():
                return text.strip()
        except Exception:
            continue
    return ""


def qwen_judge_duplicates(items):
    """Ask the local LLM which headlines report the same story; keep first of each group."""
    if len(items) < 2:
        return items
    api_url, model = resolve_local_llm()
    if not api_url:
        print("  Local LLM judge not configured (set ANTHROPIC_BASE_URL/ANTHROPIC_MODEL env vars); lexical dedup only")
        return items
    numbered = "\n".join(f"{i}. {it['title']}" for i, it in enumerate(items))
    prompt = f"""You are a news editor. Below is a numbered list of news headlines from today's briefing.

{numbered}

Some headlines may report the SAME story from different sources, using different wording.

Identify groups of headlines that report the same specific event, announcement, or development. Keep the FIRST (lowest-numbered) headline of each group and mark the rest as duplicates.

Important:
- Headlines that are merely related topics or different products/companies are NOT duplicates.
- Only group headlines about the same specific event/announcement.

Respond with ONLY a JSON array of the duplicate numbers to skip, for example: [3, 7, 12]
If there are no duplicates, respond with only: []"""
    try:
        text = qwen_ask(prompt)
        m = re.search(r'\[[\d,\s]*\]', text)
        if m:
            skip = set(json.loads(m.group(0)))
            kept = [it for i, it in enumerate(items) if i not in skip]
            if kept:
                return kept
    except Exception as e:
        print(f"  Qwen judge unavailable ({e}); lexical dedup only")
    return items


def apply_qwen_dedup(categories):
    """Run the Qwen same-story judge across today's selected stories."""
    flat = []
    for items in categories.values():
        flat.extend(items)
    kept = qwen_judge_duplicates(flat)
    if len(kept) == len(flat):
        return categories
    kept_ids = {id(it) for it in kept}
    result = {}
    for category, items in categories.items():
        new_items = [it for it in items if id(it) in kept_ids]
        if new_items:
            result[category] = new_items
    print(f"Qwen judge skipped {len(flat) - len(kept)} same-story duplicates")
    return result


def curl_get(url, timeout=30):
    """Fetch a URL using curl, return decoded text (bytes-safe)."""
    try:
        result = subprocess.run(
            ["curl", "-s", "-L", "--max-time", str(timeout),
             "-A", "Mozilla/5.0 (Windows NT 10.0; Win64; x64)", url],
            capture_output=True, timeout=timeout + 5
        )
        return result.stdout.decode('utf-8', errors='ignore')
    except Exception as e:
        print(f"  Error fetching {url}: {e}")
        return ""


def clean_text(text):
    """Unescape HTML entities and strip tags."""
    text = html_lib.unescape(text or "")
    text = re.sub(r'<[^>]+>', '', text)
    return text.strip()


def extract_real_url(bing_link):
    """Extract the real article URL from a Bing apiclick redirect link."""
    try:
        parsed = urllib.parse.urlparse(bing_link)
        params = urllib.parse.parse_qs(parsed.query)
        if 'url' in params:
            return params['url'][0]
    except Exception:
        pass
    return bing_link


def extract_items(xml_content):
    """Extract news items (title, link, description, image, source) from Bing News RSS."""
    items = []
    for block in re.findall(r'<item>(.*?)</item>', xml_content, re.DOTALL):
        def field(tag):
            m = re.search(rf'<{tag}>(.*?)</{tag}>', block, re.DOTALL)
            return clean_text(m.group(1)) if m else ""

        title = field('title')
        link = field('link')
        description = field('description')
        image = field('News:Image') or field('Image')
        source = field('News:Source') or field('source')

        if not title:
            continue

        # Skip channel-level entries without a real article link
        real_url = extract_real_url(link) if link else ""
        if not real_url or 'bing.com' in real_url:
            real_url = link

        items.append({
            "title": title,
            "link": real_url,
            "summary": description if description else title,
            "image_src": image,
            "source": source,
        })
    return items


def download_image(image_url, title):
    """Download a real article image and save it locally. Returns relative path or ''."""
    if not image_url:
        return ""
    try:
        IMAGES_DIR.mkdir(exist_ok=True)
        date_prefix = datetime.now().strftime("%Y-%m-%d")
        url_hash = hashlib.md5(image_url.encode()).hexdigest()[:12]
        ext = ".jpg"
        if ".png" in image_url.lower():
            ext = ".png"
        filename = f"{date_prefix}_{url_hash}{ext}"
        filepath = IMAGES_DIR / filename

        if filepath.exists() and filepath.stat().st_size > 1000:
            return f"images/{filename}"

        result = subprocess.run(
            ["curl", "-s", "-L", "--max-time", "20",
             "-A", "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
             "-o", str(filepath), image_url],
            capture_output=True, timeout=25
        )
        # Validate: must be a real image of reasonable size
        if not filepath.exists() or filepath.stat().st_size < 2000:
            if filepath.exists():
                filepath.unlink()
            return ""
        with open(filepath, 'rb') as f:
            magic = f.read(4)
        if magic[:3] != b'\xff\xd8\xff' and magic[:4] != b'\x89PNG':
            filepath.unlink()
            return ""
        return f"images/{filename}"
    except Exception:
        return ""


def fetch_og_image(article_url):
    """Fallback: try to grab og:image from the article page itself."""
    if not article_url or 'bing.com' in article_url:
        return ""
    page = curl_get(article_url, timeout=15)
    m = re.search(r'property=["\']og:image["\'][^>]*content=["\']([^"\']+)', page)
    if not m:
        m = re.search(r'content=["\']([^"\']+)["\'][^>]*property=["\']og:image', page)
    if not m:
        return ""
    img_url = m.group(1)
    if img_url.startswith('//'):
        img_url = 'https:' + img_url
    elif img_url.startswith('/'):
        base = urllib.parse.urlparse(article_url)
        img_url = f"{base.scheme}://{base.netloc}{img_url}"
    return img_url


def categorize_news(news_items):
    """Categorize news into agentic AI domains (full lists; selection happens later)."""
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
    models_keywords = [
        "llm", "large language model", "diffusion model", "world model",
        "frontier model", "foundation model", "reasoning model",
        "vision-language model", "vision language model", "vlm",
        "multimodal model", "open-weight", "open weight",
        "open source llm", "open-source llm", "local llm",
        "new ai model", "ai model release", "ai model update",
        "model weights", "weights released", "transformer model",
        "video generation model", "image generation model", "speech model",
    ]
    non_ai_model_sources = (
        "carscoops", "motor1", "caranddriver", "car and driver", "motortrend",
        "edmunds", "autoblog", "topgear", "top gear", "autocar", "jalopnik",
        "thedrive", "the drive", "kbb", "kelley blue book", "insideevs",
    )
    non_ai_vehicle_terms = (
        "wilderness trim", "model year", "suv", "sedan", "pickup truck",
        "hatchback", "crossover", "coupe", "convertible", "dealership",
        "test drive", "horsepower", "drivetrain", "ev teaser", "off-road",
    )

    for item in news_items:
        title = item["title"]
        title_lower = title.lower()
        source_lower = item.get("source", "").lower()
        link_lower = item.get("link", "").lower()
        # Include the summary in keyword matching for better categorization
        text = (title_lower + " " + item.get("summary", "").lower())

        # Exclude non-AI car/vehicle "model" stories unless they explicitly discuss AI models
        is_ai_model_story = any(kw in text for kw in models_keywords)
        is_auto_source = any(src in source_lower or src in link_lower for src in non_ai_model_sources)
        is_vehicle_story = any(term in text for term in non_ai_vehicle_terms)
        if (is_auto_source or is_vehicle_story) and not is_ai_model_story:
            continue

        if any(kw in text for kw in agentic_keywords):
            categories["Agentic AI"].append(item)
        elif any(kw in text for kw in security_keywords):
            categories["AI Security"].append(item)
        elif any(kw in text for kw in physical_keywords):
            categories["Physical AI & Robotics"].append(item)
        elif any(kw in text for kw in models_keywords):
            categories["Daily Models Update"].append(item)
        elif any(kw in text for kw in science_keywords):
            categories["AI for Science"].append(item)
        elif any(kw in text for kw in economy_keywords):
            categories["AI Economy & Commerce"].append(item)
        elif any(kw in text for kw in finance_keywords):
            categories["Enterprise & Finance"].append(item)
        elif any(kw in text for kw in health_keywords):
            categories["Healthcare & Education"].append(item)
        elif any(kw in text for kw in personal_keywords):
            categories["Personal Agents"].append(item)
        else:
            # Default to Agentic AI if unclear
            categories["Agentic AI"].append(item)

    return categories


def attach_images(categories):
    """Download real images for each selected news item. Reports success rate."""
    total = 0
    with_image = 0
    for category, items in categories.items():
        for item in items:
            total += 1
            img_path = download_image(item.get("image_src", ""), item["title"])
            if not img_path and item.get("link"):
                # Fallback: try og:image from the article page
                og = fetch_og_image(item["link"])
                img_path = download_image(og, item["title"])
            item["image_url"] = img_path
            if img_path:
                with_image += 1
    print(f"Images: {with_image}/{total} news items got real article images")
    return categories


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
            source = item.get("source", "")

            # Make title a clickable link if link exists
            if link:
                title_html = f'<a href="{link}" target="_blank">{title}</a>'
            else:
                title_html = title

            # Only render an image tag when a real image was extracted
            img_html = f'<img src="{image_url}" alt="{title}" class="news-image" loading="lazy">' if image_url else ""

            source_html = f' &middot; {source}' if source else ""

            cards_html += f"""
      <div class="news-card">
        {img_html}
        <h3>{title_html}</h3>
        <p class="news-summary">{summary}</p>
        <div class="meta">
          <span>{today}{source_html}</span>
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
    """Save HTML to archive with date-based filename.

    Archive pages live in a subdirectory, so image paths get ../ prefix.
    """
    ARCHIVE_DIR.mkdir(exist_ok=True)
    archive_html = html.replace('src="images/', 'src="../images/')
    archive_file = ARCHIVE_DIR / f"briefing-{date_short}.html"
    with open(archive_file, 'w', encoding='utf-8') as f:
        f.write(archive_html)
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
        newest = archive_files[0]
        oldest = archive_files[-1]

        nav_html = f"""
  <div style="display: flex; justify-content: space-between; margin: 24px 0; gap: 16px;">
    <a href="{newest.name}" style="flex: 1; padding: 16px; background: #2563eb; color: white; text-decoration: none; border-radius: 8px; text-align: center; font-weight: 600; font-size: 20px;">
      Latest News
    </a>
    <a href="{oldest.name}" style="flex: 1; padding: 16px; background: #64748b; color: white; text-decoration: none; border-radius: 8px; text-align: center; font-weight: 600; font-size: 20px;">
      Oldest News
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
</style>
</head>
<body>
<header class="hero">
  <div class="container">
    <h1>Agentic AI News Archive</h1>
    <p>Browse past daily briefings</p>
  </div>
</header>
<main class="container">
  <a href="../latest.html" class="back-link">Back to Today's Briefing</a>
  {nav_html}
  <div class="archive-list">
"""

    for archive_file in archive_files:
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

    bottom_nav = ""
    if len(archive_files) > 1:
        newest = archive_files[0]
        oldest = archive_files[-1]
        bottom_nav = f"""
  <div style="display: flex; justify-content: space-between; margin: 24px 0; gap: 16px;">
    <a href="{newest.name}" style="flex: 1; padding: 16px; background: #2563eb; color: white; text-decoration: none; border-radius: 8px; text-align: center; font-weight: 600; font-size: 18px;">
      Latest News
    </a>
    <a href="{oldest.name}" style="flex: 1; padding: 16px; background: #64748b; color: white; text-decoration: none; border-radius: 8px; text-align: center; font-weight: 600; font-size: 18px;">
      Oldest News
    </a>
  </div>"""

    index_html += f"""
  </div>
  {bottom_nav}
</main>
</body>
</html>"""

    index_file = ARCHIVE_DIR / "index.html"
    with open(index_file, 'w', encoding='utf-8') as f:
        f.write(index_html)

    print(f"Archive index generated: {index_file}")


def cleanup_old_files():
    """Remove archived briefings and their images older than RETENTION_DAYS."""
    cutoff_date = datetime.now() - timedelta(days=RETENTION_DAYS)
    removed = 0

    if ARCHIVE_DIR.exists():
        for archive_file in ARCHIVE_DIR.glob("briefing-*.html"):
            date_str = archive_file.stem.replace("briefing-", "")
            try:
                file_date = datetime.strptime(date_str, "%Y-%m-%d")
                if file_date < cutoff_date:
                    archive_file.unlink()
                    removed += 1
            except:
                pass

    # Clean up old images (filenames start with YYYY-MM-DD)
    if IMAGES_DIR.exists():
        for img_file in IMAGES_DIR.glob("*.*"):
            date_str = img_file.name[:10]
            try:
                file_date = datetime.strptime(date_str, "%Y-%m-%d")
                if file_date < cutoff_date:
                    img_file.unlink()
            except:
                pass

    print(f"Cleanup done ({removed} old briefings removed)")


def main():
    print("Generating daily agentic AI news briefing...")

    # Fetch news from all sources
    all_news = []
    for url in NEWS_SOURCES:
        xml = curl_get(url)
        items = extract_items(xml)
        all_news.extend(items)
        print(f"  Found {len(items)} items from {urllib.parse.quote(urllib.parse.urlparse(url).query[:60])}")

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

    # Load history and select stories, skipping anything that repeats
    # a story already published (in the last RETENTION_DAYS days) or picked today
    print(f"Loading {RETENTION_DAYS}-day news history ({HISTORY_FILE.name})...")
    history = load_history()
    before = sum(len(v) for v in categories.values())
    categories = select_and_dedup(categories, history)
    after = sum(len(v) for v in categories.values())
    if before > after:
        print(f"Skipped {before - after} duplicate stories (same story already in history or today)")

    # Qwen same-story judge: catch reworded duplicates across sources
    print("Running Qwen same-story judge...")
    categories = apply_qwen_dedup(categories)

    # Download real article images for selected items
    print("Extracting images from news sources...")
    categories = attach_images(categories)

    # Generate HTML
    print("Generating HTML...")
    html = generate_html(categories)

    # Write output (latest.html and index.html for GitHub Pages root)
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        f.write(html)
    with open(INDEX_FILE, 'w', encoding='utf-8') as f:
        f.write(html)

    print(f"Briefing generated: {OUTPUT_FILE} (+ {INDEX_FILE.name})")

    # Save to archive
    date_short = datetime.now().strftime("%Y-%m-%d")
    save_to_archive(html, date_short)

    # Generate archive index
    generate_archive_index()

    # Clean up old files
    cleanup_old_files()

    # Record today's published headlines in the 60-day history
    today_str = datetime.now().strftime("%Y-%m-%d")
    for items in categories.values():
        for item in items:
            history.append({
                "date": today_str,
                "title": item["title"],
                "_words": normalize_title(item["title"]),
            })
    save_history(history)
    print(f"History updated: {len(history)} headlines tracked (last {RETENTION_DAYS} days)")

    # Save headlines for database check (just titles)
    headlines = [item["title"] for item in unique_news[:15]]
    with open(HEADLINES_FILE, 'w', encoding='utf-8') as f:
        json.dump(headlines, f, indent=2, ensure_ascii=False)

    print(f"Headlines saved: {HEADLINES_FILE}")
    print("Done.")


if __name__ == "__main__":
    main()
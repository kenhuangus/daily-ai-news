# Daily News Automation Setup Guide

## What This Does

Automatically generates and publishes your daily news briefing **from your laptop** every day:
1. Fetches latest agentic AI news from Bing News RSS (12 topic queries)
2. Extracts **real article images** from each news source and hosts them locally
3. Generates professional CNN-style HTML briefing (9 categories, 20+ stories)
4. Saves to 300-day archive with prev/next navigation
5. Publishes automatically to GitHub Pages (`https://kenhuangus.github.io/daily-ai-news/`)

## How It Works (Local Scheduling)

A **Windows Task Scheduler** task named `DailyAINewsBriefing` runs `daily-run.bat` **Monday through Saturday at 12:00 PM ET** (excluding Sunday):
1. `generate-briefing.py` fetches news + downloads real images into `images/`
2. Builds `latest.html`, archive pages, and archive index
3. Deploys the site to Netlify with `netlify deploy --prod`
4. Logs everything to `C:\Users\kenhu\research\daily-news-run.log` (outside the publish directory)

The pipeline is **fully local** — GitHub is not involved. The GitHub repo exists only as optional code history for the scripts themselves.

## Scripts

| Script | Purpose |
|---|---|
| `daily-run.bat` | Full daily pipeline (generate + push + deploy). Used by Task Scheduler. No prompts. |
| `run-local.bat` | Generate only, opens the result in your browser. Interactive. |
| `deploy-to-netlify.bat` | Deploy the current folder to Netlify manually. |
| `generate-briefing.py` | The core generator (Bing RSS + image extraction). |

## One-Time Setup (already done)

1. **Netlify CLI installed**: `npm install -g netlify-cli`
2. **Netlify login**: `netlify login` (opens browser, click Authorize)
3. **Scheduled task created** (Monday–Saturday at 12:00 PM ET, no Sunday):
   ```powershell
   powershell -ExecutionPolicy Bypass -File C:\Users\kenhu\research\daily-news-automation\configure-task.ps1
   ```

## Manage the Schedule

```bat
:: View the task
schtasks /Query /TN "DailyAINewsBriefing"

:: Run it right now
schtasks /Run /TN "DailyAINewsBriefing"

:: Change the time (e.g. 9:00 AM)
schtasks /Change /TN "DailyAINewsBriefing" /ST 09:00

:: Remove the task
schtasks /Delete /TN "DailyAINewsBriefing" /F
```

Note: the task only runs when the laptop is on (or awake). If the laptop is off at 12:00 PM, that day's briefing is skipped.

## Files Structure

```
daily-news-automation/
├── generate-briefing.py        # Main generator (Bing RSS + image extraction)
├── daily-run.bat               # Scheduled pipeline (generate + push + deploy)
├── run-local.bat               # Interactive local generation
├── deploy-to-netlify.bat       # Manual Netlify deploy
├── daily-run.log               # Schedule run log
├── latest.html                 # Today's briefing
├── images/                     # Real article images (hosted with the site)
├── archive/                    # 300-day archive + index.html
├── templates/
│   └── briefing-template.html  # CNN-style template
├── netlify.toml                # /ai-news, /archive, / redirects
└── news-database.json          # Headline tracking
```

## News Categories (9)

1. Agentic AI
2. AI Security
3. Physical AI & Robotics
4. AI for Science
5. AI Economy & Commerce
6. Enterprise & Finance
7. Healthcare & Education
8. Personal Agents (Muse, Grok bot, Dots, Instinct...)
9. Daily Models Update (new LLMs, diffusion models, local/open-source models, world models)

## Duplicate Prevention (60-day history + Qwen judge)

Three layers keep the same story from appearing twice:

1. **Exact-title dedup** — identical headlines are merged at fetch time.
2. **60-day local history** (`news-history.json`) — every published headline is recorded
   with its date. Before publishing, each candidate is compared against the last 60 days
   using a similarity judge (token overlap + sequence similarity). Anything ≥62% similar
   is skipped. History is seeded from existing archives and pruned automatically after 60 days.
3. **Qwen same-story judge** — the local Qwen model (`qwen4-35b-a3b` at 127.0.0.1:8089)
   reviews today's selected headlines and groups reworded versions of the same story
   ("OpenAI halts AI experiment..." vs "OpenAI's rogue AI model called it 'daughter'").
   Only the first headline of each group is kept. If the model is unreachable, the
   pipeline falls back to the lexical dedup only.

Within the same day, stories already picked are also checked against each other, so
you never see the same event twice in one briefing.

## Image Extraction

- Images come from the **real news articles** (Bing News thumbnail cache, or `og:image` fallback from the article page)
- Downloaded into `images/` and referenced with relative paths, so they are hosted with your site
- Only valid images (JPEG/PNG magic bytes, >2KB) are kept; items without a usable image simply render without one
- Images older than 300 days are cleaned up automatically

## Substack Integration

Embed the latest briefing in your Substack posts:

```html
<iframe
  src="https://celebrated-bombolone-a6f4c4.netlify.app/latest.html"
  width="100%"
  height="800px"
  style="border: 1px solid #e2e8f0; border-radius: 8px;"
  loading="lazy">
</iframe>
```

Clean URLs:
- `/ai-news` — today's briefing
- `/archive` — 60-day archive
- `/` — redirects to today's briefing

## Troubleshooting

### Deploy failed / "Not logged in"
Run `netlify login` once and authorize in the browser.

### No news found
Bing News RSS might be temporarily unavailable — check internet connection and rerun `run-local.bat`.

### Task didn't run
- Laptop was off/asleep at 12:00 PM
- Check `C:\Users\kenhu\research\daily-news-run.log` for errors
- Verify: `schtasks /Query /TN "DailyAINewsBriefing"`

## Cost

**100% Free:**
- Bing News RSS: free, no API key
- Netlify: 100GB bandwidth/month free
- GitHub: backup repo only
- Images: downloaded from news sources, hosted on your Netlify site
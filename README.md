# Daily News Briefing Automation

Automatically generates and publishes a professional daily news briefing.

## What It Does

Every day at 6:00 AM UTC:
1. Fetches latest news from Google News RSS
2. Categorizes stories into 5 themes (AI, Politics, Business, World, Science)
3. Generates professional HTML with accessible text sizes (32px base)
4. Checks 30-day database to avoid duplicate reporting
5. Deploys to Netlify automatically
6. Updates your Substack iframe URL

## Quick Start

### 1. Complete Setup (10 minutes one-time)

See [setup-daily-automation.md](setup-daily-automation.md) for step-by-step instructions.

**Summary:**
- Create Netlify account
- Claim your deployed site
- Create GitHub repository
- Add Netlify auth token as GitHub secret
- Push this repo to GitHub

### 2. Test It

Trigger manually:
1. Go to your GitHub repo → Actions tab
2. Click "Daily News Briefing" workflow
3. Click "Run workflow"

### 3. Add to Substack

Once deployed, use this iframe in your posts:

```html
<iframe
  src="https://your-site-name.netlify.app/latest.html"
  width="100%"
  height="800px"
  style="border: 1px solid #e2e8f0; border-radius: 8px;"
  loading="lazy">
</iframe>
```

## Files

- `generate-briefing.py` - Main script that fetches news and generates HTML
- `manage-news-database.py` - Checks for duplicates in last 30 days
- `news-database.json` - Tracks published headlines
- `templates/briefing-template.html` - HTML template (accessible, 32px text)
- `.github/workflows/daily-briefing.yml` - GitHub Actions automation

## Customization

### Change Schedule
Edit `.github/workflows/daily-briefing.yml`:
```yaml
schedule:
  - cron: '0 6 * * *'  # 6:00 AM UTC
```

### Add News Sources
Edit `generate-briefing.py`:
```python
NEWS_SOURCES = [
    "https://news.google.com/rss?hl=en-US&gl=US&ceid=US:en",
    "https://news.google.com/rss/search?q=YOUR_TOPIC&hl=en-US",
]
```

### Customize Design
Edit `templates/briefing-template.html` to change colors, fonts, layout.

## Cost

**100% Free:**
- GitHub Actions: 2,000 min/month free (~150 min used)
- Netlify: 100GB bandwidth/month free (~1GB used)
- Google News RSS: Free, no API key

## Requirements

- GitHub account (free)
- Netlify account (free)
- No credit card required

## License

MIT - Use freely for your daily news automation.

---

**Setup time:** 10 minutes one-time  
**Maintenance:** Zero (fully automated)  
**Daily cost:** $0
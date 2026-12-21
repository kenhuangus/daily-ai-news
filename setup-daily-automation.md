# Daily News Automation Setup Guide

## What This Does

Automatically generates and publishes your daily news briefing every day:
1. Fetches latest news from Google News RSS
2. Generates professional HTML briefing
3. Checks 30-day database to avoid duplicates
4. Deploys to Netlify automatically
5. Updates your Substack iframe URL

## Prerequisites (One-Time Setup - 10 minutes)

### Step 1: Create Netlify Account (2 minutes)
1. Go to https://app.netlify.com/signup
2. Sign up with GitHub, email, or Netlify identity
3. Verify your email

### Step 2: Claim Your Deployed Site (1 minute)
1. Click this link: https://app.netlify.com/drop/celebrated-bombolone-a6f4c4#drop_token=eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJpYXQiOjE3OTc4MjQxNzUsImV4cCI6MTc5NzgyNzc3NSwiaXNzIjoiTmV0bGlmeSIsInNlc3Npb25faWQiOiIyM2Y3NzcyMi0zMzE0LTQzZjAtOWUzNi1mZjViODM0Zjk2NTIifQ.7lFFFWw89q7-wqwgrN6qZvxaruk1T4lA66RN69MSjQI
2. Click "Claim this site"
3. Your site will be at: `https://your-chosen-name.netlify.app`

### Step 3: Get Netlify Auth Token (2 minutes)
1. Go to https://app.netlify.com/user/applications
2. Click "Personal access tokens"
3. Click "New access token"
4. Name it "daily-news-bot"
5. Copy the token (you'll need it for Step 5)

### Step 4: Create GitHub Repository (3 minutes)
1. Go to https://github.com/new
2. Repository name: `daily-news-briefing`
3. Set to **Public** (for free GitHub Actions)
4. Don't initialize with README
5. Click "Create repository"

### Step 5: Set Up GitHub Secrets (2 minutes)
In your new GitHub repo, go to Settings → Secrets and variables → Actions:

Add these secrets:
- `NETLIFY_AUTH_TOKEN`: Paste the token from Step 3
- `NETLIFY_SITE_ID`: Your site ID (found in Netlify dashboard → Site settings → General → Site details)

### Step 6: Enable GitHub Actions (done automatically when you push)

## How It Works

Every day at 6:00 AM UTC:
1. GitHub Actions runs the workflow
2. Fetches latest news from Google News RSS
3. Generates HTML briefing with current date
4. Checks database for duplicates
5. Commits and pushes to GitHub
6. Netlify auto-deploys from GitHub
7. Your Substack iframe automatically shows latest version

## Files Structure

```
daily-news-briefing/
├── .github/
│   └── workflows/
│       └── daily-briefing.yml    # GitHub Actions workflow
├── generate-briefing.py           # Main generation script
├── manage-news-database.py       # Duplicate checking
├── news-database.json            # 30-day tracking
├── templates/
│   └── briefing-template.html    # HTML template
└── README.md
```

## Substack Integration

Once deployed, use this iframe in your Substack posts:

```html
<iframe
  src="https://your-site-name.netlify.app/latest.html"
  width="100%"
  height="800px"
  style="border: 1px solid #e2e8f0; border-radius: 8px;"
  loading="lazy">
</iframe>

<p><a href="https://your-site-name.netlify.app/latest.html" target="_blank">
  Read today's full briefing →
</a></p>
```

The `/latest.html` URL always points to today's briefing!

## Manual Trigger (Optional)

Want to generate a briefing right now?
1. Go to your GitHub repo → Actions tab
2. Click "Daily News Briefing" workflow
3. Click "Run workflow" button
4. Wait 2-3 minutes for completion

## Customization

### Change Schedule
Edit `.github/workflows/daily-briefing.yml`:
```yaml
schedule:
  - cron: '0 6 * * *'  # 6:00 AM UTC daily
```

### Change News Sources
Edit `generate-briefing.py`:
```python
NEWS_SOURCES = [
    "https://news.google.com/rss?hl=en-US&gl=US&ceid=US:en",
    "https://news.google.com/rss/search?q=AI+OR+artificial+intelligence&hl=en-US",
    # Add more RSS feeds here
]
```

### Customize Template
Edit `templates/briefing-template.html` to change:
- Colors and styling
- Layout and sections
- Font sizes
- Add/remove features

## Troubleshooting

### "Deployment failed"
- Check Netlify auth token is correct
- Verify site ID matches your Netlify site
- Check GitHub Actions logs for errors

### "No news found"
- Google News RSS might be temporarily unavailable
- Check if your internet connection is working
- Try manual trigger to test

### "Duplicate headlines detected"
- This is good! It means the database is working
- Review the duplicates and adjust your news sources
- Or manually edit the database if needed

## Cost

**100% Free:**
- GitHub Actions: 2,000 minutes/month free (uses ~5 minutes/day = 150/month)
- Netlify: 100GB bandwidth/month free (uses ~1GB/month for text HTML)
- Google News RSS: Free, no API key needed

## Next Steps

1. ✅ Complete the 6-step setup above
2. ✅ Test with manual trigger
3. ✅ Verify deployment works
4. ✅ Add iframe to your Substack
5. ✅ Let it run automatically!

## Need Help?

- GitHub Actions docs: https://docs.github.com/en/actions
- Netlify docs: https://docs.netlify.com
- Google News RSS: https://support.google.com/news/rss/

---

**Estimated setup time:** 10 minutes one-time
**Ongoing maintenance:** Zero (fully automated)
**Daily cost:** $0
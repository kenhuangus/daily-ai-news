#!/usr/bin/env python3
"""
Manage the 30-day news database to prevent duplicate reporting.
Usage:
  python manage-news-database.py check <headlines_file>  - Check if headlines are duplicates
  python manage-news-database.py add <date> <file> <headlines_file>  - Add new report
  python manage-news-database.py clean  - Remove entries older than 30 days
"""

import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

DB_FILE = Path(__file__).parent / "news-database.json"

def load_db():
    if DB_FILE.exists():
        with open(DB_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {"version": "1.0", "last_updated": "", "description": "", "articles": []}

def save_db(db):
    db["last_updated"] = datetime.now().strftime("%Y-%m-%d")
    with open(DB_FILE, 'w', encoding='utf-8') as f:
        json.dump(db, f, indent=2, ensure_ascii=False)

def check_duplicates(headlines):
    """Check if any headlines were reported in the last 30 days."""
    db = load_db()
    cutoff = datetime.now() - timedelta(days=30)

    duplicates = []
    for article in db["articles"]:
        article_date = datetime.strptime(article["date"], "%Y-%m-%d")
        if article_date < cutoff:
            continue

        for published_headline in article["headlines"]:
            for new_headline in headlines:
                # Simple similarity check (you can enhance this)
                if new_headline.lower() in published_headline.lower() or \
                   published_headline.lower() in new_headline.lower():
                    duplicates.append({
                        "new": new_headline,
                        "published": published_headline,
                        "date": article["date"]
                    })

    return duplicates

def add_report(date, filename, headlines):
    """Add a new report to the database."""
    db = load_db()

    # Remove any existing entry for this date
    db["articles"] = [a for a in db["articles"] if a["date"] != date]

    # Add new entry
    db["articles"].append({
        "date": date,
        "file": filename,
        "headlines": headlines,
        "themes": []  # You can extract themes automatically
    })

    save_db(db)
    print(f"✅ Added report for {date} with {len(headlines)} headlines")

def clean_old_entries():
    """Remove entries older than 30 days."""
    db = load_db()
    cutoff = datetime.now() - timedelta(days=30)

    original_count = len(db["articles"])
    db["articles"] = [
        a for a in db["articles"]
        if datetime.strptime(a["date"], "%Y-%m-%d") >= cutoff
    ]
    removed_count = original_count - len(db["articles"])

    save_db(db)
    print(f"✅ Cleaned database: removed {removed_count} old entries, {len(db['articles'])} remaining")

def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    command = sys.argv[1]

    if command == "check":
        if len(sys.argv) < 3:
            print("Usage: python manage-news-database.py check <headlines_file>")
            sys.exit(1)

        headlines_file = Path(sys.argv[2])
        with open(headlines_file, 'r', encoding='utf-8') as f:
            headlines = json.load(f)

        duplicates = check_duplicates(headlines)

        if duplicates:
            print(f"WARNING: Found {len(duplicates)} potential duplicates:")
            for dup in duplicates:
                print(f"  - New: {dup['new']}")
                print(f"    Published: {dup['published']} ({dup['date']})")
                print()
            sys.exit(1)  # Exit with error code
        else:
            print("SUCCESS: No duplicates found in the last 30 days")
            sys.exit(0)

    elif command == "add":
        if len(sys.argv) < 5:
            print("Usage: python manage-news-database.py add <date> <filename> <headlines_file>")
            sys.exit(1)

        date = sys.argv[2]
        filename = sys.argv[3]
        headlines_file = Path(sys.argv[4])

        with open(headlines_file, 'r', encoding='utf-8') as f:
            headlines = json.load(f)

        add_report(date, filename, headlines)

    elif command == "clean":
        clean_old_entries()

    else:
        print(f"Unknown command: {command}")
        print(__doc__)
        sys.exit(1)

if __name__ == "__main__":
    main()
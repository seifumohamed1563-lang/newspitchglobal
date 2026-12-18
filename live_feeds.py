import html
import json
import re
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import quote_plus
from urllib.request import Request, urlopen

TIMEOUT = 10
PER_FEED_LIMIT = 8

LIVE_FEEDS = [
    ("football", "BBC Football", "https://feeds.bbci.co.uk/sport/football/rss.xml"),
    ("football", "ESPN Soccer", "https://www.espn.com/espn/rss/soccer/news"),
    ("football", "Sky Sports", "https://www.skysports.com/rss/12040"),
    ("basketball", "ESPN NBA", "https://www.espn.com/espn/rss/nba/news"),
    ("american-football", "ESPN NFL", "https://www.espn.com/espn/rss/nfl/news"),
    ("baseball", "ESPN MLB", "https://www.espn.com/espn/rss/mlb/news"),
    ("hockey", "ESPN NHL", "https://www.espn.com/espn/rss/nhl/news"),
    ("motorsport", "ESPN F1", "https://www.espn.com/espn/rss/rpm/news"),
    ("tennis", "GNews Tennis Live", f"https://news.google.com/rss/search?q={quote_plus('tennis live score match')}&hl=en-US&gl=US&ceid=US:en"),
    ("cricket", "GNews Cricket Live", f"https://news.google.com/rss/search?q={quote_plus('cricket live score match')}&hl=en-US&gl=US&ceid=US:en"),
    ("mma-boxing", "GNews UFC Boxing Live", f"https://news.google.com/rss/search?q={quote_plus('UFC boxing live fight')}&hl=en-US&gl=US&ceid=US:en"),
    ("athletics", "GNews Athletics Olympics", f"https://news.google.com/rss/search?q={quote_plus('athletics olympics live')}&hl=en-US&gl=US&ceid=US:en"),
    ("rugby", "GNews Rugby Live", f"https://news.google.com/rss/search?q={quote_plus('rugby live match')}&hl=en-US&gl=US&ceid=US:en"),
    ("golf", "GNews Golf Live", f"https://news.google.com/rss/search?q={quote_plus('golf leaderboard live')}&hl=en-US&gl=US&ceid=US:en"),
]

def clean_text(text: str) -> str:
    text = re.sub(r"<[^>]+>", "", text or "")
    return re.sub(r"\s+", " ", html.unescape(text)).strip()

def parse_ts(date_str: str) -> float:
    if not date_str:
        return 0.0
    try:
        dt = parsedate_to_datetime(date_str)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.timestamp()
    except Exception:
        return 0.0

def extract_image(item):
    for child in item:
        tag = child.tag.lower()
        if tag.endswith("thumbnail") or tag.endswith("content") or tag == "enclosure":
            url = child.attrib.get("url", "").strip()
            if url.startswith("http"):
                return url
    desc = item.findtext("description") or ""
    m = re.search(r'<img[^>]+src=["\'](https?://[^"\']+)["\']', desc, re.I)
    return html.unescape(m.group(1)) if m else ""

def fetch_one(sport, source, url):
    out = []
    try:
        req = Request(url, headers={"User-Agent": "Mozilla/5.0 NewsPitchGlobal/1.0"})
        with urlopen(req, timeout=TIMEOUT) as r:
            root = ET.fromstring(r.read())
        entries = root.findall(".//item") or root.findall(".//{http://www.w3.org/2005/Atom}entry")
        for e in entries[:PER_FEED_LIMIT]:
            title = clean_text(e.findtext("title") or e.findtext("{http://www.w3.org/2005/Atom}title") or "")
            link = (e.findtext("link") or "").strip()
            if not link:
                el = e.find("{http://www.w3.org/2005/Atom}link")
                if el is not None:
                    link = el.attrib.get("href", "").strip()
            pub = (e.findtext("pubDate") or e.findtext("{http://www.w3.org/2005/Atom}updated") or "").strip()
            if title and link:
                out.append({
                    "sport": sport,
                    "source": source,
                    "title": title,
                    "url": link,
                    "published": pub,
                    "ts": parse_ts(pub),
                    "image": extract_image(e),
                })
    except Exception:
        return []
    return out

def main():
    matches = []
    seen = set()
    with ThreadPoolExecutor(max_workers=14) as pool:
        futs = [pool.submit(fetch_one, s, src, u) for s, src, u in LIVE_FEEDS]
        for f in as_completed(futs):
            for m in f.result():
                if m["url"] not in seen:
                    seen.add(m["url"])
                    matches.append(m)
    matches.sort(key=lambda x: x.get("ts", 0), reverse=True)
    payload = {
        "app": "NewsPitchGlobal",
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "matches": matches[:200],
    }
    with open("live.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()

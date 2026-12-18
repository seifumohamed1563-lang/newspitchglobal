import html
import json
import re
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import quote_plus
from urllib.request import Request, urlopen

TARGET_FEEDS = 500
MAX_WORKERS = 25
PER_FEED_LIMIT = 4
MAX_TOTAL_ITEMS = 1200
TIMEOUT = 10

BASE_FEEDS = [
    ("news", "BBC World", "https://feeds.bbci.co.uk/news/world/rss.xml"),
    ("news", "Al Jazeera", "https://www.aljazeera.com/xml/rss/all.xml"),
    ("news", "The Guardian World", "https://www.theguardian.com/world/rss"),
    ("news", "DW World", "https://rss.dw.com/rdf/rss-en-world"),
    ("news", "France 24", "https://www.france24.com/en/rss"),
    ("news", "NPR World", "https://feeds.npr.org/1004/rss.xml"),
    ("news", "NYT World", "https://rss.nytimes.com/services/xml/rss/nyt/World.xml"),
    ("news", "CBS World", "https://www.cbsnews.com/latest/rss/world"),
    ("news", "NBC World", "https://feeds.nbcnews.com/nbcnews/public/world"),
    ("news", "UN News", "https://news.un.org/feed/subscribe/en/news/all/rss.xml"),
    ("news", "Euronews", "https://www.euronews.com/rss"),
    ("news", "BBC Africa", "https://feeds.bbci.co.uk/news/world/africa/rss.xml"),
    ("news", "AfricaNews", "https://www.africanews.com/feed/rss"),
    ("news", "DW Africa", "https://rss.dw.com/rdf/rss-en-africa"),
    ("sports", "BBC Sport", "https://feeds.bbci.co.uk/sport/rss.xml"),
    ("sports", "BBC Football", "https://feeds.bbci.co.uk/sport/football/rss.xml"),
    ("sports", "ESPN", "https://www.espn.com/espn/rss/news"),
    ("sports", "ESPN Soccer", "https://www.espn.com/espn/rss/soccer/news"),
    ("sports", "Sky Sports", "https://www.skysports.com/rss/12040"),
    ("sports", "The Guardian Football", "https://www.theguardian.com/football/rss"),
    ("sports", "CBS Sports", "https://www.cbssports.com/rss/headlines/"),
    ("sports", "GOAL", "https://www.goal.com/feeds/en/news"),
    ("tech", "TechCrunch", "https://techcrunch.com/feed/"),
    ("tech", "The Verge", "https://www.theverge.com/rss/index.xml"),
    ("tech", "Ars Technica", "https://feeds.arstechnica.com/arstechnica/index"),
    ("video", "YT BBC News", "https://www.youtube.com/feeds/videos.xml?channel_id=UC16niRr50-MSBwiO3YDb3raA"),
    ("video", "YT Sky Sports", "https://www.youtube.com/feeds/videos.xml?channel_id=UCNAf1k0yNjnSI3xLJ7agVHg"),
    ("video", "YT NBA", "https://www.youtube.com/feeds/videos.xml?channel_id=UCWJ2lWNubArHWmf3FIHbfcQ"),
    ("video", "YT Formula 1", "https://www.youtube.com/feeds/videos.xml?channel_id=UCB_qr75-ydFVKSF9Dmo6izg"),
]

COUNTRIES = [
    ("Ethiopia", "ET", "news"), ("Kenya", "KE", "news"), ("Nigeria", "NG", "news"),
    ("South Africa", "ZA", "news"), ("Egypt", "EG", "news"), ("Ghana", "GH", "news"),
    ("Uganda", "UG", "news"), ("Tanzania", "TZ", "news"), ("Morocco", "MA", "news"),
    ("Algeria", "DZ", "news"), ("Tunisia", "TN", "news"), ("Rwanda", "RW", "news"),
    ("Senegal", "SN", "news"), ("Cameroon", "CM", "news"), ("Ivory Coast", "CI", "news"),
    ("Zimbabwe", "ZW", "news"), ("Zambia", "ZM", "news"), ("Botswana", "BW", "news"),
    ("Namibia", "NA", "news"), ("Sudan", "SD", "news"), ("Somalia", "SO", "news"),
    ("Angola", "AO", "news"), ("Mozambique", "MZ", "news"), ("Madagascar", "MG", "news"),
    ("United States", "US", "news"), ("Canada", "CA", "news"), ("Mexico", "MX", "news"),
    ("Brazil", "BR", "news"), ("Argentina", "AR", "news"), ("Colombia", "CO", "news"),
    ("Chile", "CL", "news"), ("Peru", "PE", "news"), ("Uruguay", "UY", "news"),
    ("Venezuela", "VE", "news"), ("Cuba", "CU", "news"), ("Jamaica", "JM", "news"),
    ("United Kingdom", "GB", "news"), ("Germany", "DE", "news"), ("France", "FR", "news"),
    ("Italy", "IT", "news"), ("Spain", "ES", "news"), ("Portugal", "PT", "news"),
    ("Netherlands", "NL", "news"), ("Belgium", "BE", "news"), ("Switzerland", "CH", "news"),
    ("Austria", "AT", "news"), ("Sweden", "SE", "news"), ("Norway", "NO", "news"),
    ("Denmark", "DK", "news"), ("Finland", "FI", "news"), ("Poland", "PL", "news"),
    ("Ukraine", "UA", "news"), ("Greece", "GR", "news"), ("Ireland", "IE", "news"),
    ("Czechia", "CZ", "news"), ("Romania", "RO", "news"), ("Hungary", "HU", "news"),
    ("Croatia", "HR", "news"), ("Serbia", "RS", "news"), ("Turkey", "TR", "news"),
    ("Saudi Arabia", "SA", "news"), ("United Arab Emirates", "AE", "news"),
    ("Qatar", "QA", "news"), ("Israel", "IL", "news"), ("Jordan", "JO", "news"),
    ("Lebanon", "LB", "news"), ("Iraq", "IQ", "news"), ("Iran", "IR", "news"),
    ("Oman", "OM", "news"), ("Kuwait", "KW", "news"), ("Bahrain", "BH", "news"),
    ("India", "IN", "news"), ("China", "CN", "news"), ("Japan", "JP", "news"),
    ("South Korea", "KR", "news"), ("Indonesia", "ID", "news"), ("Pakistan", "PK", "news"),
    ("Bangladesh", "BD", "news"), ("Vietnam", "VN", "news"), ("Thailand", "TH", "news"),
    ("Philippines", "PH", "news"), ("Malaysia", "MY", "news"), ("Singapore", "SG", "news"),
    ("Taiwan", "TW", "news"), ("Sri Lanka", "LK", "news"), ("Nepal", "NP", "news"),
    ("Kazakhstan", "KZ", "news"), ("Australia", "AU", "news"), ("New Zealand", "NZ", "news"),
    ("Iceland", "IS", "news"), ("Estonia", "EE", "news"), ("Latvia", "LV", "news"),
    ("Lithuania", "LT", "news"), ("Slovakia", "SK", "news"), ("Slovenia", "SI", "news"),
    ("Bulgaria", "BG", "news"), ("Cyprus", "CY", "news"), ("Malta", "MT", "news"),
    ("Luxembourg", "LU", "news"), ("Costa Rica", "CR", "news"), ("Panama", "PA", "news"),
    ("Dominican Republic", "DO", "news"), ("Ecuador", "EC", "news"), ("Bolivia", "BO", "news"),
    ("Paraguay", "PY", "news"), ("Mali", "ML", "news"), ("Burkina Faso", "BF", "news"),
    ("Benin", "BJ", "news"), ("Togo", "TG", "news"), ("Niger", "NE", "news"),
    ("Chad", "TD", "news"), ("Gabon", "GA", "news"), ("Congo", "CG", "news"),
    ("Malawi", "MW", "news"), ("Mauritius", "MU", "news"),
]

SPORTS_TOPICS = [
    "Premier League", "La Liga", "Serie A", "Bundesliga", "Ligue 1",
    "UEFA Champions League", "FIFA World Cup", "AFCON", "NBA", "NFL",
    "MLB", "NHL", "Formula 1", "MotoGP", "Tennis Grand Slam",
    "Cricket ICC", "UFC MMA", "Boxing", "Athletics Olympics", "Rugby World Cup",
    "Golf PGA", "Tour de France", "CAF Champions League", "MLS", "Copa America",
]

WORLD_TOPICS = [
    ("news", "Global Diplomacy"), ("news", "United Nations"), ("news", "Global Markets"),
    ("news", "Oil Energy"), ("tech", "Artificial Intelligence"), ("tech", "Cybersecurity"),
    ("tech", "Space Exploration"), ("news", "Climate Change"),
]

def gnews_url(query: str, gl: str = "US") -> str:
    return f"https://news.google.com/rss/search?q={quote_plus(query)}&hl=en-{gl}&gl={gl}&ceid={gl}:en"

def build_500_feeds():
    feeds = list(BASE_FEEDS)
    seen = {u for _, _, u in feeds}
    def add(cat, src, u):
        if len(feeds) >= TARGET_FEEDS or u in seen:
            return
        seen.add(u)
        feeds.append((cat, src, u))

    for name, gl, cat in COUNTRIES:
        add(cat, f"GNews {name}", gnews_url(f"{name} news", gl))
    for name, gl, _ in COUNTRIES:
        add("sports", f"GNews {name} Sports", gnews_url(f"{name} sports football", gl))
    for topic in SPORTS_TOPICS:
        add("sports", f"GNews {topic}", gnews_url(topic, "US"))
    for cat, topic in WORLD_TOPICS:
        add(cat, f"GNews {topic}", gnews_url(topic, "US"))

    i = 1
    while len(feeds) < TARGET_FEEDS:
        name, gl, cat = COUNTRIES[i % len(COUNTRIES)]
        add(cat, f"GNews {name} #{i}", gnews_url(f"{name} breaking headlines", gl))
        i += 1
    return feeds[:TARGET_FEEDS]

def parse_ts(date_str: str) -> float:
    if not date_str:
        return 0.0
    try:
        dt = parsedate_to_datetime(date_str)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.timestamp()
    except Exception:
        try:
            return datetime.fromisoformat(date_str.replace("Z", "+00:00")).timestamp()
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

def extract_video(item, link=""):
    for child in item:
        tag = child.tag.lower()
        if tag == "enclosure" or tag.endswith("content"):
            url = child.attrib.get("url", "").strip()
            vtype = child.attrib.get("type", "").lower()
            if url and ("video" in vtype or url.lower().endswith((".mp4", ".webm", ".m3u8"))):
                return url
    for child in item:
        if child.tag.endswith("videoId") and child.text:
            return f"https://www.youtube.com/embed/{child.text.strip()}"
    if "youtube.com/watch?v=" in link:
        vid = link.split("v=")[-1].split("&")[0]
        return f"https://www.youtube.com/embed/{vid}"
    if "youtu.be/" in link:
        vid = link.split("youtu.be/")[-1].split("?")[0]
        return f"https://www.youtube.com/embed/{vid}"
    return ""

def clean_text(text: str) -> str:
    text = re.sub(r"<[^>]+>", "", text or "")
    return re.sub(r"\s+", " ", html.unescape(text)).strip()

def fetch_one(feed):
    category, source, url = feed
    results = []
    try:
        req = Request(url, headers={"User-Agent": "Mozilla/5.0 NewsPitchGlobal/1.0"})
        with urlopen(req, timeout=TIMEOUT) as resp:
            root = ET.fromstring(resp.read())
        entries = root.findall(".//item") or root.findall(".//{http://www.w3.org/2005/Atom}entry")
        for entry in entries[:PER_FEED_LIMIT]:
            title = clean_text(
                entry.findtext("title")
                or entry.findtext("{http://www.w3.org/2005/Atom}title")
                or ""
            )
            link = (entry.findtext("link") or "").strip()
            if not link:
                link_el = entry.find("{http://www.w3.org/2005/Atom}link")
                if link_el is not None:
                    link = link_el.attrib.get("href", "").strip()
            pub_date = (
                entry.findtext("pubDate")
                or entry.findtext("{http://www.w3.org/2005/Atom}published")
                or entry.findtext("{http://www.w3.org/2005/Atom}updated")
                or ""
            ).strip()
            video = extract_video(entry, link)
            cat = "video" if video else category
            if title and link:
                results.append({
                    "category": cat,
                    "source": source,
                    "title": title,
                    "url": link,
                    "published": pub_date,
                    "ts": parse_ts(pub_date),
                    "image": extract_image(entry),
                    "video": video,
                })
    except Exception:
        return []
    return results

def main():
    feeds = build_500_feeds()
    items = []
    seen = set()
    live_feeds = 0

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        futs = [pool.submit(fetch_one, f) for f in feeds]
        for fut in as_completed(futs):
            batch = fut.result()
            if batch:
                live_feeds += 1
            for item in batch:
                if item["url"] not in seen:
                    seen.add(item["url"])
                    items.append(item)

    items.sort(key=lambda x: x.get("ts", 0), reverse=True)
    items = items[:MAX_TOTAL_ITEMS]

    payload = {
        "app": "NewsPitchGlobal",
        "feeds_generated": len(feeds),
        "feeds_with_items": live_feeds,
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "items": items,
    }
    with open("feed.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()

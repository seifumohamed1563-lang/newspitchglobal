import hashlib
import json
import os
import re
import time
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

INGEST_URL = os.getenv(
    "NPG_INGEST_URL",
    "https://npg-api.seifumohamed9014.workers.dev/api/ingest",
)
INGEST_SECRET = os.getenv("NPG_INGEST_SECRET", "NPG_2026_SECRET")
POLL_SECONDS = int(os.getenv("NPG_POLL_SECONDS", "15"))
MAX_ITEMS = int(os.getenv("NPG_MAX_ITEMS", "60"))

FEEDS = [
    ("world", "BBC News", "https://feeds.bbci.co.uk/news/world/rss.xml"),
    ("tech", "TechCrunch", "https://techcrunch.com/feed/"),
    ("business", "CNBC", "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=100003114"),
    ("sports", "ESPN", "https://www.espn.com/espn/rss/news"),
]

HEADERS = {
    "User-Agent": "NewsPitchGlobal-Worker/1.0 (+https://npg-api.seifumohamed9014.workers.dev)",
    "Accept": "application/rss+xml, application/xml, text/xml, */*",
}


def fetch_text(url: str, timeout: int = 12) -> str:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def extract_media(elem: ET.Element, link: str = "") -> tuple[str, str, str]:
    image = ""
    video = ""
    video_type = ""

    yt_vid = elem.findtext("{http://www.youtube.com/xml/schemas/2015}videoId")
    if yt_vid:
        vid = yt_vid.strip()
        return (
            f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg",
            f"https://www.youtube.com/embed/{vid}",
            "youtube",
        )

    yt_match = re.search(r"(?:v=|youtu\.be/|shorts/)([A-Za-z0-9_-]{6,})", link or "")
    if yt_match:
        vid = yt_match.group(1)
        image = f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"
        video = f"https://www.youtube.com/embed/{vid}"
        video_type = "youtube"

    for tag in ("{http://search.yahoo.com/mrss/}content", "{http://search.yahoo.com/mrss/}thumbnail"):
        for node in elem.findall(tag):
            url = (node.attrib.get("url") or "").strip()
            mime = (node.attrib.get("type") or node.attrib.get("medium") or "").lower()
            if not url:
                continue
            if "video" in mime or url.lower().endswith((".mp4", ".webm", ".m3u8")):
                video = video or url
                video_type = video_type or "mp4"
            elif not image:
                image = url

    for enclosure in elem.findall("enclosure"):
        url = (enclosure.attrib.get("url") or "").strip()
        mime = (enclosure.attrib.get("type") or "").lower()
        if not url:
            continue
        if mime.startswith("video/") or url.lower().endswith((".mp4", ".webm", ".m3u8")):
            video = video or url
            video_type = video_type or "mp4"
        elif (mime.startswith("image/") or not mime) and not image:
            image = url

    return image, video, video_type


def parse_feed(category: str, source: str, xml_text: str) -> list[dict]:
    root = ET.fromstring(xml_text)
    items = []

    for item in root.findall(".//item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        pub_date = (item.findtext("pubDate") or "").strip() or datetime.now(timezone.utc).isoformat()
        if not title or not link:
            continue
        image, video, video_type = extract_media(item, link)
        item_id = hashlib.sha1(f"{source}|{link}|{title}".encode("utf-8")).hexdigest()[:16]
        items.append({
            "id": item_id,
            "category": category,
            "source": source,
            "title": title,
            "url": link,
            "image": image,
            "video": video,
            "video_type": video_type,
            "published_at": pub_date,
        })

    atom_ns = {"a": "http://www.w3.org/2005/Atom"}
    for entry in root.findall(".//a:entry", atom_ns):
        title = (entry.findtext("a:title", namespaces=atom_ns) or "").strip()
        link_el = entry.find("a:link", atom_ns)
        link = (link_el.attrib.get("href", "") if link_el is not None else "").strip()
        updated = (
            entry.findtext("a:updated", namespaces=atom_ns)
            or entry.findtext("a:published", namespaces=atom_ns)
            or datetime.now(timezone.utc).isoformat()
        ).strip()
        if not title or not link:
            continue
        image, video, video_type = extract_media(entry, link)
        item_id = hashlib.sha1(f"{source}|{link}|{title}".encode("utf-8")).hexdigest()[:16]
        items.append({
            "id": item_id,
            "category": category,
            "source": source,
            "title": title,
            "url": link,
            "image": image,
            "video": video,
            "video_type": video_type,
            "published_at": updated,
        })

    return items


def collect_items() -> list[dict]:
    seen = set()
    merged = []
    for category, source, url in FEEDS:
        try:
            xml_text = fetch_text(url)
            for item in parse_feed(category, source, xml_text):
                key = item["url"] or item["id"]
                if key in seen:
                    continue
                seen.add(key)
                merged.append(item)
        except Exception as exc:
            print(f"[WARN] Feed failed ({source}): {exc}", flush=True)
    return merged[:MAX_ITEMS]


def push_ingest(items: list[dict]) -> None:
    payload = json.dumps({
        "app": "NewsPitchGlobal",
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "items": items,
    }).encode("utf-8")

    req = urllib.request.Request(
        INGEST_URL,
        data=payload,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {INGEST_SECRET}",
            "X-NPG-Secret": INGEST_SECRET,
        },
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        body = resp.read().decode("utf-8", errors="replace")
        print(f"[OK] Ingest {resp.status} • items={len(items)} • {body[:120]}", flush=True)


def run_once() -> None:
    items = collect_items()
    if items:
        push_ingest(items)
    else:
        print("[WARN] No items collected; skipping ingest.", flush=True)


def run_loop() -> None:
    print(f"Starting worker_loop -> {INGEST_URL} (every {POLL_SECONDS}s)", flush=True)
    while True:
        started = time.monotonic()
        try:
            run_once()
        except Exception as exc:
            print(f"[ERR] Cycle failed: {exc}", flush=True)
        time.sleep(max(1.0, POLL_SECONDS - (time.monotonic() - started)))


if __name__ == "__main__":
    if os.getenv("NPG_ONCE") == "1":
        run_once()
    else:
        run_loop()

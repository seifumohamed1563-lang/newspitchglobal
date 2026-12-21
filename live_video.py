import os
import httpx

YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY", "")


async def fetch_live_videos(queries: list[str], max_per_query: int = 8) -> list[dict]:
    if not YOUTUBE_API_KEY:
        return []

    videos_by_id: dict[str, dict] = {}

    async with httpx.AsyncClient(timeout=15.0) as client:
        for q in queries:
            resp = await client.get(
                "https://www.googleapis.com/youtube/v3/search",
                params={
                    "part": "snippet",
                    "type": "video",
                    "eventType": "live",
                    "q": q,
                    "maxResults": max_per_query,
                    "order": "date",
                    "key": YOUTUBE_API_KEY,
                },
            )
            if resp.status_code != 200:
                continue

            for item in resp.json().get("items", []):
                vid = (item.get("id") or {}).get("videoId")
                sn = item.get("snippet", {})
                if not vid:
                    continue
                thumbs = sn.get("thumbnails", {})
                thumb = (
                    thumbs.get("high")
                    or thumbs.get("medium")
                    or thumbs.get("default")
                    or {}
                ).get("url", "")
                videos_by_id[vid] = {
                    "video_id": vid,
                    "watch_url": f"https://youtu.be/{vid}",
                    "title": sn.get("title", ""),
                    "channel_title": sn.get("channelTitle", ""),
                    "published_at": sn.get("publishedAt", ""),
                    "thumbnail": thumb,
                    "is_live": True,
                }

        if not videos_by_id:
            return []

        ids = list(videos_by_id.keys())
        verified_live: list[dict] = []

        for i in range(0, len(ids), 50):
            chunk = ids[i : i + 50]
            resp = await client.get(
                "https://www.googleapis.com/youtube/v3/videos",
                params={
                    "part": "snippet,liveStreamingDetails",
                    "id": ",".join(chunk),
                    "key": YOUTUBE_API_KEY,
                },
            )
            if resp.status_code != 200:
                continue

            for item in resp.json().get("items", []):
                vid = item.get("id")
                lsd = item.get("liveStreamingDetails") or {}
                sn = item.get("snippet", {})
                if lsd.get("actualStartTime") and not lsd.get("actualEndTime"):
                    entry = videos_by_id.get(vid, {})
                    entry.update(
                        {
                            "concurrent_viewers": int(
                                lsd.get("concurrentViewers", 0) or 0
                            ),
                            "actual_start_time": lsd.get("actualStartTime"),
                            "live_broadcast_content": sn.get(
                                "liveBroadcastContent", "live"
                            ),
                        }
                    )
                    verified_live.append(entry)

    verified_live.sort(
        key=lambda x: (x.get("concurrent_viewers", 0), x.get("published_at", "")),
        reverse=True,
    )
    return verified_live

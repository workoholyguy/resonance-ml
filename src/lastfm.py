import os
from typing import Optional

import requests
from dotenv import load_dotenv

load_dotenv()

_BASE_URL = "https://ws.audioscrobbler.com/2.0/"


def fetch_top_tracks(tag: str, limit: int = 5) -> list[dict]:
    """Return up to `limit` top tracks for a Last.fm tag as {name, artist} dicts."""
    api_key = os.getenv("LASTFM_API_KEY")
    if not api_key:
        return []

    try:
        r = requests.get(
            _BASE_URL,
            params={
                "method": "tag.getTopTracks",
                "tag": tag,
                "limit": limit,
                "api_key": api_key,
                "format": "json",
            },
            timeout=10,
        )
        r.raise_for_status()
        tracks = r.json().get("tracks", {}).get("track", [])
        return [{"name": t["name"], "artist": t["artist"]["name"]} for t in tracks]
    except Exception:
        return []


def lastfm_available() -> bool:
    return bool(os.getenv("LASTFM_API_KEY"))

"""
Spotify playlist / album scraper.

Fetches track names from Spotify's embed page __NEXT_DATA__ JSON — no API key
required, no OAuth, no rate-limit headaches. The embed lists at most 100
tracks; fetch_spotify_playlist_full() tops that up from the official Web API
only when the cap is hit (see the bottom of this module).

Returns a SpotifyPlaylistResult dataclass with:
  sp_type    – "playlist" or "album"
  pl_name    – human-readable title (falls back to sp_type.title())
  tracks     – list of "Track Name Artist Name" strings ready for search
"""

from __future__ import annotations

import base64
import json
import os
import re
import time
from dataclasses import dataclass, field
from typing import List
from urllib.parse import urlparse

import ssl
import aiohttp

# Windows doesn't ship root CA certificates that Python's ssl module can use,
# so we create a permissive SSL context that skips certificate chain verification.
_SSL_CTX = ssl.create_default_context()
_SSL_CTX.check_hostname = False
_SSL_CTX.verify_mode = ssl.CERT_NONE

_EMBED_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

_NEXT_DATA_RE = re.compile(
    r'<script id="__NEXT_DATA__" type="application/json">(.+?)</script>',
    re.DOTALL,
)


@dataclass
class SpotifyPlaylistResult:
    sp_type: str
    pl_name: str
    tracks: List[str] = field(default_factory=list)              # "Title Artist" search strings
    track_pairs: List[tuple] = field(default_factory=list)        # (title, artist) tuples
    source_count: int = 0                                          # entries in the source list, incl. skipped untitled ones


def _find_track_list(obj, depth: int = 0):
    """Recursively search for the first 'trackList' list in a JSON object."""
    if depth > 12:
        return []
    if isinstance(obj, dict):
        if "trackList" in obj and isinstance(obj["trackList"], list):
            return obj["trackList"]
        for v in obj.values():
            result = _find_track_list(v, depth + 1)
            if result:
                return result
    elif isinstance(obj, list):
        for item in obj:
            result = _find_track_list(item, depth + 1)
            if result:
                return result
    return []


async def scrape_spotify_playlist(url: str) -> SpotifyPlaylistResult | None:
    """
    Scrape track names for a Spotify playlist or album URL.

    Args:
        url: Full Spotify playlist/album URL (tracking params already stripped).

    Returns:
        SpotifyPlaylistResult on success, None if scraping failed or no tracks found.
    """
    path = urlparse(url).path
    sp_type = "playlist" if "/playlist/" in url else "album"
    sp_id = path.split("/")[-1]
    embed_url = f"https://open.spotify.com/embed/{sp_type}/{sp_id}"

    connector = aiohttp.TCPConnector(ssl=_SSL_CTX)
    async with aiohttp.ClientSession(headers=_EMBED_HEADERS, connector=connector) as session:
        async with session.get(embed_url, timeout=aiohttp.ClientTimeout(total=10)) as resp:
            html = await resp.text()

        match = _NEXT_DATA_RE.search(html)
        if not match:
            return None

        next_data = json.loads(match.group(1))

        # Attempt to extract the playlist / album name from the data tree
        pl_name = sp_type.title()
        try:
            entity = (
                next_data["props"]["pageProps"]
                .get("state", {})
                .get("data", {})
                .get(sp_type, {})
            )
            pl_name = entity.get("name", pl_name) or pl_name
        except Exception:
            pass

        # Try oEmbed as a name fallback while we still have the session
        if pl_name == sp_type.title():
            try:
                oembed_url = f"https://open.spotify.com/oembed?url={url}"
                async with session.get(oembed_url, timeout=aiohttp.ClientTimeout(total=5)) as oe_resp:
                    if oe_resp.status == 200:
                        oe_data = await oe_resp.json()
                        pl_name = oe_data.get("title", pl_name)
            except Exception:
                pass

        track_list = _find_track_list(next_data)
        if not track_list:
            return None

        tracks = []
        track_pairs = []
        for item in track_list:
            title = item.get("title", "").strip()
            subtitle = item.get("subtitle", "").strip()
            if title:
                entry = f"{title} {subtitle}".strip() if subtitle else title
                tracks.append(entry)
                track_pairs.append((title, subtitle))

        if not tracks:
            return None

        return SpotifyPlaylistResult(
            sp_type=sp_type, pl_name=pl_name, tracks=tracks, track_pairs=track_pairs,
            source_count=len(track_list),
        )


# ── Full track lists past the embed cap (official Spotify Web API) ──────────
#
# Spotify's embed page lists at most 100 tracks and states no total. When it
# returns exactly that many the list was probably cut off, so the official Web
# API (client-credentials flow) is asked for the full list. Shorter lists never
# touch the API. Requires SPOTIFY_CLIENT_ID / SPOTIFY_CLIENT_SECRET in the bot's
# .env; without them, or if Spotify refuses, the embed result is used as-is.

EMBED_TRACK_CAP = 100
_API_MAX_TRACKS = 1000  # hard stop so a giant playlist can't stall an import
_API_TIMEOUT = aiohttp.ClientTimeout(total=10)
_token_cache: dict = {"token": None, "expires_at": 0.0}


async def _api_token(session: aiohttp.ClientSession) -> str | None:
    """Client-credentials token, cached until shortly before it expires."""
    client_id = os.getenv("SPOTIFY_CLIENT_ID")
    client_secret = os.getenv("SPOTIFY_CLIENT_SECRET")
    if not client_id or not client_secret:
        return None
    if _token_cache["token"] and time.time() < _token_cache["expires_at"]:
        return _token_cache["token"]

    basic = base64.b64encode(f"{client_id}:{client_secret}".encode()).decode()
    async with session.post(
        "https://accounts.spotify.com/api/token",
        data={"grant_type": "client_credentials"},
        headers={"Authorization": f"Basic {basic}"},
        timeout=_API_TIMEOUT,
    ) as resp:
        if resp.status != 200:
            print(f"[WARN] Spotify token request failed: HTTP {resp.status}")
            return None
        data = await resp.json()
    _token_cache["token"] = data["access_token"]
    _token_cache["expires_at"] = time.time() + int(data.get("expires_in", 3600)) - 60
    return _token_cache["token"]


async def _fetch_via_web_api(sp_type: str, sp_id: str) -> SpotifyPlaylistResult | None:
    """Every track of a playlist/album via the Web API, following pagination."""
    connector = aiohttp.TCPConnector(ssl=_SSL_CTX)
    async with aiohttp.ClientSession(connector=connector) as session:
        token = await _api_token(session)
        if not token:
            return None
        headers = {"Authorization": f"Bearer {token}"}

        async with session.get(
            f"https://api.spotify.com/v1/{sp_type}s/{sp_id}",
            params={"fields": "name"} if sp_type == "playlist" else None,
            headers=headers,
            timeout=_API_TIMEOUT,
        ) as resp:
            if resp.status != 200:
                print(f"[WARN] Spotify API {sp_type} lookup failed: HTTP {resp.status}")
                return None
            pl_name = (await resp.json()).get("name") or sp_type.title()

        if sp_type == "playlist":
            next_url = f"https://api.spotify.com/v1/playlists/{sp_id}/tracks"
            params = {"limit": 100, "fields": "next,items(track(name,artists(name)))"}
        else:
            next_url = f"https://api.spotify.com/v1/albums/{sp_id}/tracks"
            params = {"limit": 50}

        tracks: List[str] = []
        track_pairs: List[tuple] = []
        while next_url and len(track_pairs) < _API_MAX_TRACKS:
            async with session.get(next_url, params=params, headers=headers, timeout=_API_TIMEOUT) as resp:
                if resp.status != 200:
                    print(f"[WARN] Spotify API track page failed: HTTP {resp.status}")
                    break
                page = await resp.json()
            params = None  # the "next" URL already carries its query string
            next_url = page.get("next")
            for item in page.get("items", []):
                track = item.get("track") if sp_type == "playlist" else item
                if not track or not track.get("name"):
                    continue  # removed / local / unavailable entries
                title = track["name"].strip()
                artist = ", ".join(a["name"] for a in track.get("artists", []) if a.get("name"))
                tracks.append(f"{title} {artist}".strip())
                track_pairs.append((title, artist))

    if not track_pairs:
        return None
    return SpotifyPlaylistResult(
        sp_type=sp_type, pl_name=pl_name,
        tracks=tracks[:_API_MAX_TRACKS], track_pairs=track_pairs[:_API_MAX_TRACKS],
    )


async def fetch_spotify_playlist_full(url: str) -> SpotifyPlaylistResult | None:
    """
    Embed scraper first (free, no keys). Only when it hits the 100-track embed
    cap is the Web API used to get the rest; any API failure falls back to the
    embed result.
    """
    scraped = await scrape_spotify_playlist(url)
    # Compare the embed's raw entry count, not the usable tracks: region-locked
    # entries come back untitled and are skipped, so a capped 100-entry embed
    # can yield fewer than 100 tracks.
    if scraped is not None and scraped.source_count < EMBED_TRACK_CAP:
        return scraped  # complete list: the embed only truncates at the cap

    sp_type = "playlist" if "/playlist/" in url else "album"
    sp_id = urlparse(url).path.rstrip("/").split("/")[-1]
    try:
        full = await _fetch_via_web_api(sp_type, sp_id)
    except Exception as e:
        print(f"[WARN] Spotify Web API fetch failed, using embed result: {e}")
        full = None
    if full is not None and (scraped is None or len(full.track_pairs) > len(scraped.track_pairs)):
        return full
    return scraped

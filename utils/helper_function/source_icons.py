"""
source_icons — icon images for music sources, for the image cards.

Uses the bot's own source emojis from bots/<bot>/emojis.py (the same icons the
player card shows), fetched once from Discord's CDN and cached in memory for
the life of the process. Missing or failed icons simply return None; the card
draws a letter badge instead.
"""
from __future__ import annotations

import asyncio
import re

import aiohttp

import emojis

# Source names as stored in user_source_stats (see voltricx_event.platform_data).
_SOURCE_EMOJI = {
    "youtube": "YOUTUBE",
    "youtube music": "YTMUSIC",
    "spotify": "SPOTIFY",
    "jiosaavn": "JIOSAAVN",
    "soundcloud": "SOUNDCLOUD",
    "deezer": "DEEZER",
    "apple music": "APPLE_MUSIC",
    "yt-dlp": "YTDLP",
}
_EMOJI_ID = re.compile(r"<a?:\w+:(\d+)>")
_CDN = "https://cdn.discordapp.com/emojis/{id}.png?size=64"

_cache: dict[str, bytes | None] = {}


def _emoji_url(source: str) -> str | None:
    attr = _SOURCE_EMOJI.get(source.strip().lower())
    match = _EMOJI_ID.search(getattr(emojis, attr, "") or "") if attr else None
    return _CDN.format(id=match.group(1)) if match else None


async def fetch_icons(sources: list[str]) -> dict[str, bytes]:
    """Icon PNG bytes for each source that has one, keyed by source name."""
    todo = [s for s in dict.fromkeys(sources) if s not in _cache]
    if todo:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=6)) as session:
            async def one(source: str) -> None:
                url = _emoji_url(source)
                data = None
                if url:
                    try:
                        async with session.get(url) as resp:
                            if resp.status == 200:
                                data = await resp.read()
                    except Exception:
                        data = None
                # Cache misses too, but only when there is no emoji at all;
                # a failed download is retried next time.
                if data is not None or url is None:
                    _cache[source] = data

            await asyncio.gather(*(one(s) for s in todo))
    return {s: _cache[s] for s in sources if _cache.get(s)}

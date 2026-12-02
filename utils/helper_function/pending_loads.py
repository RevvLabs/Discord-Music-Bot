"""
pending_loads — songs that are still waiting to be resolved into the queue
===========================================================================
Favorites, saved playlists and Spotify links don't put every song on the
player queue at once: a background task resolves them one by one. Until a song
is resolved it lives in a plain list owned by that task, out of reach of
commands such as /shuffle.

Background loaders register their pending list here and consume it with
``items.pop(0)`` — so anything that reorders the list in place (shuffle_queue)
changes what gets loaded next, and emptying it (clear) stops the loader.

The saved-playlist backlog (cogs.commands.playlist session "remaining") is a
separate store with its own lifecycle; the helpers below include it so callers
see one combined "waiting to load" view.
"""
from __future__ import annotations

import random
from typing import Callable

# guild_id -> [(pending list, item -> title)] still being consumed by loaders
_pending: dict[int, list[tuple[list, Callable[[object], str]]]] = {}


def register(guild_id: int, items: list, title_of: Callable[[object], str]) -> list:
    """Track ``items`` as pending for this guild. Returns the same list."""
    _pending.setdefault(guild_id, []).append((items, title_of))
    return items


def release(guild_id: int, items: list) -> None:
    """Stop tracking ``items`` (call when its loader finishes)."""
    entries = _pending.get(guild_id)
    if not entries:
        return
    entries[:] = [e for e in entries if e[0] is not items]
    if not entries:
        _pending.pop(guild_id, None)


def _playlist_remaining(guild_id: int) -> list:
    from cogs.commands.playlist import get_playlist_session

    session = get_playlist_session(guild_id)
    return session["remaining"] if session else []


def pending_count(guild_id: int) -> int:
    """How many songs are still waiting to be loaded into the queue."""
    loaders = sum(len(items) for items, _ in _pending.get(guild_id, []))
    return loaders + len(_playlist_remaining(guild_id))


def pending_titles(guild_id: int) -> list[str]:
    """Names of songs still waiting to load, in the order they will load."""
    titles = [title_of(item) for items, title_of in _pending.get(guild_id, []) for item in items]
    titles += [song[0] for song in _playlist_remaining(guild_id)]
    return titles


def clear(guild_id: int) -> None:
    """Drop every pending song for this guild; running loaders then stop."""
    for items, _ in _pending.pop(guild_id, []):
        items.clear()


def shuffle_queue(player) -> None:
    """
    Shuffle the player queue AND every pending lazy-load list for its guild,
    so songs that haven't loaded yet also come in random order.
    """
    guild_id = player.guild.id
    player.queue.shuffle()

    for items, _ in _pending.get(guild_id, []):
        random.shuffle(items)
    random.shuffle(_playlist_remaining(guild_id))

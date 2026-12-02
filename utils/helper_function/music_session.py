"""Single owner of music-session teardown.

A "music session" starts when a track starts (``player.session_active = True``,
set in ``on_voltricx_track_start``) and ends exactly once, whichever happens first:

* queue / autoplay / playlist exhausted     -> on_voltricx_track_end
* every human left the bot's voice channel  -> AutoStop (cogs/events/alone.py)
* player idle past ``inactive_timeout``      -> on_voltricx_inactive_player
* /stop, stop button, /disconnect            -> the command itself (notify=False)
* bot kicked / disconnected / player killed  -> on_mewzik_player_destroyed

``end_session`` is idempotent (guarded by ``player.session_active``) so every
path can call it without double "Session Over" messages or double cleanup.
"""
import discord
import voltricx

from utils.helper_function.unified_cache_manager import unified_cache
from utils.helper_function.session_manager import session_manager
from utils.embed_designs import session as session_design


async def is_247_enabled(bot, guild_id: int) -> bool:
    """/setup guilds keep the bot in the setup VC permanently (24/7 mode)."""
    bot_id = bot.user.id if bot.user else 0
    return await unified_cache.get_channel_set_data(guild_id, bot_id) is not None


def reset_player_state(player) -> None:
    """Drop queued tracks and per-session player settings (loop, filters, autoplay, history)."""
    if isinstance(player.queue, voltricx.Queue):
        player.queue.mode = voltricx.QueueMode.normal
    player.queue.clear()
    player.filters.reset()
    player.filter_name = "None"
    player.filter_status = False
    player._autoplay = voltricx.AutoPlayMode.partial  # autoplay has no setter
    # 24/7 players outlive sessions: never carry recommendations or the last
    # session's history into the next one. `is not None`, not truthiness —
    # an empty voltricx Queue is falsy.
    player.auto_queue.clear()
    if player.auto_queue.history is not None:
        player.auto_queue.history.clear()
    if player.queue.history is not None:
        player.queue.history.clear()


async def play_previous(player):
    """
    Go back one song. Returns the track now playing, or None if there is no
    previous song.

    voltricx adds every played queue track to history, including the one
    playing now, so the newest entry is usually the current song: drop it,
    then replay the entry before it (it is re-added to history when it
    starts). AutoPlay tracks are recorded in auto_queue.history instead, so
    the current song is only dropped when it really is the newest entry.
    Repeated calls walk further back. Used by /previous and the player card's
    back button.
    """
    history = player.queue.history
    if history is None:
        return None
    current = player.current
    drop_current = (
        current is not None and len(history) > 0
        and history[-1].identifier == current.identifier
    )
    if len(history) - int(drop_current) < 1:
        return None
    if drop_current:
        history.pop()
    previous_track = history.pop()
    player.queue.put_at_front(previous_track)
    await player.skip(force=True)
    return previous_track


async def toggle_autoplay(player) -> bool:
    """
    Flip autoplay for this player and return the new state (True = on).

    "On" is voltricx's AutoPlayMode.enabled: when the queue runs dry it plays
    songs similar to recent ones (Deezer / Spotify recommendations and YouTube
    mixes), using a random cached song only as a fallback. "Off" is
    AutoPlayMode.partial, which simply stops at the end of the queue.

    Used by both the /autoplay command and the settings-panel button.
    """
    if player.autoplay == voltricx.AutoPlayMode.enabled:
        player._autoplay = voltricx.AutoPlayMode.partial  # autoplay has no setter
        # Don't let old recommendations play if it's switched back on later.
        player.auto_queue.clear()
        return False

    player._autoplay = voltricx.AutoPlayMode.enabled
    # Turned on while idle: nothing will end to trigger autoplay, so start now
    # from a cached song and fill the auto-queue with songs similar to it.
    if not player.playing and not player.queue:
        track = voltricx.Pool.get_random_cached_track()
        if track is not None:
            await player.play(track, add_history=False, populate=True, max_populate=10)
    return True


async def end_session(player, *, reason: str = "finished", notify: bool = True) -> bool:
    """End the player's music session once. Returns False if it was already ended."""
    if player is None or not getattr(player, "session_active", False):
        return False
    player.session_active = False

    guild = player.guild
    if guild is not None:
        from cogs.commands.playlist import stop_playlist_session
        from utils.helper_function import pending_loads
        stop_playlist_session(guild.id)
        pending_loads.clear(guild.id)
        session_manager.unlock(guild.id)

    channel = player.channel
    if channel:
        try:
            await channel.edit(status="Ready To Play !")
        except (discord.DiscordException, AttributeError):
            pass

    card = getattr(player, "msg", None)
    player.msg = None
    if card is not None:
        try:
            await card.delete()
        except discord.DiscordException:
            pass

    home = getattr(player, "home", None)
    if notify and home is not None:
        try:
            await home.send(view=session_design.session_over(reason))
        except discord.DiscordException:
            pass
    return True

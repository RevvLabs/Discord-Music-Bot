import asyncio
import time
from typing import Any
import discord
from discord.ext import commands
import voltricx
from voltricx.player import Player
from utils.helper_function.VoltricxPlayer import LavaMusic
from utils.helper_function.leaderboard_counter import increment_user_count, increment_user_source
from utils.helper_function.unified_cache_manager import unified_cache
from utils.helper_function.music_session import end_session, is_247_enabled
from utils.embed_designs import session as session_design
from utils.embed_designs import voltricx_events as vx_design
from .player import PlayerCard

# Strong refs for fire-and-forget stats writes (asyncio keeps only weak refs).
_background_tasks: set[asyncio.Task] = set()


def _background(coro) -> None:
    """Run a stats write without blocking the caller; errors are logged, not raised."""
    async def runner():
        try:
            await coro
        except Exception as e:
            print(f"[91m[ERROR] Stats write failed[0m: {e}")

    task = asyncio.create_task(runner())
    _background_tasks.add(task)
    task.add_done_callback(_background_tasks.discard)


class Voltricx_Event(commands.Cog):
    def __init__(self, bot):
        self.bot = bot


    # Platform icons via Google favicon service — stable URLs that never expire,
    # unlike Discord attachment links (which carry an `ex=` expiry timestamp).
    _FAVICON = "https://www.google.com/s2/favicons?domain={}&sz=128"

    platform_data = {
            "spsearch": ("Spotify", _FAVICON.format("spotify.com")),
            "jssearch": ("JioSaavn", _FAVICON.format("jiosaavn.com")),
            "scsearch": ("SoundCloud", _FAVICON.format("soundcloud.com")),
            "ytmsearch": ("YouTube Music", _FAVICON.format("music.youtube.com")),
            "ytsearch": ("YouTube", _FAVICON.format("youtube.com")),
            "spotify": ("Spotify", _FAVICON.format("spotify.com")),
            "dzsearch": ("Deezer", _FAVICON.format("deezer.com")),
            "deezer": ("Deezer", _FAVICON.format("deezer.com")),
            "jiosaavn": ("JioSaavn", _FAVICON.format("jiosaavn.com")),
            "amsearch": ("Apple Music", _FAVICON.format("music.apple.com")),
            "ytdl": ("yt-dlp", _FAVICON.format("youtube.com")),
            "youtube": ("YouTube", _FAVICON.format("youtube.com")),
            "soundcloud": ("SoundCloud", _FAVICON.format("soundcloud.com")),
            "apple_music": ("Apple Music", _FAVICON.format("music.apple.com")),
        }
                        
   
    @commands.Cog.listener()
    async def on_voltricx_track_start(self, player: LavaMusic, track: voltricx.Playable):
        if player is None:
            return

        metadata = player.metadata.get(track, {})
        requestor = metadata.get("requestor", player.client.user)

        duration_ms = track.length
        minutes, seconds = divmod(duration_ms // 1000, 60)
        formatted_duration = f"{minutes:02}m {seconds:02}s"

        source = metadata.get("source")
        if not source or source == "autoplay":
            source = track.source
        
        # Map raw source names to engine keys for icons
        source_map = {
            "youtube": "ytsearch",
            "spotify": "spsearch",
            "deezer": "dzsearch",
            "applemusic": "amsearch",
        }
        source = source_map.get(source, source or "unknown")

        platform, icon_url = self.platform_data.get(source, ("Unknown", " "))

        # Track play count and source per user; listening minutes are credited
        # when the song ends (see _credit_listening_time). Stats are written in
        # the background so a slow database never delays playback or the card.
        self._credit_listening_time(player)
        if requestor and not getattr(requestor, 'bot', True):
            player.listen_session = (track, time.monotonic(), player.guild.id, requestor.id)
            _background(increment_user_count(player.guild.id, requestor.id, count=1))
            _background(increment_user_source(requestor.id, platform))
        
        # A track is playing → a music session is running until end_session().
        player.session_active = True

        previous_card = getattr(player, "msg", None)
        if previous_card is not None:
            player.msg = None
            try:
                await previous_card.delete()
            except discord.NotFound:
                pass
            except discord.Forbidden:
                print(f"Permission error: Bot can't delete the previous message in {previous_card.channel}")
            except Exception as e:
                await self.handle_voltricx_exception(e, "Track Start - Message Deletion")


        # Voice-channel status first: the card below may wait for the queue to settle.
        try:
            voice_channel = player.channel
            await voice_channel.edit(status=f"♪ **{track.title}** - {track.author}")
        except discord.DiscordException as e:
            await self.handle_voltricx_exception(e, "Track Start - Channel Status Update")

        print(f"\033[92m[INFO] Track Started\033[0m: {track.title} in {player.guild.name} (Source: {track.source})")

        if not hasattr(player, 'home') or player.home is None:
            return

        # Permission check before sending embed
        perms = player.home.permissions_for(player.guild.me)
        missing = []
        if not perms.send_messages:
            missing.append("Send Messages")
        if not perms.embed_links:
            missing.append("Embed Links")
        if not perms.view_channel:
            missing.append("View Channel")

        if missing:
            if hasattr(requestor, 'send'):
                try:
                    await requestor.send(f"Missing permission(s) in #{player.home.name}: {', '.join(missing)}. Please grant the bot these permissions.")
                except Exception:
                    pass
            return

        try:
            embed_helper = PlayerCard(self.bot)
            await embed_helper.send_track_embed(player, track, formatted_duration, requestor, platform, icon_url)
        except Exception as e:
            await self.handle_voltricx_exception(e, "Track Start - Embed Sending")
            try:
                await player.home.send(f"Error sending track info: {e}")
            except discord.Forbidden:
                if hasattr(requestor, 'send'):
                    await requestor.send(f"Missing permission: Send Messages in #{player.home.name}. Please grant the bot this permission.")

    def _credit_listening_time(self, player: LavaMusic) -> None:
        """
        Add the minutes the last song actually played to its requester's
        user_counts row. Wall-clock time since it started, capped at the song's
        length, so skips count only what was heard. Called on track end and
        defensively on the next track start, and runs at most once per song.
        The DB write runs in the background.
        """
        session = getattr(player, "listen_session", None)
        if not session:
            return
        player.listen_session = None
        track, started, guild_id, user_id = session
        elapsed_ms = (time.monotonic() - started) * 1000
        length = getattr(track, "length", 0) or 0
        if length > 0:
            elapsed_ms = min(elapsed_ms, length)
        minutes = elapsed_ms / 60000
        if minutes < 0.05:  # under 3 s: ignore instant skips
            return
        _background(increment_user_count(guild_id, user_id, count=0, minutes=minutes))

    @commands.Cog.listener()
    async def on_voltricx_track_end(self, player: LavaMusic, track: voltricx.Playable, reason: str):
        if player is None or player.queue is None:
            return
        self._credit_listening_time(player)

        # Normalise reason to a plain uppercase string regardless of whether
        # voltricx passes a string or an enum object.
        reason_str = str(reason).upper().strip()

        print(f"\033[94m[INFO] Track Ended\033[0m: {track.title} in {player.guild.name} (Reason: {reason_str})")

        # Give voltricx a moment to queue the next track (autoplay / loop).
        await asyncio.sleep(0.5)

        # Player was torn down meanwhile (stop / disconnect / alone) — that path
        # already ended the session.
        if not player._connected:
            return

        guild_id = player.guild.id
        topup_scheduled = False

        # ── Playlist smart-queue top-up ─────────────────────────────────────────
        # Each pending song carries its own requestor/engine, so this batch may
        # be a merge of multiple users' "Play All" calls — that's expected.
        from cogs.commands.playlist import (
            has_playlist_session, advance_playlist_session, _PLAYLIST_TARGET,
        )
        if not topup_scheduled and has_playlist_session(guild_id):
            needed = _PLAYLIST_TARGET - len(player.queue)
            if needed > 0:
                batch = advance_playlist_session(guild_id, needed)
                if batch:
                    asyncio.create_task(self._topup_playlist_queue(player, batch))
                    topup_scheduled = True
        # ─────────────────────────────────────────────────────────────────────

        # Robust check: If no track started but queue is NOT empty, trigger manually.
        if player.current is None and not player.queue.is_empty:
            print(f"\033[93m[WARN] Manual Transition Triggered\033[0m: Queue not empty but current is None in {player.guild.name}.")
            try:
                next_track = player.queue.get()
                await player.play(next_track, replace=True)
                return # Next track started
            except Exception as e:
                await self.handle_voltricx_exception(e, "Track End - Manual Transition")

        if player.current is None and player.queue.is_empty:
            # A topup was just scheduled — it will restart playback once tracks resolve.
            # Don't declare session over yet; the topup task ends it if all resolves fail.
            if topup_scheduled:
                return
            # Autoplay on: voltricx is picking the next song itself (cache pick or
            # recommendation fetch). If it finds nothing, its idle timer fires
            # on_voltricx_inactive_player, which ends the session there.
            if player.autoplay == voltricx.AutoPlayMode.enabled:
                return
            # Nothing left to play. The bot stays in the VC; voltricx's idle timer
            # (inactive_timeout) fires on_voltricx_inactive_player to leave later.
            await end_session(player, reason="finished")

    async def _end_if_still_idle(self, player: LavaMusic) -> None:
        """After a top-up batch: if every resolve failed, nothing will play — end the session."""
        if player._connected and not player.playing and player.current is None and player.queue.is_empty:
            await end_session(player, reason="finished")

    async def _topup_playlist_queue(self, player: LavaMusic, batch: list) -> None:
        """Resolve and add a batch of playlist songs to the queue one-by-one (background task).
        Each entry is (title, author, requestor, engine) — songs may come from different
        users' merged "Play All" sessions."""
        from cogs.commands.playlist import _resolve_one
        for title, author, requestor, engine in batch:
            try:
                q = f"{title} {author}".strip() if author else title.strip()
                t = await _resolve_one(q, engine)
                if not t and author:
                    t = await _resolve_one(title.strip(), engine)
                if t:
                    player.metadata[t] = {"requestor": requestor, "source": t.source}
                    player.queue.put(t)
                    # If player went idle while we were resolving, restart it immediately
                    if not player.playing and not player.queue.is_empty and player.current is None:
                        try:
                            next_track = player.queue.get()
                            await player.play(next_track, replace=False)
                        except Exception:
                            pass
                await asyncio.sleep(0.3)
            except Exception:
                continue
        await self._end_if_still_idle(player)

    @commands.Cog.listener()
    async def on_mewzik_player_destroyed(self, player: LavaMusic) -> None:
        """Player torn down (kicked, /disconnect, failed reconnect, ...). Lavalink's
        TrackEnd can't reach a destroyed player, so end the session here.
        No-op when the stopping path already ended it."""
        await end_session(player, reason="disconnected")

    @commands.Cog.listener()
    async def on_voltricx_inactive_player(self, player: Player) -> None:
        print(f"\033[93m[INFO] Inactive Player Detected\033[0m: Guild {player.guild.name} ({player.guild.id})")

        guild_id = player.guild.id
        player.filters.reset()
        player.filter_name = "None"
        player.filter_status = False
        player._autoplay = voltricx.AutoPlayMode.partial

        # Normally already ended by on_voltricx_track_end — then this sends nothing.
        await end_session(player, reason="finished")

        if await is_247_enabled(self.bot, guild_id):
            return

        # Release any temp no-prefix VC ownership held by this bot for this channel.
        try:
            if player.channel:
                await unified_cache.delete_vc_assignment(guild_id, player.channel.id, self.bot.user.id)
        except Exception:
            pass

        home = getattr(player, "home", None)
        if home is not None:
            timeout = getattr(player, "inactive_timeout", 300)
            requestor = getattr(player, "last_requestor", None)
            perms = home.permissions_for(player.guild.me)
            missing = []
            if not perms.send_messages:
                missing.append("Send Messages")
            if not perms.embed_links:
                missing.append("Embed Links")
            if not perms.view_channel:
                missing.append("View Channel")
            try:
                if missing:
                    if requestor and hasattr(requestor, "send"):
                        await requestor.send(f"Missing permission(s) in #{home.name}: {', '.join(missing)}. Please grant the bot these permissions.")
                else:
                    await home.send(view=session_design.inactive_player(timeout))
            except discord.DiscordException:
                pass

        # Always leave — a missing text-channel permission must not keep the bot in the VC.
        try:
            await player.disconnect()
        except Exception as e:
            await self.handle_voltricx_exception(e, "Inactive Player - Disconnect")
    @commands.Cog.listener()
    async def on_voltricx_node_disconnected(self, node: voltricx.Node) -> None:
        print(f"\033[93m[INFO] Node Disconnected\033[0m: {node.identifier}")

    @commands.Cog.listener()
    async def on_voltricx_node_ready(self, node: voltricx.Node) -> None:
        print(f"\033[92m[INFO] Node Ready\033[0m: {node.identifier}")

    @commands.Cog.listener()
    async def on_voltricx_track_exception(self, player: LavaMusic, track: voltricx.Playable, exception: Any):
        """Handle track exceptions during playback"""
        try:
            print(f"\033[91m[ERROR] Track Exception\033[0m: {exception.message} - Track: {track.title} (Source: {track.source})")

            # Skip to next track silently — load_failed / unavailable tracks
            # should not spam the user with error embeds.
            if not player.queue.is_empty:
                try:
                    next_track = player.queue.get()
                    await player.play(next_track, replace=True)
                except Exception as e:
                    await self.handle_voltricx_exception(e, "Track Exception - Skip")
            # Only notify if the error is NOT a routine YouTube unavailability
            msg = str(exception.message or "")
            is_unavailable = (
                "All clients failed" in msg
                or "This video is not available" in msg
                or "This video requires login" in msg
                or "Invalid status code" in msg
            )
            if is_unavailable:
                return

            # Build a safe, length-capped description
            cause = str(exception.cause or "")[:300]
            severity = str(exception.severity or "")[:50]
            short_msg = msg[:300]
            title = (track.title or "Unknown")[:200]
            author = (track.author or "Unknown")[:100]
            description = (
                f"An error occurred while playing **{title}**\n\n"
                f"**Cause:** {cause}\n"
                f"**Severity:** {severity}\n"
                f"**Message:** {short_msg or 'None'}\n\n"
                f"---\nTrack by {author}"
            )[:3900]  # hard cap well under Discord's 4000 limit

            try:
                if player.home:
                    await player.home.send(view=vx_design.track_error(description))
            except Exception as e:
                await self.handle_voltricx_exception(e, "Track Exception - Notification")

        except Exception as e:
            await self.handle_voltricx_exception(e, "Track Exception Handler")

    async def handle_voltricx_exception(self, exception: Exception, context: str = ""):
        """Centralized handler for all Voltricx exceptions"""
        try:
            if isinstance(exception, voltricx.VoltricxException):
                print(f"\033[91m[ERROR] Voltricx Exception\033[0m: {context} - {type(exception).__name__}: {exception}")
                
                if isinstance(exception, voltricx.NodeException):
                    print(f"\033[91m[ERROR] Node Exception\033[0m: {context} - {exception}")
                
                elif isinstance(exception, voltricx.InvalidClientException):
                    print(f"\033[91m[ERROR] Invalid Client Exception\033[0m: {context} - {exception}")
                
                elif isinstance(exception, voltricx.AuthorizationFailedException):
                    print(f"\033[91m[ERROR] Authorization Failed\033[0m: {context} - {exception}")
                
                elif isinstance(exception, voltricx.InvalidNodeException):
                    print(f"\033[91m[ERROR] Invalid Node Exception\033[0m: {context} - {exception}")
                
                elif isinstance(exception, voltricx.LavalinkException):
                    status = getattr(exception, "status", "Unknown")
                    error = getattr(exception, "error", "Unknown")
                    print(f"\033[91m[ERROR] Lavalink Exception\033[0m: {context} - Status: {status}, Error: {error}")
                
                elif isinstance(exception, voltricx.LavalinkLoadException):
                    print(f"\033[91m[ERROR] Lavalink Load Exception\033[0m: {context} - {exception}")
                
                elif isinstance(exception, voltricx.InvalidChannelStateException):
                    print(f"\033[91m[ERROR] Invalid Channel State\033[0m: {context} - {exception}")
                
                elif isinstance(exception, voltricx.ChannelTimeoutException):
                    print(f"\033[91m[ERROR] Channel Timeout\033[0m: {context} - {exception}")
                
                elif isinstance(exception, voltricx.QueueEmpty):
                    print(f"\033[93m[INFO] Queue Empty\033[0m: {context} - {exception}")
                
                else:
                    print(f"\033[91m[ERROR] Unknown voltricx Exception\033[0m: {context} - {type(exception).__name__}: {exception}")
            
            else:
                print(f"\033[91m[ERROR] Non-voltricx Exception\033[0m: {context} - {type(exception).__name__}: {exception}")
                
        except Exception as e:
            print(f"\033[91m[ERROR] Exception Handler Error\033[0m: {e}")  # Avoid recursion

    
    @commands.Cog.listener()
    async def on_voltricx_track_stuck(self, player: LavaMusic, track: voltricx.Playable, threshold: int):
        """Handle when a track gets stuck during playback"""
        try:
            print(f"\033[91m[ERROR] Track Stuck\033[0m: {track.title} - Threshold: {threshold}ms")
            
            # Get metadata for user notification
            metadata = player.metadata.get(track, {})
            requestor = metadata.get("requestor", None)
            
            try:
                if player.home:
                    await player.home.send(view=vx_design.track_stuck(track.title, track.author, threshold))
            except Exception as e:
                await self.handle_voltricx_exception(e, "Track Stuck - Notification")
                if requestor and hasattr(requestor, 'send'):
                    try:
                        await requestor.send(view=vx_design.track_stuck(track.title, track.author, threshold))
                    except Exception:
                        pass
            
            # Skip to next track if available
            if not player.queue.is_empty:
                try:
                    next_track = player.queue.get()
                    await player.play(next_track, replace=True)
                except Exception as e:
                    await self.handle_voltricx_exception(e, "Track Stuck - Skip")
                    
        except Exception as e:
            await self.handle_voltricx_exception(e, "Track Stuck Handler")

    @commands.Cog.listener()
    async def on_voltricx_websocket_closed(self, player: LavaMusic, code: int, reason: str, by_remote: bool):
        """Handle when websocket to voice server is closed"""
        try:
            print(f"\033[91m[ERROR] Websocket Closed\033[0m: Code {code} - Reason: {reason} - By Remote: {by_remote}")
            # Lavalink handles its own websocket reconnect internally — do NOT call
            # voice_client.disconnect() here. Disconnecting on every voice server
            # hiccup is what caused bots to leave VC during Discord instability.
        except Exception as e:
            await self.handle_voltricx_exception(e, "Websocket Closed Handler")

    @commands.Cog.listener()
    async def on_voltricx_node_closed(self, node: voltricx.Node, disconnected: list[voltricx.Player]):
        """Handle when a node is closed and players are disconnected"""
        try:
            print(f"\033[91m[ERROR] Node Closed\033[0m: Node {node.identifier} - Disconnected {len(disconnected)} players")

            for player in disconnected:
                # Node gone → session is dead; clean up (node_disconnected notice below replaces Session Over).
                try:
                    await end_session(player, notify=False)
                except Exception as e:
                    await self.handle_voltricx_exception(e, "Node Closed - End Session")
                try:
                    if hasattr(player, 'home') and player.home:
                        try:
                            await player.home.send(view=vx_design.node_disconnected())
                        except Exception as e:
                            await self.handle_voltricx_exception(e, "Node Closed - Notification")

                except Exception as e:
                    await self.handle_voltricx_exception(e, "Node Closed - Player Notification")

        except Exception as e:
            await self.handle_voltricx_exception(e, "Node Closed Handler")



async def setup(bot):
    await bot.add_cog(Voltricx_Event(bot))

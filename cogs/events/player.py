import asyncio
import asyncpg
import discord
from discord.ext import commands
from discord.ui import Button
import voltricx
from utils.helper_function.VoltricxPlayer import LavaMusic
from utils.helper_function import pending_loads
from utils.helper_function.user_favorite import add_favorite
from utils.helper_function.unified_cache_manager import unified_cache
from emojis import (
    PLAY, SETTINGS, PAUSE, PLAYING, NEXT, PREV, STOP, FAVORITE,
    YOUTUBE, YTMUSIC, SPOTIFY, JIOSAAVN, SOUNDCLOUD, DEEZER, APPLE_MUSIC, YTDLP
)
import os
from dotenv import load_dotenv
from utils.helper_function.bot_config import EMBED_COLOR
from utils.embed_designs import player_card as pc_design
from utils.helper_function.pagination import PaginationView
from utils.embed_designs import error_handler as err_design
from utils.check_decorators.dj_checker import dj_check_member
from utils.helper_function.session_manager import session_manager
from utils.embed_designs import session as session_design
from utils.embed_designs import shuffle as shuffle_design

load_dotenv()


class SettingsFilterSelect(discord.ui.Select):
    """Filter dropdown used inside the ephemeral SettingsView panel."""

    def __init__(self, player: "LavaMusic", settings_view: "SettingsView"):
        options = [
            discord.SelectOption(label="None",       value="reset",      description="Reset all filters"),
            discord.SelectOption(label="Bass Boost",  value="bass_boost"),
            discord.SelectOption(label="Nightcore",   value="nightcore"),
            discord.SelectOption(label="Vaporwave",   value="vaporwave"),
            discord.SelectOption(label="Karaoke",     value="karaoke"),
            discord.SelectOption(label="8D Audio",    value="8d_audio"),
            discord.SelectOption(label="Chipmunk",    value="chipmunk"),
            discord.SelectOption(label="Deep Voice",  value="deep_voice"),
        ]
        placeholder = (
            f"Filter: {player.filter_name}"
            if player.filter_status and player.filter_name and player.filter_name != "None"
            else "Select an Audio Filter…"
        )
        super().__init__(placeholder=placeholder, min_values=1, max_values=1, options=options)
        self.player = player
        self.settings_view = settings_view

    async def callback(self, interaction: discord.Interaction):
        if not session_manager.is_allowed(interaction.guild.id, interaction.user):
            info = session_manager.get_info(interaction.guild.id)
            owner_name = info.owner_name if info else "a DJ"
            await interaction.response.send_message(
                view=session_design.session_locked(owner_name), ephemeral=True
            )
            return

        allowed, role_id = await dj_check_member(interaction.user, interaction.guild)
        if not allowed:
            role = interaction.guild.get_role(role_id) if (interaction.guild and role_id) else None
            await interaction.response.send_message(
                view=err_design.dj_role_required(role.name if role else None), ephemeral=True
            )
            return

        filter_type = self.values[0]
        filters: voltricx.Filters = self.player.filters

        if filter_type == "reset":
            filters.reset()
            self.player.filter_name = "None"
            self.player.filter_status = False
        else:
            filters.reset()
            if filter_type == "nightcore":
                filters.timescale.set(speed=1.3, pitch=1.2, rate=1)
                self.player.filter_name = "NightCore"
            elif filter_type == "vaporwave":
                filters.timescale.set(speed=0.85, pitch=0.8, rate=1)
                filters.rotation.set(rotation_hz=0.2)
                self.player.filter_name = "VaporWave"
            elif filter_type == "karaoke":
                filters.karaoke.set(level=1.0, mono_level=1.0, filter_band=220, filter_width=100)
                self.player.filter_name = "Karaoke"
            elif filter_type == "8d_audio":
                filters.rotation.set(rotation_hz=0.12)
                self.player.filter_name = "8D"
            elif filter_type == "chipmunk":
                filters.timescale.set(speed=1.05, pitch=1.8, rate=1)
                self.player.filter_name = "ChipMunk"
            elif filter_type == "deep_voice":
                filters.timescale.set(speed=1.0, pitch=0.6, rate=1)
                self.player.filter_name = "Deep Voice"
            elif filter_type == "bass_boost":
                filters.equalizer.set(
                    bands=[
                        {"band": 0,  "gain": 0.075},   {"band": 1,  "gain": 0.08375},
                        {"band": 2,  "gain": 0.08375},  {"band": 3,  "gain": 0.05},
                        {"band": 4,  "gain": -0.0625},  {"band": 5,  "gain": 0.01875},
                        {"band": 6,  "gain": -0.05625}, {"band": 7,  "gain": 0.02875},
                        {"band": 8,  "gain": 0.04375},  {"band": 9,  "gain": 0.05625},
                        {"band": 10, "gain": 0.06875},  {"band": 11, "gain": -0.075},
                        {"band": 12, "gain": 0.06875},  {"band": 13, "gain": -0.0625},
                        {"band": 14, "gain": -0.09375},
                    ]
                )
                self.player.filter_name = "Bass Boost"
            self.player.filter_status = True

        await self.player.set_filters(filters)
        await self.settings_view._refresh_panel(interaction)


class SettingsView(discord.ui.LayoutView):
    """
    Rich ephemeral settings panel opened when the ⚙️ gear button is clicked.

    Layout (inside a single accent-colored Container):
    ┌────────────────────────────────────────────────────────────┐
    │  ## ⚙️ Player Settings                                     │
    │  ────────────────────────────────────────────────────────  │
    │  Current track title               [ artwork thumbnail ]   │
    │  Vol · Queue · Loop · AutoPlay · Filter                    │
    │  ────────────────────────────────────────────────────────  │
    │  🔁 Loop Mode                                              │
    │  [ Off ]  [ Loop Track ]  [ Loop Queue ]                   │
    │                                                            │
    │  ▶ AutoPlay  ·  🔀 Queue                                  │
    │  [ AutoPlay: On/Off ]  [ 🔀 Shuffle Queue ]               │
    │                                                            │
    │  🔊 Volume — 60%                                           │
    │  [ -25 ] [ -10 ] [ Reset ] [ +10 ] [ +25 ]               │
    │                                                            │
    │  🎚️ Audio Filter                                           │
    │  [ Filter dropdown ]                                       │
    └────────────────────────────────────────────────────────────┘
    """

    def __init__(self, player: "LavaMusic", main_view: "PlayerView"):
        super().__init__(timeout=120)
        self.player = player
        self.main_view = main_view
        self._setup_components()
        self._build_ui()

    # ── component creation (called once) ──────────────────────────────────────

    def _setup_components(self):
        # --- Loop mode row ---
        self.loop_row = discord.ui.ActionRow()
        self.loop_normal_btn = Button(label="Off",        style=discord.ButtonStyle.secondary)
        self.loop_track_btn  = Button(label="Loop Track", style=discord.ButtonStyle.secondary)
        self.loop_queue_btn  = Button(label="Loop Queue", style=discord.ButtonStyle.secondary)
        self.loop_normal_btn.callback = self._loop_normal_callback
        self.loop_track_btn.callback  = self._loop_track_callback
        self.loop_queue_btn.callback  = self._loop_queue_callback
        self.loop_row.add_item(self.loop_normal_btn)
        self.loop_row.add_item(self.loop_track_btn)
        self.loop_row.add_item(self.loop_queue_btn)

        # --- AutoPlay + Shuffle row ---
        self.misc_row = discord.ui.ActionRow()
        self.autoplay_btn = Button(label="AutoPlay: Off", style=discord.ButtonStyle.secondary)
        self.shuffle_btn  = Button(label="🔀 Shuffle Queue", style=discord.ButtonStyle.secondary)
        self.autoplay_btn.callback = self._autoplay_callback
        self.shuffle_btn.callback  = self._shuffle_callback
        self.misc_row.add_item(self.autoplay_btn)
        self.misc_row.add_item(self.shuffle_btn)

        # --- Volume row ---
        self.vol_row = discord.ui.ActionRow()
        self.v_m25   = Button(label="-25",      style=discord.ButtonStyle.secondary)
        self.v_m10   = Button(label="-10",      style=discord.ButtonStyle.secondary)
        self.v_reset = Button(label="Reset Vol", style=discord.ButtonStyle.primary)
        self.v_p10   = Button(label="+10",      style=discord.ButtonStyle.secondary)
        self.v_p25   = Button(label="+25",      style=discord.ButtonStyle.secondary)
        self.v_m25.callback   = lambda i: self._vol_adjust(i, -25)
        self.v_m10.callback   = lambda i: self._vol_adjust(i, -10)
        self.v_reset.callback = self._vol_reset
        self.v_p10.callback   = lambda i: self._vol_adjust(i, 10)
        self.v_p25.callback   = lambda i: self._vol_adjust(i, 25)
        self.vol_row.add_item(self.v_m25)
        self.vol_row.add_item(self.v_m10)
        self.vol_row.add_item(self.v_reset)
        self.vol_row.add_item(self.v_p10)
        self.vol_row.add_item(self.v_p25)

        # --- Filter row ---
        self.filter_row = discord.ui.ActionRow()
        self.settings_filter_select = SettingsFilterSelect(self.player, self)
        self.filter_row.add_item(self.settings_filter_select)

    # ── state sync (called before every rebuild) ──────────────────────────────

    def _sync_button_states(self):
        mode = self.player.queue.mode
        self.loop_normal_btn.style = (
            discord.ButtonStyle.success if mode == voltricx.QueueMode.normal
            else discord.ButtonStyle.secondary
        )
        self.loop_track_btn.style = (
            discord.ButtonStyle.success if mode == voltricx.QueueMode.loop
            else discord.ButtonStyle.secondary
        )
        self.loop_queue_btn.style = (
            discord.ButtonStyle.success if mode == voltricx.QueueMode.loop_all
            else discord.ButtonStyle.secondary
        )

        is_ap = self.player.autoplay == voltricx.AutoPlayMode.enabled
        self.autoplay_btn.label = "AutoPlay: On" if is_ap else "AutoPlay: Off"
        self.autoplay_btn.style = (
            discord.ButtonStyle.success if is_ap else discord.ButtonStyle.secondary
        )

        # Disable shuffle if queue is too small
        self.shuffle_btn.disabled = len(self.player.queue) < 2

        # Clamp volume buttons so they can't go out of range
        self.v_m25.disabled = self.player.volume <= 1
        self.v_m10.disabled = self.player.volume <= 1
        self.v_p10.disabled = self.player.volume >= 100
        self.v_p25.disabled = self.player.volume >= 100

        # Update filter select placeholder
        self.settings_filter_select.placeholder = (
            f"Filter: {self.player.filter_name}"
            if self.player.filter_status and self.player.filter_name and self.player.filter_name != "None"
            else "Select an Audio Filter…"
        )

    # ── layout builder ────────────────────────────────────────────────────────

    def _build_ui(self):
        self.clear_items()
        self._sync_button_states()
        container = pc_design.build_settings_container(
            self.player.volume,
            self.loop_row,
            self.misc_row,
            self.vol_row,
            self.filter_row,
        )
        self.add_item(container)

    # ── shared refresh helper ─────────────────────────────────────────────────

    async def _refresh_panel(self, interaction: discord.Interaction):
        """Rebuild settings panel in place."""
        self._build_ui()
        await interaction.response.edit_message(view=self)

    # ── loop callbacks ────────────────────────────────────────────────────────

    async def _loop_normal_callback(self, interaction: discord.Interaction):
        self.player.queue.mode = voltricx.QueueMode.normal
        await self._refresh_panel(interaction)

    async def _loop_track_callback(self, interaction: discord.Interaction):
        self.player.queue.mode = voltricx.QueueMode.loop
        await self._refresh_panel(interaction)

    async def _loop_queue_callback(self, interaction: discord.Interaction):
        self.player.queue.mode = voltricx.QueueMode.loop_all
        await self._refresh_panel(interaction)

    # ── autoplay / shuffle callbacks ──────────────────────────────────────────

    async def _autoplay_callback(self, interaction: discord.Interaction):
        from utils.helper_function.music_session import toggle_autoplay
        await toggle_autoplay(self.player)
        await self._refresh_panel(interaction)

    async def _shuffle_callback(self, interaction: discord.Interaction):
        allowed, role_id = await dj_check_member(interaction.user, interaction.guild)
        if not allowed:
            role = interaction.guild.get_role(role_id) if (interaction.guild and role_id) else None
            await interaction.response.send_message(
                view=err_design.dj_role_required(role.name if role else None), ephemeral=True
            )
            return
        pending_loads.shuffle_queue(self.player)
        await self._refresh_panel(interaction)
        # The panel itself looks identical after a shuffle — confirm it explicitly.
        await interaction.followup.send(
            view=shuffle_design.shuffled(
                shuffle_design.up_next_titles(self.player.queue),
                len(self.player.queue),
                pending_loads.pending_count(self.player.guild.id),
            ),
            ephemeral=True,
        )

    # ── volume callbacks ──────────────────────────────────────────────────────

    async def _vol_adjust(self, interaction: discord.Interaction, change: int):
        new_vol = max(1, min(100, self.player.volume + change))
        await self.player.set_volume(new_vol)
        self.main_view.current_vol = new_vol
        await self._refresh_panel(interaction)

    async def _vol_reset(self, interaction: discord.Interaction):
        await self.player.set_volume(50)
        self.main_view.current_vol = 50
        await self._refresh_panel(interaction)


# Player-card button cooldown: 1 press per 3 s per button. Playback buttons are
# shared per server (one skip blocks everyone's skip for 3 s); personal buttons
# (favorite, up-next list, settings panel) are per user in that server.
# Keyed by role, not custom_id: every new card gets fresh random custom_ids,
# which would otherwise reset the cooldown on each song.
_SERVER_WIDE_BUTTONS = {"prev", "play_pause", "next", "stop"}
_BUTTON_COOLDOWN = commands.CooldownMapping.from_cooldown(1, 3, lambda key: key)


class PlayerView(discord.ui.LayoutView):
    # How often the card re-checks the queue length. Saved playlists and Spotify
    # links fill the queue in the background, so the count changes after send.
    QUEUE_WATCH_INTERVAL = 3

    def __init__(self, bot, player: LavaMusic, requestor: discord.Member, track, formatted_duration, platform, controls_hidden: bool = False):
        super().__init__()
        self.controls_hidden = controls_hidden
        self.shown_queue_count = 0
        self.shown_queue_state = (0, None, None)
        self.shown_session_owner = None
        self.message = None  # the card message this view is attached to
        self._queue_watch_task = None
        self.timeout = None
        self.bot = bot
        self.player = player
        self.requestor = requestor
        # AutoPlay picks have no requester (it falls back to the bot itself).
        is_autoplay = (
            getattr(track, "recommended", False)
            and getattr(requestor, "id", None) == getattr(bot.user, "id", None)
        )
        self.requester_name = "Autoplay" if is_autoplay else requestor.display_name
        self.track = track
        self.formatted_duration = formatted_duration
        self.platform = platform
        self.current_vol = player.volume
        self.player.interaction_view = self
        
        # Store UI state
        source_lower = str(platform).lower()
        self.platform_emoji = ""
        if "youtube" in source_lower: 
            self.platform_emoji = YTMUSIC if "music" in source_lower else YOUTUBE
        elif "spotify" in source_lower: 
            self.platform_emoji = SPOTIFY
        elif "jiosaavn" in source_lower or "js" in source_lower: 
            self.platform_emoji = JIOSAAVN
        elif "soundcloud" in source_lower: 
            self.platform_emoji = SOUNDCLOUD
        elif "deezer" in source_lower or "dz" in source_lower: 
            self.platform_emoji = DEEZER
        elif "apple" in source_lower: 
            self.platform_emoji = APPLE_MUSIC
        elif "ytdl" in source_lower: 
            self.platform_emoji = YTDLP
            
        self.header_text = f" ## **Playing on {platform}** {self.platform_emoji}"
        
        # Initialize persistent rows and buttons
        self._setup_components()
        self._build_ui()

    def _setup_components(self):
        # Control buttons row 1
        self.control_row_1 = discord.ui.ActionRow()
        
        self.prev_button = Button(emoji=PREV, style=discord.ButtonStyle.secondary)
        self.prev_button.callback = self.prev_callback
        
        self.play_pause_button = Button(
            emoji=PAUSE if not self.player.paused else PLAY, 
            style=discord.ButtonStyle.secondary
        )
        self.play_pause_button.callback = self.play_pause_callback
        
        self.next_button = Button(emoji=NEXT, style=discord.ButtonStyle.secondary)
        self.next_button.callback = self.next_callback
        
        self.stop_button = Button(emoji=STOP, style=discord.ButtonStyle.danger)
        self.stop_button.callback = self.stop_callback

        self.settings_button = Button(emoji=SETTINGS, style=discord.ButtonStyle.secondary)
        self.settings_button.callback = self.settings_callback
        
        self.control_row_1.add_item(self.prev_button)
        self.control_row_1.add_item(self.play_pause_button)
        self.control_row_1.add_item(self.next_button)
        self.control_row_1.add_item(self.stop_button)
        self.control_row_1.add_item(self.settings_button)
        
        # Control buttons row 2
        self.control_row_2 = discord.ui.ActionRow()
        
        self.fav_button = Button(label=" Add To Favs", emoji=FAVORITE, style=discord.ButtonStyle.secondary)
        self.fav_button.callback = self.fav_callback
        
        self.control_row_2.add_item(self.fav_button)

        # Shows the next song; pressing it lists every upcoming song name.
        # Custom emoji from this bot's emojis.py (UP_NEXT); 📜 when unset/empty,
        # so bots without the entry keep working.
        import emojis as _bot_emojis
        self.up_next_button = Button(
            emoji=getattr(_bot_emojis, "UP_NEXT", "") or "📜", style=discord.ButtonStyle.secondary
        )
        self.up_next_button.callback = self.up_next_callback

    def _queue_state(self):
        """
        (upcoming songs, next track, session owner) — the card is edited only
        when this changes. Upcoming counts loaded AND still-loading songs, so a
        song moving from "loading" into the queue changes nothing a user can see.
        The session owner is set while the music session is locked.
        """
        info = session_manager.get_info(self.player.guild.id)
        return (
            len(self.player.queue) + pending_loads.pending_count(self.player.guild.id),
            next(iter(self.player.queue), None),
            info.owner_name if info else None,
        )

    def _build_ui(self):
        self.clear_items()

        self.current_vol = self.player.volume
        self.play_pause_button.emoji = PAUSE if not self.player.paused else PLAY
        self.shown_queue_state = self._queue_state()
        self.shown_queue_count, next_track, self.shown_session_owner = self.shown_queue_state

        # Up-next button sits beside "Add To Favs" only while something is queued.
        self.control_row_2.clear_items()
        self.control_row_2.add_item(self.fav_button)
        if next_track is not None:
            self.up_next_button.label = pc_design.up_next_label(next_track.title)
            self.control_row_2.add_item(self.up_next_button)

        if self.controls_hidden:
            autoplay_on = self.player.autoplay == voltricx.AutoPlayMode.enabled
            if self.player.queue.mode == voltricx.QueueMode.loop:
                loop_text = "\n> Loop : **Track** 🔂"
            elif self.player.queue.mode == voltricx.QueueMode.loop_all:
                loop_text = "\n> Loop : **Queue** 🔁"
            else:
                loop_text = ""
            filter_text = f"\n> Filter : **{self.player.filter_name}**" if self.player.filter_status else ""

            track_info_content = pc_design.track_info_text_full(
                PLAYING,
                self.track.title,
                self.track.uri,
                self.track.author,
                self.formatted_duration,
                self.requester_name,
                self.player.volume,
                autoplay_on,
                loop_text,
                filter_text,
                self.shown_queue_count,
            )
            self.container = pc_design.build_controls_hidden_container(
                f"**Playing on {self.platform}** {self.platform_emoji} ",
                track_info_content,
                self.track.artwork,
                session_owner=self.shown_session_owner,
            )
            self.add_item(self.container)
            return

        track_info_content = self._get_track_info_content()
        self.container = pc_design.build_player_container(
            self.header_text,
            track_info_content,
            self.track.artwork,
            self.control_row_1,
            self.control_row_2,
            session_owner=self.shown_session_owner,
        )
        self.add_item(self.container)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if await self._is_user_blacklisted(interaction.user.id):
            return False

        if interaction.user.voice is None:
            await interaction.response.send_message(view=pc_design.not_in_voice(), ephemeral=True)
            return False

        if self.player is None or interaction.user.voice.channel != self.player.channel:
            await interaction.response.send_message(view=pc_design.different_voice(), ephemeral=True)
            return False

        # "Add to Favs" and the up-next list are personal / read-only and don't
        # affect playback — allow them even in locked sessions.
        # All other buttons (prev, play/pause, next, stop, settings) are music controls.
        is_fav_button = interaction.data.get("custom_id") in (
            self.fav_button.custom_id,
            self.up_next_button.custom_id,
        )
        if not is_fav_button and not session_manager.is_allowed(interaction.guild.id, interaction.user):
            info = session_manager.get_info(interaction.guild.id)
            owner_name = info.owner_name if info else "a DJ"
            await interaction.response.send_message(
                view=session_design.session_locked(owner_name), ephemeral=True
            )
            return False

        # Anti-spam: 3 s per button (server-wide for playback, per user otherwise).
        cid = interaction.data.get("custom_id")
        roles = {
            self.prev_button.custom_id: "prev",
            self.play_pause_button.custom_id: "play_pause",
            self.next_button.custom_id: "next",
            self.stop_button.custom_id: "stop",
            self.settings_button.custom_id: "settings",
            self.fav_button.custom_id: "favorite",
            self.up_next_button.custom_id: "up_next",
        }
        role = roles.get(cid, cid)
        who = "server" if role in _SERVER_WIDE_BUTTONS else interaction.user.id
        bucket = _BUTTON_COOLDOWN.get_bucket((interaction.guild.id, who, role))
        retry_after = bucket.update_rate_limit() if bucket else None
        if retry_after:
            await interaction.response.send_message(
                view=pc_design.button_cooldown(retry_after), ephemeral=True
            )
            return False

        return True

    async def _is_user_blacklisted(self, user_id: int) -> bool:
        try:
            return await unified_cache.is_user_blacklisted(user_id)
        except Exception as e:
            print(f"Blacklist check error: {e}")
            return False

    async def prev_callback(self, interaction: discord.Interaction):
        from utils.helper_function.music_session import play_previous
        if await play_previous(self.player) is None:
            return await interaction.response.send_message(view=pc_design.no_previous_track(), ephemeral=True)
        if self.player.paused:
            await self.player.pause(False)
        await interaction.response.defer()

    def _is_current_card(self) -> bool:
        """True while this view's message is still the player's live card."""
        return self.message is not None and getattr(self.player, "msg", None) is self.message

    async def update_ui(self):
        if self._is_current_card():
            try:
                self._build_ui()
                await self.message.edit(view=self)
            except Exception as e:
                print(f"Error updating UI: {e}")

    def start_queue_watch(self, message: discord.Message):
        """Keep the card's queue line in sync until the card is replaced or deleted."""
        self.message = message
        if self._queue_watch_task is None or self._queue_watch_task.done():
            self._queue_watch_task = asyncio.create_task(self._watch_queue())

    async def _watch_queue(self):
        try:
            while True:
                await asyncio.sleep(self.QUEUE_WATCH_INTERVAL)
                # Stop once a new track's card replaced this one, or the session
                # ended (end_session / track start both reset player.msg).
                if not self._is_current_card() or self.player.channel is None:
                    return
                if self._queue_state() != self.shown_queue_state:
                    try:
                        self._build_ui()
                        await self.message.edit(view=self)
                    except discord.NotFound:
                        return
                    except discord.HTTPException as e:
                        print(f"Error updating queue count on player card: {e}")
        except asyncio.CancelledError:
            pass

    async def play_pause_callback(self, interaction: discord.Interaction):
        if self.player.paused:
            await self.player.pause(False)
        else:
            await self.player.pause(True)
            
        self._build_ui()
        await interaction.response.edit_message(view=self)

    async def next_callback(self, interaction: discord.Interaction):
        await self.player.skip()
        if self.player.paused:
            await self.player.pause(False)
        await interaction.response.defer()

    async def stop_callback(self, interaction: discord.Interaction):
        from utils.helper_function.music_session import end_session, reset_player_state
        reset_player_state(self.player)
        # The "player stopped" notice below replaces the "Session Over" one.
        await end_session(self.player, notify=False)
        await self.player.stop()
        await interaction.response.send_message(view=pc_design.player_stopped(interaction.user.mention))
        await self.player.disconnect()

    async def settings_callback(self, interaction: discord.Interaction):
        settings_view = SettingsView(player=self.player, main_view=self)
        await interaction.response.send_message(view=settings_view, ephemeral=True)

    async def up_next_callback(self, interaction: discord.Interaction):
        # Loaded songs first, then the ones still loading, in play order.
        titles = [t.title for t in self.player.queue]
        titles += pending_loads.pending_titles(self.player.guild.id)
        if not titles:
            return await interaction.response.send_message(view=pc_design.queue_empty(), ephemeral=True)

        size = pc_design.UP_NEXT_PAGE_SIZE
        chunks = [titles[i:i + size] for i in range(0, len(titles), size)]
        view = PaginationView(
            chunks,
            lambda v: pc_design.up_next_page(chunks, v.current_page, len(titles)),
            interaction=interaction,
        )
        await interaction.response.send_message(view=view, ephemeral=True)
        view.message = await interaction.original_response()

    async def fav_callback(self, interaction: discord.Interaction):
        track = self.player.current
        if not track:
            return await interaction.response.send_message(view=pc_design.no_track_playing(), ephemeral=True)

        try:
            await add_favorite(interaction.user.id, track.uri, track.title)
            view = pc_design.favorite_added(track.title, track.uri)
        except Exception as e:
            view = pc_design.favorite_error(str(e))

        await interaction.response.send_message(view=view, ephemeral=True)

    def _get_track_info_content(self):
        return pc_design.track_info_text(
            PLAYING,
            self.track.title,
            self.track.uri,
            self.track.author,
            self.formatted_duration,
            self.requester_name,
            self.shown_queue_count,
        )


class PlayerCard(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def _get_controls_status(self, guild_id: int) -> bool:
        try:
            bot_id = self.bot.user.id
            return await unified_cache.is_hide_controls_enabled(guild_id, bot_id)
        except Exception as e:
            print(f"Controls status check error: {e}")
            return False

    # The song is already playing. The queue line counts queued + still-loading
    # songs, so loading never changes it; the only thing worth waiting for is
    # the next song (for the up-next button) when nothing is queued yet.
    NEXT_SONG_MAX_WAIT = 2.0
    NEXT_SONG_STEP = 0.1

    async def _wait_for_next_song(self, player: LavaMusic) -> None:
        """Return as soon as a next song is queued, nothing is loading, or 2 s pass."""
        loop = asyncio.get_running_loop()
        deadline = loop.time() + self.NEXT_SONG_MAX_WAIT
        while (
            not player.queue
            and pending_loads.pending_count(player.guild.id)
            and loop.time() < deadline
        ):
            await asyncio.sleep(self.NEXT_SONG_STEP)

    async def send_track_embed(self, player: LavaMusic, track, formatted_duration, requestor, platform, icon_url):
        try:
            await self._wait_for_next_song(player)
            # Skipped while waiting: the new song's start sends its own card.
            # Compare by value: voltricx builds a new Playable for the track-start
            # event, so it is never the same object as player.current.
            # (Playable.__eq__ matches on encoded / identifier.)
            if player.current is None or player.current != track:
                return None

            controls_hidden = await self._get_controls_status(player.guild.id)
            view = PlayerView(self.bot, player, requestor, track, formatted_duration, platform, controls_hidden)

            player.msg = await player.home.send(view=view)
            view.start_queue_watch(player.msg)
            return player.msg.id
        except Exception as e:
            print(f"Error sending track info: {e}")
            if player.home:
                await player.home.send(f"Error sending track info: {e}")


async def setup(bot):
    await bot.add_cog(PlayerCard(bot))
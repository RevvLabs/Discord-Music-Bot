import discord
import voltricx
from voltricx.player import Player
from utils.logger.mewzik_logger import bot_logger

# Most songs the player queue may hold at once.
MAX_QUEUE_SIZE = 200


class LavaMusic(Player):
    def __init__(self, client: discord.Client, channel: discord.abc.Connectable):
        super().__init__(client, channel)
        self.metadata = {}
        # Idle auto-disconnect: with no timeout set, voltricx never fires
        # on_voltricx_inactive_player, so the bot would sit in the VC forever.
        # 300s of nothing playing → inactive event → disconnect (skipped for 24/7).
        self.inactive_timeout = 300
        self._autoplay = voltricx.AutoPlayMode.partial
        self.source = "ytsearch"
        self.status = True
        self.filter_status = False
        self.filter_name = None
        self._volume = 60
        # Music-session lifecycle (see utils/helper_function/music_session.py).
        self.session_active = False
        self.msg = None  # current now-playing card message
        self._destroy_dispatched = False
        # (track, start monotonic time, guild_id, user_id) of the song now
        # playing, used to credit listening minutes when it ends.
        self.listen_session = None

        if bot_logger.enabled:
            guild_id = getattr(self.guild, "id", "unknown") if self.guild else "unknown"
            node_id = getattr(self.node, "identifier", "unknown") if self.node else "unknown"
            node_uri = getattr(self.node, "uri", "unknown") if self.node else "unknown"
            bot_logger.info(
                "LavaMusic player initialised",
                guild_id=guild_id,
                node_id=node_id,
                node_uri=node_uri,
                volume=self.volume,
                source=self.source,
            )

    # ``home`` is the text channel player cards and queue messages are posted to.
    # Commands set it to the channel they were run in; refuse a channel the bot
    # can't post in and keep the previous one, so later cards don't error out.
    @property
    def home(self):
        return getattr(self, "_home", None)

    @home.setter
    def home(self, channel) -> None:
        current = getattr(self, "_home", None)
        if channel is not None and current is not None and channel != current:
            from utils.helper_function.voice_connected import text_post_problem
            problem = text_post_problem(channel)
            if problem:
                if bot_logger.enabled:
                    bot_logger.debug(
                        "Player home unchanged — bot can't post in new channel",
                        guild_id=getattr(self.guild, "id", "unknown"),
                        channel_id=channel.id,
                        reason=problem,
                    )
                return
        self._home = channel

    def cleanup(self) -> None:
        # voltricx calls cleanup() at the end of every player teardown: /stop,
        # /disconnect, being kicked/moved out, failed voice reconnect. Once the
        # player is gone Lavalink's TrackEnd can no longer reach on_voltricx_track_end,
        # so this event is the only reliable "player is gone" signal. Teardown can
        # run twice (disconnect() + the resulting voice-state update) — dispatch once.
        super().cleanup()
        if not self._destroy_dispatched:
            self._destroy_dispatched = True
            self.client.dispatch("mewzik_player_destroyed", self)

    def check_queue_size(self) -> bool:
        current = len(self.queue)
        if bot_logger.enabled:
            bot_logger.debug(
                "Queue size check",
                current=current,
                max=MAX_QUEUE_SIZE,
                ok=current < MAX_QUEUE_SIZE,
            )
        return current < MAX_QUEUE_SIZE

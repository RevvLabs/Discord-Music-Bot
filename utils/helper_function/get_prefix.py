
from discord.ext import commands
import os
from dotenv import load_dotenv
from utils.helper_function.unified_cache_manager import unified_cache
from utils.check_decorators.dj_checker import dj_check_member
from utils.helper_function import temp_noprefix

load_dotenv()


async def _no_prefix_active(bot, message) -> bool:
    """
    Decide whether bare (prefix-less) commands should be accepted for this message.

    All of these must be true:
      • the message is in the guild's configured setup text/player channel
      • the author is currently in the configured setup voice channel
      • the bot is connected to that same setup voice channel
      • the author passes the DJ check (only enforced once a DJ role is set)

    Any failure (or missing setup) returns False so the bot simply falls back to
    the normal prefix — prefix-less text is then ignored in complete silence.
    """
    try:
        guild = message.guild
        bot_id = bot.user.id if bot.user else 0

        data = await unified_cache.get_channel_set_data(guild.id, bot_id)
        if not data:
            return False

        player_channel_id = data.get("player_channel_id")
        voice_channel_id = data.get("voice_channel_id")
        if not player_channel_id or not voice_channel_id:
            return False

        # 1. message must be in the setup text channel
        if message.channel.id != player_channel_id:
            return False

        # 2. author must be in the setup voice channel
        author_voice = getattr(message.author, "voice", None)
        if not author_voice or not author_voice.channel:
            return False
        if author_voice.channel.id != voice_channel_id:
            return False

        # 3. bot must be connected to that same setup voice channel
        vc = guild.voice_client
        if not vc or not vc.channel or vc.channel.id != voice_channel_id:
            return False

        # 4. author must pass the DJ check (no-op if no DJ role is configured)
        allowed, _ = await dj_check_member(message.author, guild)
        if not allowed:
            return False

        return True
    except Exception:
        return False


# Commands whose input is purely numeric, and how many numbers they take.
_NUMERIC_COMMANDS = {"volume": 1, "seek": 1, "remove": 1, "move": 2}


def _is_number(command_name: str, arg: str) -> bool:
    if command_name == "seek":  # seek also takes a time: 1:30, 1:02:30
        from cogs.commands.seek import parse_seek_time
        return parse_seek_time(arg) is not None
    return arg.isdigit()


def _bare_command_allowed(bot, content: str) -> bool:
    """
    Guard no-prefix mode against ordinary chat:
      • a command that takes no input (skip, stop, pause, queue, join, ...) only
        runs bare when the message is the command word alone — "stop talking"
        or "skip this level lol" is just chat;
      • a numeric command (volume, seek, move, remove) only runs bare when it is
        followed by exactly its numbers — "volume 50" yes, "volume up guys" or
        "remove 2 songs pls" no.
    Other commands that take input (play, search, ...) are unaffected.
    """
    words = (content or "").split()
    if not words:
        return False
    command = bot.get_command(words[0].lower())
    if command is None:
        return False
    args = words[1:]
    expected = _NUMERIC_COMMANDS.get(command.name)
    if expected is not None:
        return len(args) == expected and all(_is_number(command.name, a) for a in args)
    return not args or bool(command.clean_params)


async def get_prefix(bot, message):
    if message.guild:
        bot_id = bot.user.id if bot.user else 0
        prefix = await unified_cache.get_prefix(message.guild.id, bot_id)
        # Checked first so chat never reaches the no-prefix paths (temp setup
        # would otherwise claim a VC for "join the game").
        if not _bare_command_allowed(bot, message.content):
            return commands.when_mentioned_or(prefix)(bot, message)
        if await _no_prefix_active(bot, message):
            # Empty prefix LAST so the real prefix is still matched first
            # (e.g. "-skip" resolves via "-", not via the empty prefix).
            return commands.when_mentioned_or(prefix, "")(bot, message)
        # Separate Temp Setup no-prefix system (isolated; only fires for temp bots).
        if await temp_noprefix.resolve(bot, message) == "":
            return commands.when_mentioned_or(prefix, "")(bot, message)
        return commands.when_mentioned_or(prefix)(bot, message)
    return commands.when_mentioned_or(os.getenv("PREFIX"))(bot, message)

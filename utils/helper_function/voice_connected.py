import discord
from discord.ext import commands
from utils.logger.mewzik_logger import bot_logger
from utils.embed_designs import voice_check as vc_design
from utils.helper_function.session_manager import session_manager
from utils.embed_designs import session as session_design


async def ensure_voice(ctx: commands.Context):
    if not ctx.author.voice or not ctx.author.voice.channel:
        if bot_logger.enabled:
            bot_logger.incoming(
                "ensure_voice — user not in any voice channel",
                user_id=ctx.author.id,
                user=str(ctx.author),
                guild_id=ctx.guild.id,
            )
        await ctx.send(view=vc_design.not_in_voice(), ephemeral=True)
        return False

    if not ctx.guild.voice_client:
        if bot_logger.enabled:
            bot_logger.incoming(
                "ensure_voice — bot not connected to any voice channel",
                user_id=ctx.author.id,
                guild_id=ctx.guild.id,
            )
        await ctx.send(view=vc_design.bot_not_connected(), ephemeral=True)
        return False

    if ctx.guild.voice_client.channel != ctx.author.voice.channel:
        if bot_logger.enabled:
            bot_logger.incoming(
                "ensure_voice — user in different voice channel than bot",
                user_id=ctx.author.id,
                user_channel=ctx.author.voice.channel.name,
                bot_channel=ctx.guild.voice_client.channel.name,
                guild_id=ctx.guild.id,
            )
        await ctx.send(view=vc_design.different_voice(), ephemeral=True)
        return False

    # Session lock check — runs last so voice checks still give their own errors
    if not session_manager.is_allowed(ctx.guild.id, ctx.author):
        info = session_manager.get_info(ctx.guild.id)
        owner_name = info.owner_name if info else "a DJ"
        await ctx.send(view=session_design.session_locked(owner_name), ephemeral=True)
        return False

    return True


# ─────────────────────────────────────────────────────────────────────────────
# Pre-join checks
# ─────────────────────────────────────────────────────────────────────────────

def voice_join_problem(channel, text_channel=None) -> str | None:
    """
    Return a user-facing reason the bot must NOT join ``channel``, or None if
    joining is safe.

    Checks the voice channel (view / connect / speak / user limit) and, when
    ``text_channel`` is given, that the bot can post its responses there —
    that channel becomes ``player.home``, where now-playing and queue messages
    are sent, so missing permissions there cause errors later.
    """
    me = channel.guild.me
    perms = channel.permissions_for(me)

    missing = []
    if not perms.view_channel:
        missing.append("View Channel")
    if not perms.connect:
        missing.append("Connect")
    # Stage channels gate audio through speaker requests, not the Speak permission.
    if not isinstance(channel, discord.StageChannel) and not perms.speak:
        missing.append("Speak")
    if missing:
        return f"I'm missing **{', '.join(missing)}** permission in {channel.mention}."

    # Members with Move Members (or Administrator) may join full channels.
    if channel.user_limit and len(channel.members) >= channel.user_limit and not perms.move_members:
        return f"{channel.mention} is full ({len(channel.members)}/{channel.user_limit})."

    if text_channel is not None:
        return text_post_problem(text_channel)

    return None


def text_post_problem(text_channel) -> str | None:
    """
    Return a user-facing reason the bot can't post music updates (player cards,
    queue messages) in ``text_channel``, or None if it can.
    """
    if not hasattr(text_channel, "permissions_for"):
        return None
    tperms = text_channel.permissions_for(text_channel.guild.me)
    can_send = (
        tperms.send_messages_in_threads
        if isinstance(text_channel, discord.Thread)
        else tperms.send_messages
    )
    missing = []
    if not tperms.view_channel:
        missing.append("View Channel")
    if not can_send:
        missing.append("Send Messages")
    if not tperms.embed_links:
        missing.append("Embed Links")
    if missing:
        return f"I'm missing **{', '.join(missing)}** permission in {text_channel.mention}, so I can't post music updates there."
    return None


async def ensure_can_join(ctx: commands.Context, channel, send=None) -> bool:
    """
    Run voice_join_problem for ``channel`` with ``ctx.channel`` as the response
    channel. On failure, tell the user and return False.

    Slash-command responses work even without channel permissions; for prefix
    commands the bot may be unable to post in the channel, so it falls back to
    DMing the author.
    """
    reason = voice_join_problem(channel, ctx.channel)
    if reason is None:
        return True

    if bot_logger.enabled:
        bot_logger.incoming(
            "ensure_can_join — refusing to join voice channel",
            channel_id=channel.id,
            guild_id=ctx.guild.id,
            reason=reason,
        )

    view = vc_design.cannot_join(reason)
    sent = False
    try:
        if send is not None:
            await send(view=view, ephemeral=True)
            sent = True
        elif ctx.interaction is not None or ctx.channel.permissions_for(ctx.guild.me).send_messages:
            # The patched Context.send returns None instead of raising on failure.
            sent = await ctx.send(view=view, ephemeral=True) is not None
    except Exception:
        sent = False
    if not sent:
        try:
            await ctx.author.send(view=view)
        except Exception:
            pass
    return False

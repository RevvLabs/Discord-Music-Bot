"""
Autoplay command — toggles autoplay on/off, exactly like the AutoPlay button
in the player card's settings panel (see music_session.toggle_autoplay).

When on and the queue runs dry, voltricx keeps playing songs similar to recent
ones (Deezer / Spotify recommendations and YouTube mixes), using a random
cached song only as a last resort.
"""
from __future__ import annotations

from discord.ext import commands
from discord.ext.commands import BucketType
from dotenv import load_dotenv

from utils.check_decorators.blacklist_checker import is_not_blacklisted
from utils.check_decorators.maintenance import maintenance_check
from utils.helper_function.setup_enforcer import enforce_setup
from utils.helper_function.music_session import toggle_autoplay
from utils.helper_function.session_manager import session_manager
from utils.embed_designs import autoplay as autoplay_design
from utils.embed_designs import session as session_design
from utils.embed_designs import voice_check as vc_design
from utils.logger.mewzik_logger import bot_logger
from utils.helper_function.bot_config import EMBED_COLOR

load_dotenv()


class AutoPlay(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.hybrid_command(
        name="autoplay",
        description="Turn autoplay on or off. When on, similar songs keep playing after the queue ends.",
        aliases=["auto", "ap"],
    )
    @commands.cooldown(1, 5, BucketType.user)
    @is_not_blacklisted()
    @maintenance_check()
    async def autoplay(self, ctx: commands.Context):
        if not await enforce_setup(ctx, EMBED_COLOR):
            return

        if not ctx.author.voice or not ctx.author.voice.channel:
            return await ctx.send(view=vc_design.not_in_voice(), ephemeral=True)

        # Join the user's channel if the bot isn't connected yet (same path as /play).
        if not ctx.guild.voice_client:
            play_cog = self.bot.cogs.get("Play")
            if not play_cog or not await play_cog.ensure_voice(ctx):
                return

        player = ctx.guild.voice_client
        if player.channel != ctx.author.voice.channel:
            return await ctx.send(view=vc_design.different_voice(), ephemeral=True)

        if not session_manager.is_allowed(ctx.guild.id, ctx.author):
            info = session_manager.get_info(ctx.guild.id)
            owner_name = info.owner_name if info else "a DJ"
            return await ctx.send(view=session_design.session_locked(owner_name), ephemeral=True)

        enabled = await toggle_autoplay(player)
        await ctx.send(
            view=autoplay_design.autoplay_on() if enabled else autoplay_design.autoplay_off(),
            ephemeral=True,
        )

        if bot_logger.enabled:
            await bot_logger.async_incoming(
                "autoplay cmd — toggled",
                guild_id=ctx.guild.id,
                user_id=ctx.author.id,
                enabled=enabled,
            )


async def setup(bot):
    await bot.add_cog(AutoPlay(bot))

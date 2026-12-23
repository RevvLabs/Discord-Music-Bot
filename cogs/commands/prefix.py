import os

from discord.ext import commands
from discord.ext.commands import BucketType
from dotenv import load_dotenv

from utils.check_decorators.admin_or_owner import admin_or_owner
from utils.check_decorators.blacklist_checker import is_not_blacklisted
from utils.check_decorators.maintenance import maintenance_check
from utils.embed_designs import prefix as prefix_design
from utils.helper_function.auto_delete import schedule_delete
from utils.helper_function.unified_cache_manager import unified_cache

load_dotenv()

MAX_PREFIX_LEN = 5


def _valid_prefix(prefix: str) -> bool:
    return (
        0 < len(prefix) <= MAX_PREFIX_LEN
        and not any(c.isspace() for c in prefix)
        and "`" not in prefix
        and "<@" not in prefix
        and "@everyone" not in prefix
        and "@here" not in prefix
    )


class Prefix(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.hybrid_command(
        name="setprefix",
        description="Show the command prefix, or change it (admins only). Use reset for the default.",
        aliases=["prefix"],
    )
    @commands.guild_only()
    @commands.cooldown(1, 5, BucketType.guild)
    @is_not_blacklisted()
    @maintenance_check()
    async def setprefix(self, ctx: commands.Context, new_prefix: str = None):
        bot_id = self.bot.user.id
        guild_id = ctx.guild.id

        # No argument: anyone may view the current prefix.
        if new_prefix is None:
            current = await unified_cache.get_prefix(guild_id, bot_id)
            return schedule_delete(await ctx.send(view=prefix_design.current(current)))

        # Changing it: server administrators or bot owners only.
        try:
            await admin_or_owner().predicate(ctx)
        except commands.MissingPermissions:
            return schedule_delete(await ctx.send(view=prefix_design.no_permission(), ephemeral=True))

        if new_prefix.lower() == "reset":
            if not await unified_cache.reset_prefix(guild_id, bot_id):
                return schedule_delete(await ctx.send(view=prefix_design.failed()))
            default = os.getenv("PREFIX", "-")
            return schedule_delete(await ctx.send(view=prefix_design.reset(default)))

        if not _valid_prefix(new_prefix):
            return schedule_delete(await ctx.send(view=prefix_design.invalid(MAX_PREFIX_LEN)))

        if not await unified_cache.set_prefix(guild_id, bot_id, new_prefix):
            return schedule_delete(await ctx.send(view=prefix_design.failed()))
        schedule_delete(await ctx.send(view=prefix_design.updated(new_prefix)))


async def setup(bot):
    await bot.add_cog(Prefix(bot))

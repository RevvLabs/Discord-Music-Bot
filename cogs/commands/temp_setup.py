import discord
from discord.ext import commands
from discord.ext.commands import BucketType

from utils.check_decorators.maintenance import maintenance_check
from utils.check_decorators.blacklist_checker import is_not_blacklisted
from utils.embed_designs import temp_setup as ts_design
from utils.embed_designs import channel_set as cs_design
from utils.helper_function.auto_delete import schedule_delete
from utils.helper_function.unified_cache_manager import unified_cache
from utils.check_decorators.admin_or_owner import admin_or_owner


class TempSetup(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_ready(self):
        # On (re)start this bot holds no voice connections — drop any stale
        # temp no-prefix VC ownership left over from a previous run.
        try:
            if self.bot.user:
                await unified_cache.delete_all_bot_assignments(self.bot.user.id)
        except Exception:
            pass

    @commands.Cog.listener()
    async def on_guild_remove(self, guild: discord.Guild):
        # Bot was removed from a guild — release any VC ownership it held there.
        try:
            if self.bot.user:
                await unified_cache.delete_bot_assignments(guild.id, self.bot.user.id)
        except Exception:
            pass

    @commands.hybrid_command(name="temp-setup", description="Limit the bot to the voice channels in one category. Cannot be used with setup.", aliases=["tempsetup", "ts"])
    @commands.cooldown(1, 5, BucketType.user)
    @admin_or_owner()
    @is_not_blacklisted()
    @maintenance_check()
    async def temp_setup(self, ctx, category: discord.CategoryChannel, text_channel: discord.TextChannel = None):
        bot_id = self.bot.user.id
        setup_active = await unified_cache.get_channel_set_data(ctx.guild.id, bot_id)
        if setup_active:
            return schedule_delete(await ctx.send(view=ts_design.conflict_setup(), ephemeral=True))

        ok = await unified_cache.set_temp_setup_data(
            ctx.guild.id, bot_id, text_channel.id if text_channel else None, category.id
        )
        if ok:
            schedule_delete(await ctx.send(view=ts_design.setup_done(
                text_channel.mention if text_channel else None, category.name
            )))
        else:
            await ctx.send("Failed to save temp setup.", ephemeral=True)

    @commands.hybrid_command(name="clear-tempsetup", description="Remove the temp-setup category.", aliases=["cleartempsetup", "cts"])
    @commands.cooldown(1, 5, BucketType.user)
    @admin_or_owner()
    @is_not_blacklisted()
    @maintenance_check()
    async def clear_temp_setup(self, ctx):
        bot_id = self.bot.user.id
        await unified_cache.delete_temp_setup_data(ctx.guild.id, bot_id)
        # Also drop any active no-prefix VC ownership this bot held in the guild.
        await unified_cache.delete_bot_assignments(ctx.guild.id, bot_id)
        schedule_delete(await ctx.send(view=ts_design.setup_cleared()))

    @commands.hybrid_command(name="get-tempsetup", description="Show the category and text channel chosen with temp-setup.", aliases=["gettempsetup", "gts"])
    @commands.cooldown(1, 5, BucketType.user)
    @admin_or_owner()
    @is_not_blacklisted()
    @maintenance_check()
    async def get_temp_setup(self, ctx):
        bot_id = self.bot.user.id
        data = await unified_cache.get_temp_setup_data(ctx.guild.id, bot_id)
        if not data:
            return schedule_delete(await ctx.send(view=ts_design.no_setup()))

        tc_id = data["text_channel_id"]
        text_channel = ctx.guild.get_channel(tc_id) if tc_id else None
        category = ctx.guild.get_channel(data["category_id"])
        tc_mention = (text_channel.mention if text_channel else f"<#{tc_id}>") if tc_id else None
        cat_name = category.name if category else f"ID: {data['category_id']}"
        schedule_delete(await ctx.send(view=ts_design.current_setup(tc_mention, cat_name)))


async def setup(bot):
    await bot.add_cog(TempSetup(bot))

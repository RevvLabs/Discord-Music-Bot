import discord
from discord.ext import commands
import os
import json
from dotenv import load_dotenv
import voltricx
from utils.colours.embed_text_colours import wrap_green, wrap_red, wrap_yellow
from utils.logger.mewzik_logger import bot_logger

from utils.helper_function.bot_config import EMBED_COLOR
from utils.embed_designs import owner as owner_design

load_dotenv()
BOT_OWNER_IDS = [int(x.strip()) for x in os.getenv("BOT_OWNER_IDS", "").split(",") if x.strip()]

class CacheManager(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.group(name="cache", description="Manage and inspect the voltricx HyperCache.", invoke_without_command=True, case_insensitive=True, aliases=["hc", "hypercache"])
    async def cache(self, ctx: commands.Context):
        if ctx.author.id not in BOT_OWNER_IDS:
            return await ctx.send(view=owner_design.permission_denied(), ephemeral=True)
        
        # The bot runs with help_command=None, so send_help() would do nothing.
        stats = voltricx.Pool.get_cache_stats()
        await ctx.send(view=owner_design.cache_overview(
            stats['l1_queries'], stats['l2_tracks'], ctx.clean_prefix
        ))

    @cache.command(name="stats", description="Show how many searches and songs are cached. Works with the prefix only.", aliases=["s"])
    async def stats(self, ctx: commands.Context):
        if ctx.author.id not in BOT_OWNER_IDS:
            return await ctx.send(view=owner_design.permission_denied(), ephemeral=True)

        stats = voltricx.Pool.get_cache_stats()
        
        await ctx.send(view=owner_design.cache_stats(stats['l1_queries'], stats['l2_tracks']))

    @cache.command(name="export", description="Save the search cache to a text file and send it here. Works with the prefix only.", aliases=["exp"])
    async def export(self, ctx: commands.Context):
        if ctx.author.id not in BOT_OWNER_IDS:
            return await ctx.send(view=owner_design.permission_denied(), ephemeral=True)

        data = voltricx.Pool.export_cache_data()
        bot_name = os.getenv("BOT_NAME", "default")
        file_path = f"cache_export_{bot_name}.txt"
        
        # Format the data for better readability in the txt file
        content = "=== HyperCache Export ===\n\n"
        content += f"Timestamp: {discord.utils.utcnow()}\n"
        content += f"L1 Queries: {len(data['l1'])}\n"
        content += f"L2 Tracks: {len(data['l2'])}\n\n"
        
        content += "--- L1: Queries -> Track IDs ---\n"
        for query, tids in data['l1'].items():
            content += f"Q: {query}\n"
            content += f"IDs: {tids}\n\n"
            
        content += "--- L2: Track ID -> Title ---\n"
        for tid, title in data['l2'].items():
            content += f"{tid}: {title}\n"
            
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)
            
        await ctx.send(view=owner_design.cache_exported(file_path), file=discord.File(file_path))

    @cache.command(name="cacheclear", description="Forget all cached searches so songs are looked up fresh. Works with the prefix only.", aliases=["clear", "cc"])
    async def clear(self, ctx: commands.Context):
        if ctx.author.id not in BOT_OWNER_IDS:
            return await ctx.send(view=owner_design.permission_denied(), ephemeral=True)

        # voltricx has no public way to clear the cache without disconnecting
        # every node, so reach the private HyperCache on the Pool.
        cache = getattr(voltricx.Pool, "_Pool__cache", None)
        if cache is None:
            return await ctx.send(view=owner_design.cache_unavailable())

        before = cache.get_stats()
        cache.l1.clear()
        cache.l2.clear()
        # LFUCache.clear() leaves its hit counts behind, which would break eviction.
        cache.l2._frequencies.clear()
        await ctx.send(view=owner_design.cache_cleared(before['l1_queries'], before['l2_tracks']))

async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(CacheManager(bot))

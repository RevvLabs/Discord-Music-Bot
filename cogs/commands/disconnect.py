import discord
from discord.ext import commands
from discord.ext.commands import BucketType
from dotenv import load_dotenv

from utils.check_decorators.blacklist_checker import is_not_blacklisted
from utils.check_decorators.maintenance import maintenance_check
from utils.helper_function.voice_connected import ensure_voice
from utils.embed_designs import disconnect as disconnect_design
from utils.helper_function.auto_delete import schedule_delete

load_dotenv()


class disconnect(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.hybrid_command(name="disconnect", description="Make the bot leave the voice channel and end the session.", aliases=["dc"])
    @commands.cooldown(1, 3, BucketType.user)
    @is_not_blacklisted()
    @maintenance_check()
    async def disconnect(self, ctx: commands.Context):
        if not await ensure_voice(ctx):
            return
        if ctx.voice_client is None:
            return schedule_delete(await ctx.send(view=disconnect_design.not_connected()))

        schedule_delete(await ctx.send(view=disconnect_design.disconnected()))

        # The "disconnected" notice above replaces the "Session Over" one.
        from utils.helper_function.music_session import end_session
        await end_session(ctx.voice_client, notify=False)

        try:
            await ctx.voice_client.disconnect(force=True)
        except Exception:
            pass

async def setup(bot):
    await bot.add_cog(disconnect(bot))

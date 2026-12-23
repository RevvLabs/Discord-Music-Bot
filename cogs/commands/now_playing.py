import os
import asyncio
import aiohttp
import discord
from discord.ext import commands
from discord.ext.commands import BucketType
from io import BytesIO
from PIL import Image, ImageDraw
from utils.helper_function.setup_enforcer import enforce_setup
from utils.check_decorators.blacklist_checker import is_not_blacklisted
from utils.check_decorators.maintenance import maintenance_check
from utils.helper_function.VoltricxPlayer import LavaMusic
from dotenv import load_dotenv

from utils.helper_function.bot_config import EMBED_COLOR
from utils.embed_designs import now_playing as np_design
from utils.helper_function.auto_delete import schedule_delete
from utils.helper_function.safe_send import safe_send_file
from utils.helper_function import card_render as cr

load_dotenv()
BOT_NAME = os.getenv("BOT_NAME", "Mewzik")

class Now_Playing(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    def format_time(self, milliseconds: int) -> str:
        s = milliseconds // 1000
        return f"{s // 60}:{s % 60:02d}"

    def _render_now_playing_image(
        self,
        artwork_bytes: bytes | None,
        song_title: str,
        song_author: str,
        requested_by,
        progress_percent: float,
        position: int,
        length: int,
    ) -> BytesIO:
        # Pure-CPU PIL rendering — must be called via asyncio.to_thread so it
        # never blocks the event loop.
        W, H = 1000, 320
        cw, ch = cr.s(W), cr.s(H)
        art = cr.open_image(artwork_bytes)
        accent = cr.accent_color(art)

        # ── Background: the artwork itself, blurred and darkened ──────────────
        if art is not None:
            img = cr.blurred_backdrop(art, cw, ch, darken=175)
        else:
            img = Image.new("RGBA", (cw, ch), (20, 21, 27, 255))
        cr.glow(img, (cr.s(120), cr.s(40)), cr.s(260), accent, 60)

        # ── Artwork with soft shadow ──────────────────────────────────────────
        PAD, ART = 28, 264
        ax, ay, asz = cr.s(PAD), cr.s(PAD), cr.s(ART)
        cr.shadow(img, (ax, ay, ax + asz, ay + asz), radius=20, blur=16, alpha=150, offset=6)
        if art is not None:
            img.alpha_composite(cr.rounded(cr.cover(art, asz, asz), 20), (ax, ay))
        else:
            cr.panel(img, (ax, ay, ax + asz, ay + asz), 20, (46, 48, 58, 255))

        draw = ImageDraw.Draw(img)
        rx = cr.s(PAD + ART + 36)
        rw = cr.s(W - 36) - rx

        # ── Header: accent dot + label, brand on the right ────────────────────
        f_label = cr.font(14)
        hy = cr.s(42)
        dot = cr.s(5)
        draw.ellipse([rx, hy + cr.s(4), rx + dot * 2, hy + cr.s(4) + dot * 2], fill=(*accent, 255))
        cr.spaced(draw, (rx + dot * 2 + cr.s(10), hy), "NOW PLAYING", f_label, cr.FAINT)
        f_brand = cr.font(18, cr.FONT_PATH_BRAND)
        bw = cr.text_width(draw, BOT_NAME, f_brand)
        draw.text((rx + rw - bw, hy - cr.s(3)), BOT_NAME, font=f_brand, fill=cr.FAINT)

        # ── Title / artist ────────────────────────────────────────────────────
        f_title, f_artist = cr.font(40), cr.font(23)
        draw.text((rx, cr.s(76)), cr.fit(draw, song_title, f_title, rw), font=f_title, fill=cr.WHITE)
        draw.text((rx, cr.s(128)), cr.fit(draw, song_author, f_artist, rw), font=f_artist, fill=cr.DIM)

        # ── Requested-by pill ─────────────────────────────────────────────────
        req_name = getattr(requested_by, "display_name", str(requested_by))
        f_pill = cr.font(15)
        cr.pill(img, (rx, cr.s(170)), cr.fit(draw, f"Requested by  {req_name}", f_pill, rw - cr.s(30)),
                f_pill, cr.DIM, (255, 255, 255, 24), height=32)

        # ── Progress ──────────────────────────────────────────────────────────
        cr.progress_bar(img, rx, cr.s(238), rw, cr.s(7), progress_percent / 100, accent, knob=True)
        draw = ImageDraw.Draw(img)
        f_time = cr.font(15)
        pos_t, len_t = self.format_time(position), self.format_time(length)
        draw.text((rx, cr.s(258)), pos_t, font=f_time, fill=cr.FAINT)
        draw.text((rx + rw - cr.text_width(draw, len_t, f_time), cr.s(258)), len_t, font=f_time, fill=cr.FAINT)

        return cr.finish(img, radius=26)

    async def generate_now_playing_image(self, artwork_url, song_title, song_author,
                                          requested_by, progress_percent, position, length) -> BytesIO:
        artwork_bytes = None
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=8)) as session:
                async with session.get(artwork_url) as resp:
                    if resp.status == 200:
                        artwork_bytes = await resp.read()
        except Exception:
            pass

        return await asyncio.to_thread(
            self._render_now_playing_image,
            artwork_bytes, song_title, song_author,
            requested_by, progress_percent, position, length,
        )

    @commands.hybrid_command(
        name="nowplaying", aliases=["np", "info"],
        description="Show an image card with the current song, its progress and who requested it."
    )
    @commands.cooldown(1, 3, BucketType.user)
    @is_not_blacklisted()
    @maintenance_check()
    async def now_playing(self, ctx):
        if not await enforce_setup(ctx, EMBED_COLOR):
            return

        player: LavaMusic = ctx.guild.voice_client

        if player and player.current:
            track    = player.current
            artwork  = track.artwork or "https://files.shapes.inc/5a628ca9.png"
            length   = track.length
            position = player.position
            metadata = player.metadata.get(track, {})
            requestor = metadata.get("requestor", player.client.user)

            progress_percent = (position / length * 100) if length > 0 else 0

            buf = await self.generate_now_playing_image(
                artwork_url=artwork,
                song_title=track.title,
                song_author=track.author,
                requested_by=requestor,
                progress_percent=progress_percent,
                position=position,
                length=length,
            )

            # If the guild has file uploads limited (Discord error 400001),
            # safe_send_file posts the text fallback instead of failing silently.
            fallback = np_design.now_playing_text(
                title=track.title,
                author=track.author,
                requested_by=getattr(requestor, "mention", str(requestor)),
                elapsed=self.format_time(position),
                duration=self.format_time(length),
                progress_percent=progress_percent,
            )
            # Image cards stay in the channel (no auto-delete); errors still clean up.
            await safe_send_file(
                ctx, data=buf, filename="now_playing.png", fallback=fallback,
            )
        else:
            schedule_delete(await ctx.send(view=np_design.not_playing()))


async def setup(bot):
    await bot.add_cog(Now_Playing(bot))

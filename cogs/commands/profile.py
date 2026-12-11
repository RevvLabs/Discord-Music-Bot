import os
import asyncio
import aiohttp
import asyncpg
import discord
from discord.ext import commands
from discord.ext.commands import BucketType
from io import BytesIO
from PIL import Image, ImageDraw
from dotenv import load_dotenv
from utils.check_decorators.blacklist_checker import is_not_blacklisted
from utils.check_decorators.maintenance import maintenance_check
from utils.check_decorators.dj_checker import dj_check_member
from utils.helper_function.auto_delete import schedule_delete
from utils.helper_function.safe_send import safe_send_file
from utils.helper_function import card_render as cr
from utils.helper_function import source_icons
from utils.helper_function.badge_icon import (
    LISTENER_RANK_TIERS, SONG_BADGE_TIERS, listener_rank_icon, song_badge_icon,
)

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")
BOT_NAME = os.getenv("BOT_NAME", "Mewzik")

BADGES = [
    ("Beginner",           1),
    ("Casual Listener",  100),
    ("Playlist Explorer", 200),
    ("Genre Enthusiast",  400),
    ("Album Collector",   800),
    ("Concert Goer",     1200),
    ("Lyric Analyst",    1500),
    ("Music Historian",  2000),
    ("Superfan",         2500),
    ("Audiophile",       3000),
    ("Music Critic",     3600),
    ("Trendsetter",      4200),
    ("Setlist Curator",  5000),
    ("Music Virtuoso",   6000),
    ("Soundtrack To Life", 7000),
    ("Timeless Listener", 10000),
]


# Listening rank ladder: (name, hours needed).
LISTENING_RANKS = [
    ("Fresh Ears",         0),
    ("Warming Up",         1),
    ("Daily Listener",     5),
    ("Groove Rider",      10),
    ("Night Owl",         25),
    ("Beat Devotee",      50),
    ("Melody Addict",    100),
    ("Sound Voyager",    200),
    ("Rhythm Master",    350),
    ("Legend of Sound",  500),
    ("Eternal Listener", 1000),
]


# Every rank gets its own emblem (badge_icon.py); its ladders must match these lists.
assert len(BADGES) == SONG_BADGE_TIERS, "BADGES and badge_icon song ladder differ in length"
assert len(LISTENING_RANKS) == LISTENER_RANK_TIERS, "LISTENING_RANKS and badge_icon listener ladder differ in length"

def _tier_info(value: float, tiers: list) -> tuple[str, str | None, float, float | None]:
    """(current tier, next tier or None, % progress to next, next threshold or None)."""
    current = tiers[0][0]
    for name, threshold in tiers:
        if value >= threshold:
            current = name
        else:
            return current, name, (value / threshold) * 100, threshold
    return current, None, 100.0, None


def _listening_rank_info(minutes: float):
    return _tier_info(minutes / 60, LISTENING_RANKS)


def _badge_info(songs):
    current = BADGES[0][0]
    next_name = None
    progress = 0.0
    for name, threshold in BADGES:
        if songs >= threshold:
            current = name
        else:
            next_name = name
            progress = (songs / threshold) * 100
            break
    return current, next_name, progress


def _time_str(minutes: float) -> str:
    m = int(minutes)
    if m >= 100 * 60:  # long totals: hours only, so the value stays short
        return f"{m // 60:,}h"
    if m >= 60:
        return f"{m // 60}h {m % 60}m"
    return f"{m}m"


class Profile(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    def _render_profile_card(
        self,
        avatar_bytes: bytes | None,
        display_name: str,
        total_songs: int,
        total_minutes: float,
        global_rank,
        server_rank,
        server_songs: int,
        server_minutes: float,
        fav_count: int,
        playlist_count: int,
        source_rows: list,
        guild_name: str,
        source_icons: dict | None = None,
    ) -> BytesIO:
        # Pure-CPU PIL rendering — must be called via asyncio.to_thread so it
        # never blocks the event loop.
        W, H = 1000, 556
        PAD, GAP = 36, 16
        cw, ch = cr.s(W), cr.s(H)
        avatar = cr.open_image(avatar_bytes)
        accent = cr.accent_color(avatar)
        TILE = (255, 255, 255, 13)
        LINE = (255, 255, 255, 18)

        img = Image.new("RGBA", (cw, ch), (17, 18, 23, 255))
        cr.glow(img, (cr.s(90), cr.s(60)), cr.s(320), accent, 70)
        cr.glow(img, (cr.s(W - 60), cr.s(H + 40)), cr.s(260), accent, 28)
        draw = ImageDraw.Draw(img)

        f_lab = cr.font(12)      # small caps labels
        f_body = cr.font(16)
        f_note = cr.font(14)

        def label(xy, text, max_px=None):
            t = cr.fit_spaced(draw, text, f_lab, max_px, tracking=1.6) if max_px else text
            cr.spaced(draw, xy, t, f_lab, cr.FAINT, tracking=1.6)

        # ── Header ────────────────────────────────────────────────────────────
        AV = 104
        ax, ay, asz = cr.s(PAD), cr.s(PAD), cr.s(AV)
        ring = cr.s(4)
        draw.ellipse([ax - ring, ay - ring, ax + asz + ring - 1, ay + asz + ring - 1], fill=(*accent, 255))
        if avatar is not None:
            img.alpha_composite(cr.circle(avatar, asz), (ax, ay))
        else:
            draw.ellipse([ax, ay, ax + asz - 1, ay + asz - 1], fill=(52, 54, 64, 255))
        draw = ImageDraw.Draw(img)

        f_brand = cr.font(18, cr.FONT_PATH_BRAND)
        bw = cr.text_width(draw, BOT_NAME, f_brand)
        draw.text((cr.s(W - PAD) - bw, cr.s(PAD + 2)), BOT_NAME, font=f_brand, fill=cr.FAINT)
        lib = f"{fav_count:,} favorites  ·  {playlist_count:,} playlists"
        draw.text((cr.s(W - PAD) - cr.text_width(draw, lib, f_note), cr.s(PAD + 32)), lib, font=f_note, fill=cr.FAINT)

        nx = cr.s(PAD + AV + 28)
        f_name = cr.font(34)
        name_max = cr.s(W - PAD) - nx - cr.text_width(draw, lib, f_note) - cr.s(24)
        draw.text((nx, cr.s(PAD + 4)), cr.fit(draw, display_name, f_name, name_max), font=f_name, fill=cr.WHITE)

        badge, next_badge, badge_pct, badge_goal = _tier_info(total_songs, BADGES)
        rank, next_rank, rank_pct, rank_goal = _listening_rank_info(total_minutes)

        # Two rank titles, each an emblem (badge_icon.py) + its name, drawn
        # straight on the card: song badge, then listener rank.
        badge_tier = next(i for i, (name, _) in enumerate(BADGES, 1) if name == badge)
        rank_tier = next(i for i, (name, _) in enumerate(LISTENING_RANKS, 1) if name == rank)
        f_chip = cr.font(18)
        emblem_sz = cr.s(56)
        ey = cr.s(PAD + 48)
        cx = nx - cr.s(6)  # emblems have transparent margin; line them up with the name
        for value, emblem in (
            (badge, song_badge_icon(emblem_sz, badge_tier)),
            (rank, listener_rank_icon(emblem_sz, rank_tier)),
        ):
            img.alpha_composite(emblem, (cx, ey))
            draw = ImageDraw.Draw(img)
            tx = cx + emblem_sz + cr.s(6)
            draw.text((tx, ey + (emblem_sz - cr.s(22)) // 2), value, font=f_chip, fill=(*accent, 255))
            cx = tx + cr.text_width(draw, value, f_chip) + cr.s(22)

        # ── Stats table: Global vs This server ────────────────────────────────
        ty0, th = 172, 172
        x0, x1 = cr.s(PAD), cr.s(W - PAD)
        cr.panel(img, (x0, cr.s(ty0), x1, cr.s(ty0 + th)), 18, TILE)
        draw = ImageDraw.Draw(img)

        first_col = cr.s(300)
        col_w = (x1 - x0 - first_col - cr.s(22)) // 3
        cols = [x0 + first_col + i * col_w for i in range(3)]
        for cxp, head in zip(cols, ("LISTENING TIME", "SONGS PLAYED", "RANK")):
            label((cxp, cr.s(ty0 + 20)), head)

        def rank_text(r):
            return f"#{r:,}" if r else "—"

        rows = [
            ("Global", "all servers", _time_str(total_minutes), f"{total_songs:,}", rank_text(global_rank)),
            ("This server", guild_name, _time_str(server_minutes), f"{server_songs:,}", rank_text(server_rank)),
        ]
        f_row, f_val = cr.font(20), cr.font(26)
        for i, (name, sub, t, songs, rk) in enumerate(rows):
            ry = cr.s(ty0 + 54 + i * 60)
            if i:
                lay, d = cr.layer((x1 - x0 - cr.s(44), cr.s(1)))
                d.rectangle([0, 0, lay.width, lay.height], fill=LINE)
                img.alpha_composite(lay, (x0 + cr.s(22), ry - cr.s(12)))
                draw = ImageDraw.Draw(img)
            draw.text((x0 + cr.s(22), ry), name, font=f_row, fill=cr.WHITE)
            draw.text((x0 + cr.s(22), ry + cr.s(26)), cr.fit(draw, sub, f_note, first_col - cr.s(40)),
                      font=f_note, fill=cr.FAINT)
            for cxp, val in zip(cols, (t, songs, rk)):
                draw.text((cxp, ry + cr.s(4)), cr.fit(draw, val, f_val, col_w - cr.s(12)), font=f_val, fill=cr.WHITE)

        # ── Bottom: top sources | progress to next titles ─────────────────────
        by0, bh = ty0 + th + GAP, H - PAD - (ty0 + th + GAP)
        split = PAD + (W - PAD * 2 - GAP) * 0.5
        lx0, lx1 = cr.s(PAD), cr.s(split)
        rx0, rx1 = cr.s(split + GAP), cr.s(W - PAD)
        cr.panel(img, (lx0, cr.s(by0), lx1, cr.s(by0 + bh)), 18, TILE)
        cr.panel(img, (rx0, cr.s(by0), rx1, cr.s(by0 + bh)), 18, TILE)
        draw = ImageDraw.Draw(img)

        label((lx0 + cr.s(22), cr.s(by0 + 20)), "WHERE YOU LISTEN")
        # Percentages are of ALL sources. The top 3 are named; every source
        # beyond them is summed into a 4th "Others" row.
        total_sc = sum(r["count"] for r in source_rows) or 1
        shown = [(str(r["source"]), r["count"]) for r in source_rows]
        if len(shown) > 3:
            shown = shown[:3] + [("Others", sum(c for _, c in shown[3:]))]
        if not shown:
            draw.text((lx0 + cr.s(22), cr.s(by0 + 64)), "No listening history yet", font=f_body, fill=cr.DIM)
        name_w, pct_w = cr.s(158), cr.s(52)
        icon_sz, icon_gap = cr.s(20), cr.s(10)
        f_letter = cr.font(11)
        bar_x = lx0 + cr.s(22) + name_w
        bar_w = lx1 - cr.s(22) - pct_w - bar_x
        step = 32 if len(shown) <= 3 else 25
        for i, (source, count) in enumerate(shown):
            ry = cr.s(by0 + 48 + i * step)
            pct = count / total_sc
            # Source icon (bot emoji), letter badge if none; "Others" gets "+".
            ic = cr.icon((source_icons or {}).get(source), icon_sz)
            if ic is None:
                ic = cr.letter_badge(icon_sz, "+" if source == "Others" else source[:1].upper(), accent, f_letter)
            img.alpha_composite(ic, (lx0 + cr.s(22), ry + cr.s(1)))
            draw = ImageDraw.Draw(img)
            tx = lx0 + cr.s(22) + icon_sz + icon_gap
            draw.text((tx, ry), cr.fit(draw, source, f_body, name_w - icon_sz - icon_gap - cr.s(10)),
                      font=f_body, fill=cr.DIM)
            fade = (1.0, 0.78, 0.6, 0.45)[i]
            color = tuple(int(c * fade + 40 * (1 - fade)) for c in accent)
            cr.progress_bar(img, bar_x, ry + cr.s(8), bar_w, cr.s(7), pct, color)
            draw = ImageDraw.Draw(img)
            pt = f"{pct * 100:.0f}%"
            draw.text((lx1 - cr.s(22) - cr.text_width(draw, pt, f_body), ry), pt, font=f_body, fill=cr.WHITE)

        label((rx0 + cr.s(22), cr.s(by0 + 20)), "NEXT TITLES")
        inner = rx1 - rx0 - cr.s(44)
        songs_left = (badge_goal - total_songs) if badge_goal else 0
        mins_left = (rank_goal * 60 - total_minutes) if rank_goal else 0
        progress_rows = [
            ("Song badge", next_badge, badge, badge_pct,
             f"{songs_left:,} song{'s' if songs_left != 1 else ''} to go" if next_badge else "top badge reached"),
            ("Listener rank", next_rank, rank, rank_pct,
             f"{_time_str(mins_left)} to go" if next_rank else "top rank reached"),
        ]
        for i, (kind, nxt, cur, pct, note) in enumerate(progress_rows):
            ry = cr.s(by0 + 48 + i * 50)
            nw = cr.text_width(draw, note, f_note)
            kw = cr.text_width(draw, f"{kind}  ", f_body)
            draw.text((rx0 + cr.s(22), ry), f"{kind}  ", font=f_body, fill=cr.FAINT)
            draw.text((rx0 + cr.s(22) + kw, ry), cr.fit(draw, nxt or cur, f_body, inner - kw - nw - cr.s(12)),
                      font=f_body, fill=cr.WHITE)
            draw.text((rx1 - cr.s(22) - nw, ry + cr.s(2)), note, font=f_note, fill=cr.DIM)
            cr.progress_bar(img, rx0 + cr.s(22), ry + cr.s(28), inner, cr.s(7),
                            pct / 100 if nxt else 1.0, accent)
            draw = ImageDraw.Draw(img)

        return cr.finish(img, radius=26)

    async def generate_profile_card(self, user, display_name, total_songs, total_minutes,
                                     global_rank, server_rank, server_songs, server_minutes,
                                     fav_count, playlist_count, source_rows, guild_name) -> BytesIO:
        avatar_bytes = None
        try:
            # display_avatar = server avatar if set, else global, else default.
            # Request a 256px PNG (animated avatars stay GIF; the first frame is used).
            url = user.display_avatar.replace(size=256, static_format="png").url
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=8)) as session:
                async with session.get(url) as resp:
                    if resp.status == 200:
                        avatar_bytes = await resp.read()
        except Exception:
            pass

        icons = await source_icons.fetch_icons([str(r["source"]) for r in source_rows[:3]])

        return await asyncio.to_thread(
            self._render_profile_card,
            avatar_bytes, display_name, total_songs, total_minutes,
            global_rank, server_rank, server_songs, server_minutes,
            fav_count, playlist_count, source_rows, guild_name, icons,
        )

    @commands.hybrid_command(name="profile", description="View your music profile card.", aliases=["pf", "prof"])
    @commands.cooldown(1, 5, BucketType.user)
    @is_not_blacklisted()
    @maintenance_check()
    async def profile(self, ctx: commands.Context, member: discord.Member = None):
        target = member or ctx.author

        # Viewing someone else's profile is DJ-only; your own is always allowed.
        if target.id != ctx.author.id:
            allowed, role_id = await dj_check_member(ctx.author, ctx.guild)
            if not allowed:
                from utils.embed_designs import profile as prof_design
                role = ctx.guild.get_role(role_id) if (ctx.guild and role_id) else None
                await ctx.send(
                    view=prof_design.dj_only_others(role.name if role else None),
                    ephemeral=True,
                )
                return

        user_id = target.id
        guild_id = ctx.guild.id

        await ctx.defer()

        conn = None
        try:
            conn = await asyncpg.connect(DATABASE_URL)

            totals = await conn.fetchrow(
                "SELECT COALESCE(SUM(count), 0) AS songs, COALESCE(SUM(minutes), 0) AS minutes "
                "FROM user_counts WHERE user_id = $1",
                user_id
            )
            total_songs   = int(totals["songs"])
            total_minutes = float(totals["minutes"])

            rank_rows = await conn.fetch(
                "SELECT user_id FROM user_counts WHERE guild_id = $1 ORDER BY count DESC, minutes DESC",
                guild_id
            )
            server_rank = next(
                (i + 1 for i, r in enumerate(rank_rows) if r["user_id"] == user_id), None
            )

            server_row = await conn.fetchrow(
                "SELECT count, minutes FROM user_counts WHERE guild_id = $1 AND user_id = $2",
                guild_id, user_id
            )
            server_songs = int(server_row["count"]) if server_row else 0
            server_minutes = float(server_row["minutes"]) if server_row else 0.0

            # Global rank: position among all users by total songs, then minutes.
            global_rank = await conn.fetchval(
                """
                SELECT rnk FROM (
                    SELECT user_id,
                           RANK() OVER (ORDER BY SUM(count) DESC, SUM(minutes) DESC) AS rnk
                    FROM user_counts GROUP BY user_id
                ) ranked WHERE user_id = $1
                """,
                user_id
            )

            source_rows = await conn.fetch(
                "SELECT source, count FROM user_source_stats WHERE user_id = $1 ORDER BY count DESC",
                user_id
            )

            fav_count = await conn.fetchval(
                "SELECT COUNT(*) FROM user_favorites WHERE user_id = $1", user_id
            ) or 0

            playlist_count = await conn.fetchval(
                "SELECT COUNT(*) FROM user_playlists WHERE user_id = $1", user_id
            ) or 0

        except Exception as e:
            from utils.embed_designs import profile as prof_design
            return schedule_delete(await ctx.send(view=prof_design.db_error(str(e))))
        finally:
            if conn:
                await conn.close()

        buf = await self.generate_profile_card(
            user=target,
            display_name=target.display_name,
            total_songs=total_songs,
            total_minutes=total_minutes,
            global_rank=global_rank,
            server_rank=server_rank,
            server_songs=server_songs,
            server_minutes=server_minutes,
            fav_count=fav_count,
            playlist_count=playlist_count,
            source_rows=[{"source": r["source"], "count": r["count"]} for r in source_rows],
            guild_name=ctx.guild.name,
        )

        # Upload the card. If the guild has file uploads limited (Discord error
        # 400001), safe_send_file posts the text fallback instead of failing.
        from utils.embed_designs import profile as prof_design
        current_badge, _, _ = _badge_info(total_songs)
        fallback = prof_design.card_text_fallback(
            display_name=target.display_name,
            badge=current_badge or "Beginner",
            listening_rank=_listening_rank_info(total_minutes)[0],
            total_songs=total_songs,
            listening_time=_time_str(total_minutes),
            global_rank=global_rank,
            server_rank=server_rank,
            server_songs=server_songs,
            server_listening_time=_time_str(server_minutes),
            fav_count=fav_count,
            playlist_count=playlist_count,
            top_sources=[(r["source"], r["count"]) for r in source_rows[:3]]
            + ([("Others", sum(r["count"] for r in source_rows[3:]))] if len(source_rows) > 3 else []),
            guild_name=ctx.guild.name,
        )
        # Image cards stay in the channel (no auto-delete); errors still clean up.
        await safe_send_file(
            ctx, data=buf, filename="profile_card.png", fallback=fallback,
        )


async def setup(bot):
    await bot.add_cog(Profile(bot))

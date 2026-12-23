import os

import discord
from discord.ext import commands
from discord.ext.commands import BucketType

from utils.check_decorators.blacklist_checker import is_not_blacklisted
from utils.check_decorators.maintenance import maintenance_check
from utils.helper_function.bot_config import EMBED_COLOR
from utils.helper_function.auto_delete import schedule_delete
from utils.helper_function.command_catalog import CATEGORIES as CATALOG


BOT_OWNER_IDS = {int(x) for x in os.getenv("BOT_OWNER_IDS", "").split(",") if x.strip().isdigit()}

# ── Category data ──────────────────────────────────────────────────────────────
# Built from the shared catalogue: the admin and owner commands, plus these
# server tools that members can run too.

_ALSO_SHOWN = {
    "djlockstatus": "Anyone",
    "fix": "Anyone in VC",
    "setprefix": "Administrator (to change)",
}


def _entry(category, name, args, desc, who, _example):
    # `cache` is a prefix-only command group, so it has no slash form.
    usage = f"{'' if name.startswith('cache ') else '/'}{name} {args}".strip()
    if name in _ALSO_SHOWN:
        permission = _ALSO_SHOWN[name]
    elif who == "owner":
        permission = "Bot Owner"
    else:
        permission = "Manage Server" if category == "DJ & Session" else "Administrator"
    return (usage, desc, permission)


CATEGORIES = {}
for _name, _data in CATALOG.items():
    _commands = [
        _entry(_name, *cmd)
        for cmd in _data["commands"]
        if cmd[3] in ("admin", "owner") or cmd[0] in _ALSO_SHOWN
    ]
    if _commands:
        CATEGORIES[_name] = {"emoji": _data["emoji"], "desc": _data["desc"], "commands": _commands}

OVERVIEW_ORDER = list(CATEGORIES.keys())


def _status_dot(bot, usage: str) -> str:
    """🟢 if the command is loaded, 🔴 if its cog failed to load."""
    name = usage.lstrip("/").split(" <")[0].split(" [")[0]
    return "🟢 " if bot.get_command(name) else "🔴 "


def _build_container(category: str | None, status_bot=None) -> discord.ui.Container:
    """Pass status_bot (bot owners only) to show whether owner commands loaded."""
    if category and category in CATEGORIES:
        cat = CATEGORIES[category]
        show_status = status_bot is not None and category == "Bot Owner"
        lines = "\n".join(
            f"{_status_dot(status_bot, cmd) if show_status else ''}`{cmd}` — {desc}\n> *Requires: {perm}*"
            for cmd, desc, perm in cat["commands"]
        )
        return discord.ui.Container(
            discord.ui.TextDisplay(content=f"## {cat['emoji']} {category}"),
            discord.ui.Separator(visible=True, spacing=discord.SeparatorSpacing.small),
            discord.ui.TextDisplay(content=f"*{cat['desc']}*\n\n{lines}"),
            discord.ui.Separator(visible=False, spacing=discord.SeparatorSpacing.small),
            discord.ui.TextDisplay(content="*Use the dropdown to switch categories.*"),
            accent_color=EMBED_COLOR,
        )

    # Overview
    total = sum(len(v["commands"]) for v in CATEGORIES.values())
    lines = "\n".join(
        f"{v['emoji']} **{cat}** — {len(v['commands'])} command{'s' if len(v['commands']) != 1 else ''}"
        for cat, v in CATEGORIES.items()
    )
    return discord.ui.Container(
        discord.ui.TextDisplay(content="## ⚙️ Admin & Owner Help"),
        discord.ui.Separator(visible=True, spacing=discord.SeparatorSpacing.small),
        discord.ui.TextDisplay(
            content=f"Commands for server admins, managers, and the bot owner.\n\n{lines}\n\n*{total} total commands*"
        ),
        discord.ui.Separator(visible=False, spacing=discord.SeparatorSpacing.small),
        discord.ui.TextDisplay(content="*Select a category from the dropdown below.*"),
        accent_color=EMBED_COLOR,
    )


class AdminHelpDropdown(discord.ui.Select):
    def __init__(self):
        options = [discord.SelectOption(label="Overview", value="overview", description="Summary of all categories", emoji="📋")]
        for cat, v in CATEGORIES.items():
            options.append(discord.SelectOption(
                label=cat,
                value=cat,
                description=v["desc"][:50],
                emoji=v["emoji"],
            ))
        super().__init__(placeholder="Select a category…", options=options, min_values=1, max_values=1)

    async def callback(self, interaction: discord.Interaction):
        selected = self.values[0]
        cat = None if selected == "overview" else selected

        view = discord.ui.LayoutView()
        is_owner = interaction.user.id in BOT_OWNER_IDS
        view.add_item(_build_container(cat, interaction.client if is_owner else None))
        row = discord.ui.ActionRow()
        row.add_item(AdminHelpDropdown())
        view.add_item(row)

        await interaction.response.edit_message(view=view)


class AdminHelpView(discord.ui.LayoutView):
    def __init__(self):
        super().__init__(timeout=120)
        self.message: discord.Message | None = None
        self.add_item(_build_container(None))
        row = discord.ui.ActionRow()
        row.add_item(AdminHelpDropdown())
        self.add_item(row)

    async def on_timeout(self):
        if self.message:
            try:
                v = discord.ui.LayoutView()
                v.add_item(discord.ui.Container(
                    discord.ui.TextDisplay(content="⏳ Closed — inactive for too long."),
                    accent_color=discord.Color.from_rgb(128, 128, 128),
                ))
                await self.message.edit(view=v)
            except Exception:
                pass


class AdminHelp(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.hybrid_command(
        name="adminhelp",
        description="Browse the admin and bot owner commands and the permission each one needs.",
        aliases=["ahelp", "adminh"],
    )
    @commands.cooldown(1, 5, BucketType.user)
    @is_not_blacklisted()
    @maintenance_check()
    async def adminhelp(self, ctx: commands.Context):
        view = AdminHelpView()
        msg = await ctx.send(view=view, ephemeral=True)
        view.message = msg


async def setup(bot):
    await bot.add_cog(AdminHelp(bot))

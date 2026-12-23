import discord
from discord.ext import commands
from discord.ext.commands import BucketType
from utils.check_decorators.maintenance import maintenance_check
from utils.helper_function.unified_cache_manager import unified_cache

MAX_FIELD_LENGTH = 1024  
EXCLUDED_COMMANDS = ["forcefix", "jishaku", "help"] 
from utils.check_decorators.blacklist_checker import is_not_blacklisted
import os
from dotenv import load_dotenv
load_dotenv()
from utils.helper_function.bot_config import EMBED_COLOR, BOT_NAME
from utils.helper_function.auto_delete import schedule_delete
from utils.helper_function.command_catalog import CATEGORIES, find_command

async def get_prefix(guild_id, bot_id=0):
    return await unified_cache.get_prefix(guild_id, bot_id)





# Owner commands are listed by /adminhelp only.
HELP_CATEGORIES = {name: data for name, data in CATEGORIES.items() if name != "Bot Owner"}
WHO = {"all": "Everyone", "dj": "DJ role, once one is set", "admin": "Server admins", "owner": "Bot owner"}
TAGS = {"all": "", "dj": " *(DJ)*", "admin": " *(admin)*"}


def home_content() -> str:
    lines = "\n".join(
        f"{d['emoji']} **{name}** ({len(d['commands'])}): {d['desc']}"
        for name, d in HELP_CATEGORIES.items()
    )
    return (
        f"## Help Menu\n{lines}\n\n"
        "*For admin & owner commands use `/adminhelp`*\n"
        "*Select a category from the dropdown menu below.*"
    )


def category_content(name: str) -> str:
    data = HELP_CATEGORIES[name]
    lines = "\n".join(
        f"`{cmd}` — {desc}{TAGS[who]}" for cmd, _, desc, who, _ in data["commands"]
    )
    note = ""
    if any(c[3] == "dj" for c in data["commands"]):
        note = "\n\n*DJ: needs the DJ role once a server sets one. Admins can change this with `/djlock` and `/djunlock`.*"
    return f"## {data['emoji']} {name}\n{data['desc']}\n\n{lines}{note}"


def all_content() -> str:
    content = "## All Commands\n\n"
    total = 0
    for name, data in HELP_CATEGORIES.items():
        total += len(data["commands"])
        names = " ".join(f"`{c[0]}`" for c in data["commands"])
        content += f"{data['emoji']} **{name}** ({len(data['commands'])})\n{names}\n\n"
    return content + f"*{total} commands • Use `/adminhelp` for admin & owner commands • {BOT_NAME}*"


class HelpDropdown(discord.ui.Select):
    def __init__(self, bot, author, parent_view=None):
        self.bot = bot
        self.author = author  
        self.parent_view = parent_view
        options = [
            discord.SelectOption(label="Home",         description="Return to the Home menu.", emoji="🏠"),
            discord.SelectOption(label="All Commands", description="Display all available commands.", emoji="📋"),
        ]
        options += [
            discord.SelectOption(label=name, description=data["desc"][:100], emoji=data["emoji"])
            for name, data in HELP_CATEGORIES.items()
        ]
        super().__init__(placeholder="Choose a category to explore...", options=options)

    async def callback(self, interaction: discord.Interaction):

        if interaction.user != self.author:
            if not interaction.response.is_done():
                await interaction.response.send_message("You are not authorized to interact with this menu.", ephemeral=True)
            else:
                await interaction.followup.send("You are not authorized to interact with this menu.", ephemeral=True)
            return

        choice = self.values[0]
        if choice == "Home":
            content = home_content()
        elif choice == "All Commands":
            content = all_content()
        else:
            content = category_content(choice)
        await self.parent_view.update_content(interaction, content)

class HelpDropdownView(discord.ui.LayoutView):
    def __init__(self, bot, author, content="Select a category to begin.", message=None):
        super().__init__()
        self.timeout = 60
        self.bot = bot
        self.author = author
        self.message = message  
        
        self.display = discord.ui.TextDisplay(content=content)
        self.container = discord.ui.Container(self.display, accent_color=EMBED_COLOR)
        
        self.row = discord.ui.ActionRow()
        self.dropdown = HelpDropdown(bot, author, parent_view=self)
        self.row.add_item(self.dropdown)
        
        self.add_item(self.container)
        self.add_item(self.row)

    async def update_content(self, interaction: discord.Interaction, content: str):
        self.display.content = content
        await interaction.response.edit_message(view=self)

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

class Help(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.hybrid_command(name="help", description="Browse commands by category, or see the details of one command.", aliases=["h", "cmds"])
    @commands.cooldown(1, 3, BucketType.user)
    @maintenance_check()
    @is_not_blacklisted()
    async def help_command(self, ctx, *, command_name=None):
        try:
            guild_id = ctx.guild.id
            prefix = await get_prefix(guild_id, ctx.bot.user.id)
            
            if command_name:
                command = ctx.bot.get_command(command_name.strip().lower())
                found = find_command(command.qualified_name) if command else None
                if found:
                    category, (name, args, desc, who, example) = found
                    aliases = ", ".join(f"` {f'{command.full_parent_name} {a}'.strip()} `" for a in command.aliases) or "` None `"
                    embed = discord.Embed(
                        title=f"Help: {name}",
                        description=desc,
                        color=EMBED_COLOR,
                    )
                    embed.add_field(name="Category", value=f"` {category} `", inline=True)
                    embed.add_field(name="Who can use it", value=f"` {WHO[who]} `", inline=True)
                    if command.cooldown:
                        embed.add_field(name="Cooldown", value=f"` {command.cooldown.per:g} second(s) `", inline=True)
                    embed.add_field(name="Aliases", value=aliases, inline=False)
                    embed.add_field(name="Usage", value=f"`{f'{prefix}{name} {args}'.strip()}`", inline=False)
                    embed.add_field(name="Example", value=f"```{prefix}{example}```", inline=False)
                    schedule_delete(await ctx.send(embed=embed))
                elif command and command.name not in EXCLUDED_COMMANDS:
                    aliases = ", ".join(f"` {f'{command.full_parent_name} {a}'.strip()} `" for a in command.aliases) or "` None `"
                    embed = discord.Embed(
                        title=f"Help: {command.qualified_name}",
                        color=EMBED_COLOR,
                    )
                    embed.add_field(name="Description", value=f"`{command.description or 'No description available.'}`", inline=False)
                    embed.add_field(name="Aliases",     value=aliases, inline=False)
                    embed.add_field(name="Usage",       value=f"`{prefix}{command.qualified_name} {command.signature}`".replace(" `", "`"), inline=False)
                    schedule_delete(await ctx.send(embed=embed))
                else:
                    embed = discord.Embed(
                        description=f"Command `{command_name}` not found.",
                        color=EMBED_COLOR,
                    )
                    schedule_delete(await ctx.send(embed=embed))
            else:
                content = home_content()

                view = HelpDropdownView(self.bot, ctx.author, content=content)
                message = await ctx.send(view=view)  
                view.message = message

        except Exception as e:
            import traceback
            traceback.print_exc()
            v = discord.ui.LayoutView()
            v.add_item(discord.ui.Container(
                discord.ui.TextDisplay(content=f"> An error occurred: {str(e)}"),
                accent_color=EMBED_COLOR,
            ))
            schedule_delete(await ctx.send(view=v))


async def setup(bot):
    await bot.add_cog(Help(bot))

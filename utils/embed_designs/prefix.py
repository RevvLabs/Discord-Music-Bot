import discord
from utils.helper_function.embed_layout import build_basic_layout


def current(prefix: str) -> discord.ui.LayoutView:
    return build_basic_layout(description=f"My prefix in this server is `{prefix}`")


def updated(prefix: str) -> discord.ui.LayoutView:
    return build_basic_layout(description=f"Prefix updated to `{prefix}`")


def reset(prefix: str) -> discord.ui.LayoutView:
    return build_basic_layout(description=f"Prefix reset to the default `{prefix}`")


def invalid(max_len: int) -> discord.ui.LayoutView:
    return build_basic_layout(
        description=f"Prefix must be 1-{max_len} characters with no spaces, backticks, or mentions."
    )


def failed() -> discord.ui.LayoutView:
    return build_basic_layout(description="Couldn't save the prefix. Please try again later.")


def no_permission() -> discord.ui.LayoutView:
    return build_basic_layout(description="Only server administrators or the bot owners can change the prefix.")

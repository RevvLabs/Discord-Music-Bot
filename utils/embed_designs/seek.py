import discord
from utils.helper_function.embed_layout import build_basic_layout


def seeked(seconds: int) -> discord.ui.LayoutView:
    minutes, secs = divmod(seconds, 60)
    return build_basic_layout(description=f"### Seeked\nJumped to **{minutes}:{secs:02}** in the track.")


def invalid_input() -> discord.ui.LayoutView:
    return build_basic_layout(description="### Invalid Input\nUse seconds or minutes:seconds, e.g. `90` or `1:30`.")


def not_playing() -> discord.ui.LayoutView:
    return build_basic_layout(description="### Seek\nI'm not playing anything to seek.")


def error(msg: str) -> discord.ui.LayoutView:
    return build_basic_layout(description=f"### Error\nAn error occurred while seeking: {msg}")

import discord
from utils.helper_function.embed_layout import build_basic_layout


def autoplay_on() -> discord.ui.LayoutView:
    return build_basic_layout(
        description="▶ Autoplay is **on**. When the queue ends I'll keep playing "
                    "random songs from recently played music."
    )


def autoplay_off() -> discord.ui.LayoutView:
    return build_basic_layout(
        description="⏹ Autoplay is **off**. Playback stops when the queue ends."
    )

from utils.helper_function.embed_layout import build_basic_layout


def _text_line(text_mention: str | None) -> str:
    return text_mention if text_mention else "None (voice channel chats only)"


def setup_done(text_mention: str | None, category_name: str) -> object:
    also = f" or in {text_mention}" if text_mention else ""
    return build_basic_layout(
        description=(
            f"### Temp Setup Completed\n"
            f"Text channel set to : **{_text_line(text_mention)}**\n"
            f"Category restricted to : **{category_name}**\n\n"
            f"Users must be in a voice channel inside **{category_name}** for the bot to join. "
            f"Commands work in that voice channel's chat{also}, "
            f"and no prefix is needed while you're in the voice channel."
        )
    )


def setup_cleared() -> object:
    return build_basic_layout(
        description="### Temp Setup Cleared\nThe temp setup has been cleared for this server."
    )


def current_setup(text_mention: str | None, category_name: str) -> object:
    return build_basic_layout(
        description=(
            f"### Current Temp Setup\n"
            f"Text channel : **{_text_line(text_mention)}**\n"
            f"Category : **{category_name}**"
        )
    )


def no_setup() -> object:
    return build_basic_layout(description="### No Temp Setup Found\nNo temp setup configured for this server.")


def conflict_setup() -> object:
    return build_basic_layout(
        description="### Conflict\n`/setup` is already active. Clear it with `/clearsetup` before using `/temp-setup`."
    )


def conflict_temp() -> object:
    return build_basic_layout(
        description="### Conflict\n`/temp-setup` is already active. Clear it with `/clear-tempsetup` before using `/setup`."
    )


def wrong_channel(channel_mention: str) -> object:
    return build_basic_layout(
        description=f"### Wrong Channel\nPlease use {channel_mention} to run bot commands."
    )


def wrong_temp_channel(category_name: str, text_mention: str | None) -> object:
    where = f"a voice channel chat inside **{category_name}**"
    if text_mention:
        where += f" or {text_mention}"
    return build_basic_layout(
        description=f"### Wrong Channel\nPlease run bot commands in {where}."
    )


def wrong_category(category_name: str) -> object:
    return build_basic_layout(
        description=f"### Wrong Voice Channel\nYou must be in a voice channel inside the **{category_name}** category."
    )

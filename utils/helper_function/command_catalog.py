"""
Command catalogue
=================
The one place that says which category each command belongs to. /help and
/adminhelp are both built from it, so add new commands here.

Each command is (name, arguments, description, who, example), where who is
"all", "dj" (DJ-locked by default), "admin" or "owner". Give the command's own
decorator the same description: Discord shows it in the slash menu and allows
at most 100 characters.
"""

CATEGORIES = {
    "Playback": {
        "emoji": "🎵",
        "desc": "Start music and control what is playing.",
        "commands": [
            ('play', '<song or link>', 'Play a song, playlist or album by name or link. Adds it to the queue if music is playing.', 'all', 'play believer'),
            ('search', '<song>', 'Search every enabled source and pick from up to 20 results.', 'all', 'search daft punk'),
            ('dedicate', '<user> <song>', 'Play a song for someone and post a dedication card that mentions them.', 'dj', 'dedicate @alex perfect'),
            ('pause', '', 'Pause the current song. Use resume to continue.', 'all', 'pause'),
            ('resume', '', 'Continue a paused song from where it stopped.', 'all', 'resume'),
            ('skip', '', 'Skip the current song. With more than 3 listeners, anyone who is not a DJ starts a vote.', 'all', 'skip'),
            ('previous', '', 'Go back and play the previous song again.', 'all', 'previous'),
            ('seek', '<time>', 'Jump to a point in the current song, in seconds or as minutes:seconds.', 'all', 'seek 1:30'),
            ('replay', '', 'Start the current song again from the beginning.', 'all', 'replay'),
            ('volume', '<1-100>', 'Set the playback volume for everyone, from 1 to 100.', 'all', 'volume 60'),
            ('autoplay', '', 'Turn autoplay on or off. When on, similar songs keep playing after the queue ends.', 'all', 'autoplay'),
            ('nowplaying', '', 'Show an image card with the current song, its progress and who requested it.', 'all', 'nowplaying'),
            ('lyrics', '', 'Find and show the lyrics of the current song.', 'all', 'lyrics'),
            ('join', '', 'Bring the bot into your voice channel without playing anything.', 'all', 'join'),
            ('stop', '', 'Stop the music, reset the player and volume, and leave the voice channel.', 'all', 'stop'),
            ('disconnect', '', 'Make the bot leave the voice channel and end the session.', 'all', 'disconnect'),
        ],
    },
    "Queue": {
        "emoji": "📜",
        "desc": "Arrange what plays next.",
        "commands": [
            ('queue', '', 'List the upcoming songs, 10 per page, including ones still loading.', 'all', 'queue'),
            ('shuffle', '', 'Put the upcoming songs in a random order, including ones still loading.', 'dj', 'shuffle'),
            ('move', '<from> <to>', 'Move a song in the queue from one position to another.', 'dj', 'move 5 1'),
            ('remove', '<position>', 'Remove one song from the queue by its position.', 'all', 'remove 3'),
            ('clearqueue', '', 'Remove every upcoming song and stop loading more. The current song keeps playing.', 'all', 'clearqueue'),
            ('loop', '', 'Switch loop mode each time you use it: current song, whole queue, then off.', 'all', 'loop'),
            ('loopqueue', '', 'Turn repeating the whole queue on or off.', 'all', 'loopqueue'),
            ('history', '', 'Show the last 10 songs played in this session.', 'all', 'history'),
        ],
    },
    "Filters": {
        "emoji": "🎛️",
        "desc": "Change how the music sounds.",
        "commands": [
            ('bassboost', '', 'Turn stronger bass on or off.', 'dj', 'bassboost'),
            ('nightcore', '', 'Turn nightcore on or off: faster and higher pitched.', 'dj', 'nightcore'),
            ('vaporwave', '', 'Turn vaporwave on or off: slower and lower pitched.', 'dj', 'vaporwave'),
            ('karaoke', '', 'Turn karaoke on or off: lowers the vocals so you can sing along.', 'dj', 'karaoke'),
            ('8d', '', 'Turn 8D audio on or off: the sound moves around you. Best with headphones.', 'dj', '8d'),
            ('chipmunk', '', 'Turn the chipmunk effect on or off: very high pitched voices.', 'dj', 'chipmunk'),
            ('deepvoice', '', 'Turn the deep voice effect on or off: much lower pitched voices.', 'dj', 'deepvoice'),
            ('reset', '', 'Turn off all audio filters and return to normal sound.', 'dj', 'reset'),
        ],
    },
    "Library": {
        "emoji": "⭐",
        "desc": "Your playlists, favorites and search source.",
        "commands": [
            ('playlist', '[number]', 'Create, open, play and edit your saved playlists, or import one from a link.', 'all', 'playlist 1'),
            ('favorite', '', 'Show your favorite songs, with a button to play them all.', 'all', 'favorite'),
            ('savefav', '', 'Save the current song, or every song in the queue, to your favorites.', 'all', 'savefav'),
            ('engine', '', 'Choose which source your searches use, such as YouTube or Spotify, or Auto.', 'dj', 'engine'),
        ],
    },
    "Stats & Help": {
        "emoji": "📊",
        "desc": "Profiles, rankings and bot information.",
        "commands": [
            ('profile', '[user]', 'Show a profile card with songs played, listening time, badges and ranks.', 'all', 'profile @alex'),
            ('leaderboard', '', 'Show the 10 members who have played the most songs in this server.', 'all', 'leaderboard'),
            ('help', '[command]', 'Browse commands by category, or see the details of one command.', 'all', 'help play'),
            ('stats', '', 'Show uptime, server and user counts, CPU and memory use, and total songs played.', 'all', 'stats'),
            ('ping', '', 'Show how quickly the bot responds and its connection delay to Discord.', 'all', 'ping'),
            ('adminhelp', '', 'Browse the admin and bot owner commands and the permission each one needs.', 'all', 'adminhelp'),
        ],
    },
    "DJ & Session": {
        "emoji": "🎧",
        "desc": "Decide who can control the music.",
        "commands": [
            ('session', '', 'Open a panel to lock the music to yourself, unlock it, or choose who can use it.', 'dj', 'session'),
            ('sessionadd', '<user>', 'Let someone use music commands in the session you locked.', 'dj', 'sessionadd @alex'),
            ('sessionremove', '<user>', 'Stop someone you added from using your locked session.', 'dj', 'sessionremove @alex'),
            ('djset', '[role]', 'Choose the DJ role, or show the current one if you leave the role out.', 'admin', 'djset @DJ'),
            ('djclear', '', 'Remove the DJ role, so DJ commands are open to everyone.', 'admin', 'djclear'),
            ('djlock', '<command>', 'Make a command usable only by members with the DJ role.', 'admin', 'djlock skip'),
            ('djunlock', '<command>', 'Open a DJ command to everyone.', 'admin', 'djunlock shuffle'),
            ('djlockstatus', '', 'Show which commands need the DJ role in this server.', 'all', 'djlockstatus'),
        ],
    },
    "Server Setup": {
        "emoji": "⚙️",
        "desc": "Bind the bot to channels and adjust server settings.",
        "commands": [
            ('setup', '<text channel> <voice channel>', 'Limit the bot to one text channel and one voice channel. Cannot be used with temp-setup.', 'admin', 'setup #music Lounge'),
            ('getsetup', '', 'Show the text and voice channels chosen with setup.', 'admin', 'getsetup'),
            ('clearsetup', '', 'Remove the setup channels.', 'admin', 'clearsetup'),
            ('temp-setup', '<category> [text channel]', 'Limit the bot to the voice channels in one category. Cannot be used with setup.', 'admin', 'temp-setup "Voice Rooms"'),
            ('get-tempsetup', '', 'Show the category and text channel chosen with temp-setup.', 'admin', 'get-tempsetup'),
            ('clear-tempsetup', '', 'Remove the temp-setup category.', 'admin', 'clear-tempsetup'),
            ('setprefix', '[prefix | reset]', 'Show the command prefix, or change it (admins only). Use reset for the default.', 'all', 'setprefix !'),
            ('button', '', 'Show or hide the control buttons on the player card.', 'admin', 'button'),
            ('fix', '', 'Disconnect a stuck bot from voice so you can start the music again.', 'all', 'fix'),
        ],
    },
    "Bot Owner": {
        "emoji": "👑",
        "desc": "Maintenance tools for whoever hosts the bot.",
        "commands": [
            ('blacklist', '<user>', 'Stop a user from using the bot in every server.', 'owner', 'blacklist @alex'),
            ('unblacklist', '<user>', 'Let a blacklisted user use the bot again.', 'owner', 'unblacklist @alex'),
            ('lock', '<command> [reason]', 'Turn a command off for everyone except bot owners, with an optional reason.', 'owner', 'lock play fixing search'),
            ('unlock', '<command>', 'Turn a locked command back on.', 'owner', 'unlock play'),
            ('locked', '', 'List the commands that are turned off, with the reasons given.', 'owner', 'locked'),
            ('node', '', 'Show Lavalink server health: status, uptime, players, memory and CPU. Hides login details.', 'owner', 'node'),
            ('realnode', '', 'Like node, but also shows the Lavalink address and password. Use it in a private channel.', 'owner', 'realnode'),
            ('cache stats', '', 'Show how many searches and songs are cached. Works with the prefix only.', 'owner', 'cache stats'),
            ('cache export', '', 'Save the search cache to a text file and send it here. Works with the prefix only.', 'owner', 'cache export'),
            ('cache cacheclear', '', 'Forget all cached searches so songs are looked up fresh. Works with the prefix only.', 'owner', 'cache cacheclear'),
            ('engine-control', '', 'Choose which music sources are on or off for every server.', 'owner', 'engine-control'),
            ('forcefix', '', 'Disconnect the bot from voice in every server. Stops all music and asks you to confirm.', 'owner', 'forcefix'),
            ('debugbot', '', 'Turn detailed player logs in the bot console on or off.', 'owner', 'debugbot'),
            ('backup', '', 'Send you a DM with the .env file, emojis and database. Contains secrets, so keep it safe.', 'owner', 'backup'),
        ],
    },
}


def find_command(name: str) -> "tuple | None":
    """Return (category, entry) for a command, or None if it is not listed."""
    for category, data in CATEGORIES.items():
        for entry in data["commands"]:
            if entry[0] == name:
                return category, entry
    return None

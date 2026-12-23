<div align="center">

<img src="docs/readme/banner.svg" alt="Mewzik — multi-bot Discord music system" width="100%">

**One codebase, any number of Discord music bots** — each with its own token, config, database and emoji set,
with automatic sharding and clustering.

**[🌐 Website](https://mewzik.revvlabs.in/)** · **[🚀 Hosting guide](https://mewzik.revvlabs.in/host.html)** · **[🎮 Commands](https://mewzik.revvlabs.in/commands.html)**

![Python](https://img.shields.io/badge/python-3.12%2B-3776AB?logo=python&logoColor=white)
![discord.py](https://img.shields.io/badge/discord.py-2.x-5865F2?logo=discord&logoColor=white)
![Lavalink](https://img.shields.io/badge/Lavalink-v4-FB7299)
[![voltricx](https://img.shields.io/pypi/v/voltricx?label=voltricx&color=FFB84D&logo=pypi&logoColor=white)](https://pypi.org/project/voltricx/)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-per--bot-4169E1?logo=postgresql&logoColor=white)

</div>

<img src="docs/readme/divider.svg" alt="" width="100%">

## 📑 Contents

- [✨ Features](#-features)
- [🖼️ What it looks like](#️-what-it-looks-like)
- [⚡ Powered by voltricx](#-powered-by-voltricx)
- [🎮 Commands](#-commands)
- [📦 Requirements](#-requirements)
- [🚀 Quick Start](#-quick-start)
- [🤖 Running Multiple Bots](#-running-multiple-bots)
- [🏗️ Architecture](#️-architecture)
- [🗂️ Project Layout](#️-project-layout)
- [🔐 Security Notes](#-security-notes)
- [📄 License](#-license)

<img src="docs/readme/divider.svg" alt="" width="100%">

## ✨ Features

| | |
|---|---|
| 🎧 **Every major source** | YouTube, YouTube Music, Spotify, Deezer, Apple Music, JioSaavn, SoundCloud and more, through Lavalink + LavaSrc. Links and plain searches both work. |
| 🔁 **Smart autoplay** | When the queue runs out, keeps playing songs *similar* to what you've been hearing (Deezer / Spotify recommendations and YouTube mixes). `/autoplay` and the player's settings toggle do the same thing. |
| 🃏 **Live player card** | Now-playing card with controls, queue count, a **Next → song** button that opens a paged up-next list, and a session-lock footer. Sent once the next song is known, then edited only when something visible changes. |
| 📚 **Big playlists, fast** | Saved playlists, favorites and Spotify links start instantly and load the rest in the background (queue holds up to **200** songs). `shuffle` also shuffles songs that haven't loaded yet. |
| 🔐 **Session control** | Lock the music to yourself, then add or remove several people at once from the session panel. Unlocks automatically when the owner leaves. |
| 🎚️ **DJ controls** | DJ role, per-command DJ locks, and 3-second button cooldowns (shared per server for playback buttons) to stop spam. |
| 🖼️ **Image cards** | Rounded, modern **profile** and **now-playing** cards. Colours are picked from the avatar or cover art. |
| 🏆 **Ranks & stats** | Song badges by plays, **listener ranks** by listening hours, global and per-server rank, top sources with icons. |
| ⚙️ **Per-server setup** | Exact channel binding (`/setup`, 24/7) or category binding (`/temp-setup`, text channel optional), plus a per-server **prefix**. |
| 💬 **No-prefix mode** | In the setup channel / voice-chat, just type `skip` or `play believer`. Ordinary chat like "stop talking" is ignored. |
| 🛡️ **Safe joins** | Checks voice permissions, user limits and that the bot can post in the channel *before* joining. |
| 📈 **Scales itself** | Automatic shard/cluster topology (1 shard / 1200 guilds, 3 shards / cluster — tunable). |

<img src="docs/readme/divider.svg" alt="" width="100%">

## 🖼️ What it looks like

<h3 align="center">🎛️ Player card</h3>
<p align="center"><img src="docs/readme/player.svg" alt="Player card with controls, queue count, up-next button and session footer" width="640"><br><sub>Controls · live queue count · <b>Next →</b> up-next list · session-lock footer</sub></p>

<h3 align="center">👤 Profile card</h3>
<p align="center"><img src="docs/readme/profile-card.png" alt="Profile card" width="720"><br><sub>Song badge &amp; listener rank · global vs this-server stats · top sources · next titles</sub></p>

<h3 align="center">🎶 Now playing card</h3>
<p align="center"><img src="docs/readme/now-playing-card.png" alt="Now playing card" width="720"><br><sub>Blurred cover backdrop · progress · requester</sub></p>

<p align="center"><sub><i>Real renders from the bot's card code with sample data — the accent colour is taken from each avatar / cover.</i></sub></p>

<img src="docs/readme/divider.svg" alt="" width="100%">

## ⚡ Powered by voltricx

<div align="center">
<a href="https://github.com/RevvLabs/voltricx"><img src="docs/readme/voltricx.svg" alt="Powered by voltricx — next-gen Lavalink wrapper for discord.py" width="100%"></a>
</div>

Mewzik talks to Lavalink through **[voltricx](https://github.com/RevvLabs/voltricx)**, RevvLabs' Lavalink wrapper for discord.py. It does the heavy lifting behind the bot:

| | |
|---|---|
| ⚡ **HyperCache** | Two-tier (LRU + LFU) search cache: repeat searches and playlist loads come back instantly. |
| 🔁 **Smart AutoPlay** | Similar-song recommendations from Deezer, Spotify and YouTube mixes, buffered ahead of time. |
| 🛟 **Node failover** | Silent reconnects and automatic node shifting keep music playing if a Lavalink node drops. |
| ⚖️ **Load balancing** | Penalty-based node selection across multiple Lavalink nodes. |
| 🎛️ **Filters & DAVE** | Full Lavalink v4 filter support and Discord's DAVE end-to-end voice encryption. |

📖 Docs: **[voltricx.revvlabs.in](https://voltricx.revvlabs.in)** · 📦 `pip install voltricx`

<img src="docs/readme/divider.svg" alt="" width="100%">

## 🎮 Commands

Search them all, with examples, on the [commands page](https://mewzik.revvlabs.in/commands.html).

All commands work with the server's **prefix** (default from `PREFIX` in `.env`, change it per server with `setprefix`), and as **slash commands** unless marked otherwise. Aliases in brackets.

**DJ** commands need the DJ role only once a server sets one with `djset`.

<details open>
<summary><b>🎵 Playback</b></summary>

Start music and control what is playing.

| Command | Who | What it does |
|---|---|---|
| `play <song or link>` (`p`) | Everyone | Play a song, playlist or album by name or link. Adds it to the queue if music is playing. |
| `search <song>` (`s`) | Everyone | Search every enabled source and pick from up to 20 results. |
| `dedicate <user> <song>` (`d`) | DJ | Play a song for someone and post a dedication card that mentions them. |
| `pause` (`ps`) | Everyone | Pause the current song. Use resume to continue. |
| `resume` (`res`) | Everyone | Continue a paused song from where it stopped. |
| `skip` (`n`, `next`) | Everyone | Skip the current song. With more than 3 listeners, anyone who is not a DJ starts a vote. |
| `previous` (`prev`) | Everyone | Go back and play the previous song again. |
| `seek <time>` (`sk`) | Everyone | Jump to a point in the current song, in seconds or as minutes:seconds. |
| `replay` (`rp`) | Everyone | Start the current song again from the beginning. |
| `volume <1-100>` (`v`, `vol`) | Everyone | Set the playback volume for everyone, from 1 to 100. |
| `autoplay` (`ap`, `auto`) | Everyone | Turn autoplay on or off. When on, similar songs keep playing after the queue ends. |
| `nowplaying` (`np`, `info`) | Everyone | Show an image card with the current song, its progress and who requested it. |
| `lyrics` (`ly`, `lyric`) | Everyone | Find and show the lyrics of the current song. |
| `join` (`j`) | Everyone | Bring the bot into your voice channel without playing anything. |
| `stop` (`st`) | Everyone | Stop the music, reset the player and volume, and leave the voice channel. |
| `disconnect` (`dc`) | Everyone | Make the bot leave the voice channel and end the session. |

</details>

<details>
<summary><b>📜 Queue</b></summary>

Arrange what plays next.

| Command | Who | What it does |
|---|---|---|
| `queue` (`q`) | Everyone | List the upcoming songs, 10 per page, including ones still loading. |
| `shuffle` (`sh`) | DJ | Put the upcoming songs in a random order, including ones still loading. |
| `move <from> <to>` (`mv`) | DJ | Move a song in the queue from one position to another. |
| `remove <position>` (`rm`) | Everyone | Remove one song from the queue by its position. |
| `clearqueue` (`cq`, `clear`) | Everyone | Remove every upcoming song and stop loading more. The current song keeps playing. |
| `loop` (`lp`) | Everyone | Switch loop mode each time you use it: current song, whole queue, then off. |
| `loopqueue` (`lq`, `qloop`) | Everyone | Turn repeating the whole queue on or off. |
| `history` (`hist`, `recent`) | Everyone | Show the last 10 songs played in this session. |

</details>

<details>
<summary><b>🎛️ Filters</b></summary>

Change how the music sounds.

| Command | Who | What it does |
|---|---|---|
| `bassboost` | DJ | Turn stronger bass on or off. |
| `nightcore` | DJ | Turn nightcore on or off: faster and higher pitched. |
| `vaporwave` | DJ | Turn vaporwave on or off: slower and lower pitched. |
| `karaoke` | DJ | Turn karaoke on or off: lowers the vocals so you can sing along. |
| `8d` | DJ | Turn 8D audio on or off: the sound moves around you. Best with headphones. |
| `chipmunk` | DJ | Turn the chipmunk effect on or off: very high pitched voices. |
| `deepvoice` | DJ | Turn the deep voice effect on or off: much lower pitched voices. |
| `reset` | DJ | Turn off all audio filters and return to normal sound. |

</details>

<details>
<summary><b>⭐ Library</b></summary>

Your playlists, favorites and search source.

| Command | Who | What it does |
|---|---|---|
| `playlist [number]` (`pl`) | Everyone | Create, open, play and edit your saved playlists, or import one from a link. |
| `favorite` (`fav`, `f`, `favorites`) | Everyone | Show your favorite songs, with a button to play them all. |
| `savefav` (`sf`, `like`, `save`, `addfav`, `af`, `add`) | Everyone | Save the current song, or every song in the queue, to your favorites. |
| `engine` (`eng`) | DJ | Choose which source your searches use, such as YouTube or Spotify, or Auto. |

</details>

<details>
<summary><b>📊 Stats & Help</b></summary>

Profiles, rankings and bot information.

| Command | Who | What it does |
|---|---|---|
| `profile [user]` (`pf`, `prof`) | Everyone | Show a profile card with songs played, listening time, badges and ranks. |
| `leaderboard` (`lb`, `l`) | Everyone | Show the 10 members who have played the most songs in this server. |
| `help [command]` (`h`, `cmds`) | Everyone | Browse commands by category, or see the details of one command. |
| `stats` (`sts`) | Everyone | Show uptime, server and user counts, CPU and memory use, and total songs played. |
| `ping` (`pg`, `latency`) | Everyone | Show how quickly the bot responds and its connection delay to Discord. |
| `adminhelp` (`ahelp`, `adminh`) | Everyone | Browse the admin and bot owner commands and the permission each one needs. |

</details>

<details>
<summary><b>🎧 DJ & Session</b></summary>

Decide who can control the music.

| Command | Who | What it does |
|---|---|---|
| `session` (`sess`) | DJ | Open a panel to lock the music to yourself, unlock it, or choose who can use it. |
| `sessionadd <user>` (`sadd`) | DJ | Let someone use music commands in the session you locked. |
| `sessionremove <user>` (`sremove`, `srem`) | DJ | Stop someone you added from using your locked session. |
| `djset [role]` (`setdj`) | Admin | Choose the DJ role, or show the current one if you leave the role out. |
| `djclear` (`cleardj`) | Admin | Remove the DJ role, so DJ commands are open to everyone. |
| `djlock <command>` (`lockdj`) | Admin | Make a command usable only by members with the DJ role. |
| `djunlock <command>` (`unlockdj`) | Admin | Open a DJ command to everyone. |
| `djlockstatus` (`djstatus`, `lockstatus`) | Everyone | Show which commands need the DJ role in this server. |

</details>

<details>
<summary><b>⚙️ Server Setup</b></summary>

Bind the bot to channels and adjust server settings.

| Command | Who | What it does |
|---|---|---|
| `setup <text channel> <voice channel>` (`chset`, `setchannel`) | Admin | Limit the bot to one text channel and one voice channel. Cannot be used with temp-setup. |
| `getsetup` (`gsetup`, `showsetup`) | Admin | Show the text and voice channels chosen with setup. |
| `clearsetup` (`csetup`, `resetsetup`) | Admin | Remove the setup channels. |
| `temp-setup <category> [text channel]` (`ts`, `tempsetup`) | Admin | Limit the bot to the voice channels in one category. Cannot be used with setup. |
| `get-tempsetup` (`gts`, `gettempsetup`) | Admin | Show the category and text channel chosen with temp-setup. |
| `clear-tempsetup` (`cts`, `cleartempsetup`) | Admin | Remove the temp-setup category. |
| `setprefix [prefix \| reset]` (`prefix`) | Everyone | Show the command prefix, or change it (admins only). Use reset for the default. |
| `button` (`btn`) | Admin | Show or hide the control buttons on the player card. |
| `fix` (`fx`) | Everyone | Disconnect a stuck bot from voice so you can start the music again. |

</details>

<details>
<summary><b>👑 Bot Owner</b></summary>

Maintenance tools for whoever hosts the bot.

| Command | Who | What it does |
|---|---|---|
| `blacklist <user>` (`bl`) | Owner | Stop a user from using the bot in every server. |
| `unblacklist <user>` (`ub`) | Owner | Let a blacklisted user use the bot again. |
| `lock <command> [reason]` (`mlock`, `maintlock`) | Owner | Turn a command off for everyone except bot owners, with an optional reason. |
| `unlock <command>` (`munlock`, `maintunlock`) | Owner | Turn a locked command back on. |
| `locked` (`mlocked`, `locks`) | Owner | List the commands that are turned off, with the reasons given. |
| `node` (`nodes`, `nd`) | Owner | Show Lavalink server health: status, uptime, players, memory and CPU. Hides login details. |
| `realnode` (`rn`, `rnode`) | Owner | Like node, but also shows the Lavalink address and password. Use it in a private channel. |
| `cache stats` (`cache s`, `hc s`) | Owner | Show how many searches and songs are cached. Works with the prefix only. |
| `cache export` (`cache exp`, `hc exp`) | Owner | Save the search cache to a text file and send it here. Works with the prefix only. |
| `cache cacheclear` (`cache clear`, `cache cc`, `hc cc`) | Owner | Forget all cached searches so songs are looked up fresh. Works with the prefix only. |
| `engine-control` (`ec`) | Owner | Choose which music sources are on or off for every server. |
| `forcefix` (`ff`) | Owner | Disconnect the bot from voice in every server. Stops all music and asks you to confirm. |
| `debugbot` (`debug`, `dbg`) | Owner | Turn detailed player logs in the bot console on or off. |
| `backup` (`bk`, `bkp`) | Owner | Send you a DM with the .env file, emojis and database. Contains secrets, so keep it safe. |

</details>

<img src="docs/readme/divider.svg" alt="" width="100%">

## 📦 Requirements

| Requirement | Version / Notes |
|---|---|
| 🐍 **Python** | **3.12+** (required by voltricx) |
| 🐘 **PostgreSQL** | Any recent version — **one database per bot** |
| ☕ **Java** | 17+ (to run the Lavalink server) |
| 🎶 **Lavalink** | v4 with LavaSrc + YouTube plugin — template in `application.yml.example` |
| 🔌 **voltricx** | ≥ 1.0.2 — installed by `requirements.txt` ([PyPI](https://pypi.org/project/voltricx/)) |

<img src="docs/readme/divider.svg" alt="" width="100%">

## 🚀 Quick Start

> **New to hosting a bot?** Follow the [step-by-step hosting guide](https://mewzik.revvlabs.in/host.html). It has the full settings files ready to copy, and fills in the name, prefix and colour you pick on the [home page](https://mewzik.revvlabs.in/).

### 1️⃣ Download the code and install dependencies

```bash
git clone https://github.com/RevvLabs/Discord-Music-Bot.git
cd Discord-Music-Bot
pip install -r requirements.txt
```

### 2️⃣ Set up PostgreSQL

```sql
CREATE DATABASE mybot;
```

> Tables are created automatically on first run — no migrations needed.

### 3️⃣ Set up Lavalink

1. Download **Lavalink v4** from [lavalink-devs/Lavalink releases](https://github.com/lavalink-devs/Lavalink/releases).
2. Copy `application.yml.example` → `application.yml` next to the Lavalink jar and fill in the `YOUR_*` placeholders (Spotify keys, Deezer ARL, etc. — each has a comment explaining where to get it).
3. Run it:
   ```bash
   java -jar Lavalink.jar
   ```

> The bot connects using `NODE_1_URI` / `NODE_1_PASSWORD` from its `.env` — these must match `server.port` and `lavalink.server.password` in `application.yml`.
> Smart autoplay uses Deezer (`dzrec:`) and Spotify (`sprec:`) recommendations, so fill in the Deezer ARL and Spotify keys for the best results.

### 4️⃣ Configure your bot

```bash
cp bots/bot1/.env.example bots/bot1/.env
```

Every variable is documented with comments in the template. The essentials:
`TOKEN` · `DATABASE_URL` · `NODE_1_URI` · `NODE_1_PASSWORD` · `BOT_OWNER_IDS` · `PREFIX`

Set `PLAYLIST_MAX_SONGS=400` in the bot's `.env` to allow up to 400 songs in each saved playlist (default: 200).

> Also set your emoji IDs in `bots/bot1/emojis.py` (source icons, player buttons, optional `UP_NEXT`) — see [bots/README.md](bots/README.md) for the full walkthrough (Developer Portal intents, invite link, obtaining emoji codes).

### 5️⃣ Run

```bash
python launcher.py              # start every bot in bots/
python launcher.py --bot=bot1   # start one bot
```

> Sharding and clustering are automatic. Tune with `GUILDS_PER_SHARD` / `SHARDS_PER_CLUSTER` in the bot's `.env` (defaults: 1200 / 3).

<img src="docs/readme/divider.svg" alt="" width="100%">

## 🤖 Running Multiple Bots

Each subfolder of `bots/` containing a `.env` becomes its own bot — separate token, config, database and emojis, all running the same code.

📖 **Full guide:** [bots/README.md](bots/README.md)

<img src="docs/readme/divider.svg" alt="" width="100%">

## 🏗️ Architecture

<div align="center">
<img src="docs/readme/architecture.svg" alt="launcher.py spawns one process per bot; each bot splits into clusters of shards that talk to Lavalink and its own PostgreSQL database" width="100%">
</div>

<img src="docs/readme/divider.svg" alt="" width="100%">

## 🗂️ Project Layout

```
launcher.py              entry point — multi-bot spawner → cluster launcher → shard workers
bots/<name>/             per-bot config: .env + emojis.py
cogs/commands/           user commands (auto-discovered)
cogs/owner_commands/     owner-only commands
cogs/events/             player events, player card, auto-join, auto-stop, errors
database/                table schemas (created automatically at startup)
utils/                   cache manager, player class, card renderer, embed designs, helpers
docs/readme/             README images (animated SVGs + sample cards)
json_Data/               runtime data shared across bots (maintenance state)
application.yml.example  Lavalink server config template
```

<img src="docs/readme/divider.svg" alt="" width="100%">

## 🔐 Security Notes

- ❌ **Never commit** `.env` or `application.yml` — both are gitignored; ship the `.example` templates instead.
- 🔑 `BOT_OWNER_IDS` grants access to owner commands **and jishaku** (code execution on the host) — keep it to yourself.

<img src="docs/readme/divider.svg" alt="" width="100%">

## 📄 License

Code is released under the [MIT License](LICENSE). The fonts in `fonts/` are third-party and remain under their own licenses.

Contributions are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md), the [Code of Conduct](CODE_OF_CONDUCT.md) and the [Security Policy](SECURITY.md).

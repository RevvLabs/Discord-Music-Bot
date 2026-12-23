<div align="center">

<img src="docs/readme/banner.svg" alt="Mewzik — multi-bot Discord music system" width="100%">

**One codebase, any number of Discord music bots** — each with its own token, config, database and emoji set,
with automatic sharding and clustering.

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

All commands work as **slash commands** and with the server's **prefix** (default from `PREFIX` in `.env`, change it per server with `setprefix`). Aliases in brackets.

<details open>
<summary><b>🎵 Playback</b></summary>

| Command | What it does |
|---|---|
| `play <song or link>` (`p`) | Play a song, playlist or album from any source |
| `search <song>` (`s`) | Pick from up to 20 results across sources |
| `pause` (`ps`) · `resume` (`res`) | Pause / resume |
| `skip` (`n`, `next`) · `previous` (`prev`) | Next song / go back one song |
| `seek <90 \| 1:30>` (`sk`) | Jump to a time (seconds or m:ss) |
| `replay` (`rp`) | Restart the current song |
| `volume <1-100>` (`v`, `vol`) | Set the volume |
| `nowplaying` (`np`, `info`) | Now-playing image card |
| `lyrics` (`ly`) | Lyrics for the current song |
| `autoplay` (`ap`) | Toggle similar-song autoplay |
| `join` (`j`) · `stop` (`st`) · `disconnect` (`dc`) | Join / stop / leave |

</details>

<details>
<summary><b>📜 Queue</b></summary>

| Command | What it does |
|---|---|
| `queue` (`q`) | Paged queue, including songs still loading |
| `shuffle` (`sh`) | Shuffle queued *and* still-loading songs |
| `move <from> <to>` (`mv`) · `remove <pos>` (`rm`) | Reorder / remove |
| `clearqueue` (`cq`) | Clear the queue and stop background loading |
| `loop` (`lp`) · `loopqueue` (`lq`) | Loop the song / the queue |
| `history` (`hist`) | Songs played this session |
| `dedicate <user> <song>` (`d`) | Play a song for someone |

</details>

<details>
<summary><b>🎛️ Filters</b></summary>

`bassboost` · `nightcore` · `vaporwave` · `karaoke` · `8d` · `chipmunk` · `deepvoice` · `reset` — full names only.

</details>

<details>
<summary><b>⭐ Personal</b></summary>

| Command | What it does |
|---|---|
| `favorite` (`fav`) · `savefav` (`sf`) | Play / save favorites |
| `playlist` (`pl`) | Saved playlists (up to `PLAYLIST_MAX_SONGS` songs; default 200, import from links) |
| `profile [user]` (`pf`) | Profile card — badges, listener rank, global & server stats |
| `leaderboard` (`lb`) | Server leaderboard |
| `engine` (`eng`) | Choose your default search source |

</details>

<details>
<summary><b>🎚️ DJ & session</b></summary>

| Command | What it does |
|---|---|
| `session` (`sess`) | Session panel: lock / unlock, add or remove members with dropdowns |
| `sessionadd <user>` (`sadd`) · `sessionremove <user>` (`srem`) | Same, as commands |
| `djset <role>` · `djclear` | Set / clear the DJ role |
| `djlock <cmd>` · `djunlock <cmd>` · `djlockstatus` | Restrict single commands to DJs |

</details>

<details>
<summary><b>⚙️ Server setup</b> (admins)</summary>

| Command | What it does |
|---|---|
| `setup <text> <voice>` · `getsetup` · `clearsetup` | Bind the bot to one channel pair (24/7, no-prefix) |
| `temp-setup <category> [text]` (`ts`) · `get-tempsetup` · `clear-tempsetup` | Bind to a voice category; voice chats work, text channel optional |
| `setprefix [prefix \| reset]` (`prefix`) | Show or change the server prefix |
| `fix` (`fx`) | Repair the voice connection |
| `help` (`h`) · `adminhelp` (`ahelp`) · `ping` · `stats` | Info |

</details>

<details>
<summary><b>🔧 Owner only</b></summary>

`blacklist` · `unblacklist` · `lock` / `unlock` / `locked` (maintenance) · `node` · `realnode` · `cache` · `engine-control` · `forcefix` · `debugbot` · `visualiser` · `backup`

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

### 1️⃣ Install dependencies

```bash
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

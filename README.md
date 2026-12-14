# CS2 FACEIT Stats Bot

A Telegram bot for exploring Counter-Strike 2 player statistics and recent match history using the FACEIT Data API. It provides an interactive Ukrainian-language interface and lets users save favorite players for quick access.

## Features

- Search for FACEIT players by nickname and view their profile, skill level and ELO.
- Analyze the last 10, 20 or 30 available matches.
- View aggregated win rate, K/D, KDA, headshot percentage and average damage per round (ADR), along with additional in-game performance metrics.
- Browse individual match results, maps, scores and player statistics using inline navigation.
- Save and remove up to 10 favorite players per Telegram user, with persistent SQLite storage.
- Fetch individual match statistics concurrently using `asyncio` and `aiohttp`.

## Tech stack

| Technology | Purpose |
| --- | --- |
| Python | Application logic |
| aiogram 3 | Telegram bot, inline keyboards and FSM |
| aiohttp / asyncio | Asynchronous HTTP requests and concurrency |
| FACEIT Data API v4 | Player profiles and match statistics |
| SQLite (`sqlite3`) | Persistent favorites |
| python-dotenv | Environment-based configuration |

## Project structure

```text
cs2Fstatsbot/
├── bot.py            # Telegram handlers, menus and polling entry point
├── api.py            # FACEIT API requests and statistics aggregation
├── database.py       # SQLite initialization and favorites operations
├── config.py         # Environment variable loading
├── requirements.txt # Python dependencies
└── .gitignore
```

## Getting started

### 1. Clone the repository

```bash
git clone https://github.com/Moon11ght/cs2Fstatsbot.git
cd cs2Fstatsbot
```

You need access to this repository, Python 3.10 or newer (recommended), and an internet connection.

### 2. Install dependencies

```bash
python -m venv .venv
```

Activate the virtual environment:

- Windows PowerShell: `.\.venv\Scripts\Activate.ps1`
- Linux / macOS: `source .venv/bin/activate`

```bash
python -m pip install -r requirements.txt
```

### 3. Configure credentials

Create a `.env` file in the project root:

```dotenv
telegram_api_key=your_telegram_bot_token
faceit_api_key=your_faceit_api_key
```

Obtain a Telegram bot token through [BotFather](https://t.me/BotFather) and a FACEIT API key through the [FACEIT Developer Portal](https://developers.faceit.com/). Variable names are case-sensitive. Never commit real credentials or local user data.

### 4. Run the bot

```bash
python bot.py
```

The bot uses long polling. The SQLite file `database.db` and the favorites table are initialized automatically at startup.

## Usage

1. Send `/start` to open the main menu.
2. Select **Find player** (Знайти гравця) and enter a FACEIT nickname.
3. Choose **Stats** or **History**, then select 10, 20 or 30 matches.
4. Use the navigation buttons to browse match history, or add the player to your favorites for later access.

## How it works

```mermaid
flowchart LR
    U[Telegram user] <--> B[aiogram bot]
    B <--> A[API client and aggregation]
    A <--> F[FACEIT Data API v4]
    B <--> D[(SQLite favorites)]
```

The API module retrieves a player profile and match history, requests match details concurrently, and calculates aggregate metrics from available match records. The bot renders the results in Telegram. Conversation state is held in memory, while favorites persist across restarts.

## Notes

- Statistics depend on the availability and contents of the FACEIT API response. The number of successfully processed matches may be lower than the selected count.
- The interface is primarily in Ukrainian, with English labels for statistics.
- Keep `database.db` local because it contains user IDs and favorite player nicknames.

## Author

[Moon11ght](https://github.com/Moon11ght)

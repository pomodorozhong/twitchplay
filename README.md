# twitchplay

Let a stream's live chat play a game. twitchplay reads Twitch or YouTube live chat, paces the messages, and hands each one to a game's handler. Handlers can update the game directly or publish game signals on a small event bus for other code to act on.

Inspired by DougDoug's [TwitchPlays](https://github.com/DougDougGithub/TwitchPlays) template.

## Quick start

Needs [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run twitchplay grid --twitch <your-channel>
```

Type `up`, `down`, `left` or `right` in your stream's chat to move the frog. Press Ctrl+C to stop.

## Usage

```
twitchplay <game> (--twitch CHANNEL | --youtube-channel ID | --youtube-url URL)
           [--message-rate SECONDS] [--max-queue N] [--max-workers N]
```

| Game | What chat does |
|------|----------------|
| `grid` | Moves a 🐸 around a 4×4 terminal grid with `up`, `down`, `left`, `right` |
| `platformer` | Sends `left`, `right` and `jump` signals (aliases `a`, `d`, `space`, `up`, `w`) and prints them |

| Option | Meaning |
|--------|---------|
| `--twitch CHANNEL` | Read this Twitch channel's chat |
| `--youtube-channel ID` | Read the chat of this YouTube channel's current live stream |
| `--youtube-url URL` | Read the chat of one YouTube live stream, such as an unlisted test stream |
| `--message-rate SECONDS` | Spread each burst of chat over this many seconds (default 0.5; 0 = no pacing) |
| `--max-queue N` | Keep at most N waiting messages, dropping the oldest (default 20) |
| `--max-workers N` | Run at most N handlers at once (default 16) |

Both chat clients read anonymously: no tokens or API keys. The YouTube client uses the endpoint YouTube's own web chat uses, which isn't documented and may change.

## Use it as a library

```python
from twitchplay import ChatMessage, EventBus, GameSignal, TwitchChat, run

bus = EventBus()
bus.subscribe(lambda event: print("game got", event))


def handle(message: ChatMessage) -> None:
    if message.text.lower() == "jump":
        bus.publish(GameSignal("jump"))


run(handle, TwitchChat("your-channel"))
```

Handlers run on a thread pool, so a slow one doesn't stall the rest; guard shared game state with a lock, as [`games/grid.py`](src/twitchplay/games/grid.py) does. To add a game to the command, put a module with a `DESCRIPTION` and a `create()` that returns a handler in `src/twitchplay/games/` and register it in `games/__init__.py`.

## How it works

```mermaid
flowchart LR
  Chat[Twitch / YouTube chat] --> Client[chat client]
  Client --> Loop[run loop: pacing + thread pool]
  Loop --> Handler[game handler]
  Handler --> Game[game state]
  Handler --> Bus[EventBus]
  Bus --> Subs[subscribers]
```

## Layout

```
src/twitchplay/
├── cli.py         the twitchplay command
├── loop.py        run(): the shared chat loop
├── bus.py         EventBus, GameSignal, print_events
├── chat/          ChatMessage, TwitchChat, YouTubeChat
└── games/         grid, platformer
tests/
```

## Development

```bash
uv run pytest
```

## License

[MIT](LICENSE)

"""Command line: `twitchplay <game> --twitch <channel>` (or a YouTube source)."""

import argparse
from collections.abc import Sequence

from twitchplay.chat import ChatClient
from twitchplay.chat.twitch import TwitchChat
from twitchplay.chat.youtube import YouTubeChat
from twitchplay.games import GAMES
from twitchplay.loop import run


def build_parser() -> argparse.ArgumentParser:
    games = "\n".join(f"  {name:<12}{module.DESCRIPTION}" for name, module in GAMES.items())
    parser = argparse.ArgumentParser(
        prog="twitchplay",
        description="Let a stream's live chat play a game.",
        epilog=f"games:\n{games}",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("game", choices=sorted(GAMES), help="which game to run")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--twitch", metavar="CHANNEL", help="read this Twitch channel's chat")
    source.add_argument("--youtube-channel", metavar="ID", help="read the live chat of this YouTube channel's current stream")
    source.add_argument("--youtube-url", metavar="URL", help="read the live chat of this YouTube stream")
    parser.add_argument("--message-rate", type=float, default=0.5, metavar="SECONDS", help="spread each burst of chat over this many seconds (default: 0.5; 0 = no pacing)")
    parser.add_argument("--max-queue", type=int, default=20, metavar="N", help="keep at most N waiting messages, dropping the oldest (default: 20)")
    parser.add_argument("--max-workers", type=int, default=16, metavar="N", help="run at most N handlers at once (default: 16)")
    return parser


def chat_from_args(args: argparse.Namespace) -> ChatClient:
    if args.twitch:
        return TwitchChat(args.twitch)
    return YouTubeChat(channel_id=args.youtube_channel, stream_url=args.youtube_url)


def main(argv: Sequence[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    chat = chat_from_args(args)
    handle = GAMES[args.game].create()
    run(handle, chat, message_rate=args.message_rate, max_queue=args.max_queue, max_workers=args.max_workers)

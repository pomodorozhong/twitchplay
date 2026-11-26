import pytest

from twitchplay.chat.twitch import TwitchChat
from twitchplay.chat.youtube import YouTubeChat
from twitchplay.cli import build_parser, chat_from_args


def test_twitch_source():
    args = build_parser().parse_args(["grid", "--twitch", "Someone"])
    chat = chat_from_args(args)
    assert isinstance(chat, TwitchChat) and chat.channel == "someone"


def test_youtube_source():
    args = build_parser().parse_args(["platformer", "--youtube-url", "https://www.youtube.com/watch?v=abc"])
    assert isinstance(chat_from_args(args), YouTubeChat)


def test_needs_exactly_one_source():
    with pytest.raises(SystemExit):
        build_parser().parse_args(["grid"])
    with pytest.raises(SystemExit):
        build_parser().parse_args(["grid", "--twitch", "a", "--youtube-channel", "b"])

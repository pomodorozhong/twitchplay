import pytest

from twitchplay.chat import ChatMessage
from twitchplay.chat.youtube import YouTubeChatError, _continuation, extract_json_after, parse_chat_actions


def test_extract_json_after_reads_nested_object():
    page = 'var ytInitialData = {"a": {"b": "};"}};</script>'
    assert extract_json_after(page, "ytInitialData") == {"a": {"b": "};"}}


def test_extract_json_after_missing_marker():
    with pytest.raises(YouTubeChatError):
        extract_json_after("<html></html>", "ytInitialData")


def test_continuation_reads_token_and_timeout():
    continuations = [{"timedContinuationData": {"continuation": "abc", "timeoutMs": 2500}}]
    assert _continuation(continuations) == ("abc", 2.5)


def test_parse_chat_actions_joins_text_and_emoji_and_skips_other_items():
    actions = [
        {
            "addChatItemAction": {
                "item": {
                    "liveChatTextMessageRenderer": {
                        "authorName": {"simpleText": "@amy"},
                        "message": {"runs": [{"text": "go "}, {"emoji": {"emojiId": "x", "shortcuts": [":frog:"]}}]},
                    }
                }
            }
        },
        {"addChatItemAction": {"item": {"liveChatPaidMessageRenderer": {}}}},
        {"markChatItemAsDeletedAction": {}},
    ]
    assert parse_chat_actions(actions) == [ChatMessage("@amy", "go :frog:")]

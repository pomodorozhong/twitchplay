"""Read-only YouTube live chat, read through the web player's chat endpoint (no API key needed).

YouTube does not document this endpoint, so it may change without notice.
"""

import json
import re
import time
from typing import Any

import requests

from twitchplay.chat import ChatMessage

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)
CHAT_ENDPOINT = "https://www.youtube.com/youtubei/v1/live_chat/get_live_chat"
DEFAULT_POLL_INTERVAL = 1.0
RECONNECT_DELAY = 5.0

_VIDEO_ID = re.compile(r'<link rel="canonical" href="https://www\.youtube\.com/watch\?v=([\w-]{11})"')
_API_KEY = re.compile(r'"INNERTUBE_API_KEY"\s*:\s*"([^"]+)"')


class YouTubeChatError(RuntimeError):
    pass


def extract_json_after(page: str, marker: str) -> Any:
    """Decode the JSON object that starts at the first `{` after `marker` in `page`."""
    at = page.find(marker)
    if at < 0:
        raise YouTubeChatError(f"Could not find {marker!r} in the page.")
    start = page.find("{", at + len(marker))
    if start < 0:
        raise YouTubeChatError(f"No JSON object after {marker!r}.")
    obj, _ = json.JSONDecoder().raw_decode(page, start)
    return obj


def _continuation(continuations: list[dict]) -> tuple[str, float]:
    """Return (token, seconds to wait) from a chat `continuations` list."""
    for entry in continuations:
        for value in entry.values():
            if isinstance(value, dict) and "continuation" in value:
                return value["continuation"], value.get("timeoutMs", 0) / 1000
    raise YouTubeChatError("The chat response had no continuation token.")


def _message_text(runs: list[dict]) -> str:
    parts: list[str] = []
    for run in runs:
        if "text" in run:
            parts.append(run["text"])
        elif "emoji" in run:
            emoji = run["emoji"]
            shortcuts = emoji.get("shortcuts") or []
            parts.append(shortcuts[0] if shortcuts else emoji.get("emojiId", ""))
    return "".join(parts)


def parse_chat_actions(actions: list[dict]) -> list[ChatMessage]:
    messages: list[ChatMessage] = []
    for action in actions:
        item = action.get("addChatItemAction", {}).get("item", {})
        renderer = item.get("liveChatTextMessageRenderer")
        if renderer is None:
            continue
        messages.append(
            ChatMessage(
                username=renderer.get("authorName", {}).get("simpleText", ""),
                text=_message_text(renderer.get("message", {}).get("runs", [])),
            )
        )
    return messages


class YouTubeChat:
    def __init__(self, channel_id: str | None = None, stream_url: str | None = None) -> None:
        if not channel_id and not stream_url:
            raise ValueError("Give a YouTube channel ID or a stream URL.")
        self.channel_id = channel_id
        self.stream_url = stream_url
        self._session: requests.Session | None = None
        self._api_key = ""
        self._context: dict = {}
        self._token = ""
        self._next_fetch = 0.0

    def connect(self) -> None:
        print("Connecting to YouTube live chat...")
        session = requests.Session()
        session.headers["User-Agent"] = USER_AGENT
        session.cookies.set("SOCS", "CAI", domain=".youtube.com")  # skip the EU consent page

        watch_url = self.stream_url or f"https://www.youtube.com/channel/{self.channel_id}/live"
        watch_page = self._get(session, watch_url)
        match = _VIDEO_ID.search(watch_page)
        if match is None:
            raise YouTubeChatError(f"No live stream found at {watch_url}. Is the channel live?")

        chat_page = self._get(session, f"https://www.youtube.com/live_chat?is_popout=1&v={match.group(1)}")
        initial = extract_json_after(chat_page, "ytInitialData")
        renderer = initial["contents"]["liveChatRenderer"]
        self._token = self._all_messages_token(renderer) or _continuation(renderer["continuations"])[0]

        key = _API_KEY.search(chat_page)
        if key is None:
            raise YouTubeChatError("Could not find the chat API key in the page.")
        self._api_key = key.group(1)
        self._context = extract_json_after(chat_page, '"INNERTUBE_CONTEXT":')
        self._session = session
        self._next_fetch = 0.0
        print(f"Connected to live chat for video {match.group(1)}.")

    def poll(self) -> list[ChatMessage]:
        try:
            if self._session is None:
                self.connect()
            if time.monotonic() < self._next_fetch:
                return []
            return self._fetch()
        except (requests.RequestException, YouTubeChatError, KeyError, ValueError) as error:
            print(f"YouTube chat error: {error}. Reconnecting in {RECONNECT_DELAY:.0f} s...")
            self._session = None
            time.sleep(RECONNECT_DELAY)
            return []

    def _fetch(self) -> list[ChatMessage]:
        assert self._session is not None
        response = self._session.post(
            CHAT_ENDPOINT,
            params={"key": self._api_key, "prettyPrint": "false"},
            json={"context": self._context, "continuation": self._token},
            timeout=10,
        )
        response.raise_for_status()
        chat = response.json()["continuationContents"]["liveChatContinuation"]
        self._token, wait = _continuation(chat["continuations"])
        self._next_fetch = time.monotonic() + (wait or DEFAULT_POLL_INTERVAL)
        return parse_chat_actions(chat.get("actions", []))

    @staticmethod
    def _get(session: requests.Session, url: str) -> str:
        response = session.get(url, timeout=10)
        if not response.ok:
            raise YouTubeChatError(f"GET {url} failed: {response.status_code} {response.reason}")
        return response.text

    @staticmethod
    def _all_messages_token(renderer: dict) -> str | None:
        """Prefer the "Live chat" view (every message) over the default "Top chat" view."""
        try:
            items = renderer["header"]["liveChatHeaderRenderer"]["viewSelector"][
                "sortFilterSubMenuRenderer"
            ]["subMenuItems"]
        except KeyError:
            return None
        for item in items:
            token = item.get("continuation", {}).get("reloadContinuationData", {}).get("continuation")
            if token and not item.get("selected"):
                return token
        return None

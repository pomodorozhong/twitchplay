"""Live chat clients. Each one turns a stream's chat into `ChatMessage`s."""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class ChatMessage:
    username: str
    text: str


class ChatClient(Protocol):
    def connect(self) -> None:
        """Open the connection. Safe to call again to reconnect."""

    def poll(self) -> list[ChatMessage]:
        """Return the messages that arrived since the last call, without blocking long."""


__all__ = ["ChatClient", "ChatMessage"]

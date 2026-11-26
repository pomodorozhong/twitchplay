"""A small publish/subscribe bus between chat handlers and whatever acts on their events."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

Subscriber = Callable[[Any], None]


@dataclass(frozen=True)
class GameSignal:
    """A game action named by chat, such as "jump", for a subscriber to act on."""

    action: str


class EventBus:
    def __init__(self) -> None:
        self._subscribers: list[Subscriber] = []

    def subscribe(self, subscriber: Subscriber) -> None:
        self._subscribers.append(subscriber)

    def unsubscribe(self, subscriber: Subscriber) -> None:
        self._subscribers.remove(subscriber)

    def publish(self, event: Any) -> None:
        for subscriber in self._subscribers:
            subscriber(event)


def print_events(event: Any) -> None:
    """A subscriber that prints every event. Handy for debugging."""
    if isinstance(event, GameSignal):
        print(f"[signal] {event.action}")
    else:
        print(f"[event] {event}")

"""Left / right / jump for a 2D game, published as game signals.

The signals are only printed here; subscribe your own code to the bus to act on them.
"""

from twitchplay.bus import EventBus, GameSignal, print_events
from twitchplay.chat import ChatMessage
from twitchplay.loop import Handler

DESCRIPTION = "chat sends left, right and jump signals (aliases: a, d, space, up, w)"

ALIASES = {
    "left": "left",
    "a": "left",
    "right": "right",
    "d": "right",
    "jump": "jump",
    "space": "jump",
    "up": "jump",
    "w": "jump",
}


def make_handler(bus: EventBus) -> Handler:
    def handle(message: ChatMessage) -> None:
        action = ALIASES.get(message.text.strip().lower())
        if action is not None:
            bus.publish(GameSignal(action))

    return handle


def create() -> Handler:
    bus = EventBus()
    bus.subscribe(print_events)
    print("Platformer: chat left, right or jump (or a, d, space, up, w).")
    return make_handler(bus)

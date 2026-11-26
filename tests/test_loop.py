import threading
import time

from twitchplay.chat import ChatMessage
from twitchplay.loop import run


class FakeChat:
    """Gives each batch on successive polls, then stops the loop like Ctrl+C would."""

    def __init__(self, *batches):
        self.batches = list(batches)
        self.connected = False

    def connect(self):
        self.connected = True

    def poll(self):
        if self.batches:
            return self.batches.pop(0)
        time.sleep(0.1)  # let handlers finish
        raise KeyboardInterrupt


def collect(chat, **options):
    seen, lock = [], threading.Lock()

    def handle(message):
        with lock:
            seen.append(message.text)

    run(handle, chat, **options)
    return seen


def test_handles_every_message_without_pacing():
    chat = FakeChat([ChatMessage("a", "1"), ChatMessage("b", "2")], [ChatMessage("c", "3")])
    assert sorted(collect(chat, message_rate=0)) == ["1", "2", "3"]
    assert chat.connected


def test_keeps_only_newest_messages_when_flooded():
    flood = [ChatMessage("x", str(i)) for i in range(10)]
    assert sorted(collect(FakeChat(flood), message_rate=0, max_queue=3)) == ["7", "8", "9"]


def test_a_failing_handler_does_not_stop_the_loop(capsys):
    def handle(message):
        raise ValueError("boom")

    run(handle, FakeChat([ChatMessage("a", "1")]), message_rate=0)
    assert "ValueError: boom" in capsys.readouterr().err

"""The chat loop every game shares: read chat, pace the messages, hand each to a handler."""

import time
import traceback
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from collections.abc import Callable

from twitchplay.chat import ChatClient, ChatMessage

Handler = Callable[[ChatMessage], None]
IDLE_SLEEP = 1 / 60


def run(
    handle: Handler,
    chat: ChatClient,
    *,
    message_rate: float = 0.5,
    max_queue: int = 20,
    max_workers: int = 16,
) -> None:
    """Run `handle` on chat messages until Ctrl+C.

    Handlers run on a thread pool, so a slow one doesn't stall the others.
    A burst of chat is released over `message_rate` seconds instead of all at once
    (0 releases it at once), and only the newest `max_queue` waiting messages are kept.
    """
    chat.connect()
    pending: deque[ChatMessage] = deque(maxlen=max_queue)
    pool = ThreadPoolExecutor(max_workers=max_workers)
    last_release = time.monotonic()
    print("Running. Press Ctrl+C to stop.")
    try:
        while True:
            pending.extend(chat.poll())
            now = time.monotonic()
            if not pending:
                last_release = now
                time.sleep(IDLE_SLEEP)
                continue
            share = 1.0 if message_rate <= 0 else (now - last_release) / message_rate
            count = min(len(pending), int(share * len(pending)))
            if count == 0:
                time.sleep(IDLE_SLEEP)
                continue
            last_release = now
            for _ in range(count):
                pool.submit(_safely, handle, pending.popleft())
    except KeyboardInterrupt:
        print("Stopping.")
    finally:
        pool.shutdown(wait=True, cancel_futures=True)


def _safely(handle: Handler, message: ChatMessage) -> None:
    try:
        handle(message)
    except Exception:
        traceback.print_exc()

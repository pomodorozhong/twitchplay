"""Read-only Twitch chat over IRC, logged in anonymously (no token needed)."""

import random
import socket
import time

from twitchplay.chat import ChatMessage

HOST = "irc.chat.twitch.tv"
PORT = 6667
WELCOME_TIMEOUT = 10.0
RECONNECT_DELAY = 3.0


def parse_irc_line(line: str) -> tuple[str, str, list[str]]:
    """Split one IRC line into (prefix, command, params). The trailing param is last."""
    if line.startswith("@"):  # message tags, which we don't request but may still get
        _, _, line = line.partition(" ")
    prefix = ""
    if line.startswith(":"):
        prefix, _, line = line[1:].partition(" ")
    head, sep, trailing = line.partition(" :")
    params = head.split()
    if sep:
        params.append(trailing)
    command = params.pop(0) if params else ""
    return prefix, command, params


class TwitchChat:
    def __init__(self, channel: str) -> None:
        self.channel = channel.strip().lower().lstrip("#")
        self._sock: socket.socket | None = None
        self._pending = b""
        self._welcomed = False
        self._connected_at = 0.0

    def connect(self) -> None:
        self.close()
        print(f"Connecting to Twitch chat #{self.channel}...")
        sock = socket.create_connection((HOST, PORT), timeout=10)
        nick = f"justinfan{random.randint(10_000, 99_999)}"
        sock.sendall(f"NICK {nick}\r\n".encode())
        sock.setblocking(False)
        self._sock = sock
        self._pending = b""
        self._welcomed = False
        self._connected_at = time.monotonic()

    def close(self) -> None:
        if self._sock is not None:
            self._sock.close()
            self._sock = None

    def poll(self) -> list[ChatMessage]:
        if self._sock is None:
            self.connect()

        data = self._read_available()
        if data is None:
            self._reconnect("Lost connection to Twitch.")
            return []

        if not self._welcomed and time.monotonic() - self._connected_at > WELCOME_TIMEOUT:
            self._reconnect("Twitch did not answer the login.")
            return []

        *lines, self._pending = (self._pending + data).split(b"\r\n")
        messages: list[ChatMessage] = []
        for raw in lines:
            if raw:
                message = self._handle_line(raw.decode("utf-8", errors="replace"))
                if message is not None:
                    messages.append(message)
        return messages

    def _read_available(self) -> bytes | None:
        """Drain the socket. Return the bytes read, or None if the connection closed."""
        assert self._sock is not None
        chunks: list[bytes] = []
        while True:
            try:
                chunk = self._sock.recv(65536)
            except BlockingIOError:
                return b"".join(chunks)
            except OSError:
                return None
            if not chunk:
                return None
            chunks.append(chunk)

    def _handle_line(self, line: str) -> ChatMessage | None:
        prefix, command, params = parse_irc_line(line)
        if command == "PRIVMSG" and len(params) >= 2:
            return ChatMessage(username=prefix.split("!", 1)[0], text=params[-1])
        if command == "PING":
            self._send(f"PONG :{params[-1] if params else 'tmi.twitch.tv'}")
        elif command == "001":
            self._welcomed = True
            self._send(f"JOIN #{self.channel}")
        elif command == "JOIN":
            print(f"Joined #{self.channel}.")
        elif command in ("NOTICE", "RECONNECT"):
            print(f"Twitch {command}: {' '.join(params)}")
            if command == "RECONNECT":
                self.close()
        return None

    def _send(self, line: str) -> None:
        if self._sock is not None:
            self._sock.setblocking(True)
            try:
                self._sock.sendall(f"{line}\r\n".encode())
            finally:
                self._sock.setblocking(False)

    def _reconnect(self, reason: str) -> None:
        print(f"{reason} Reconnecting in {RECONNECT_DELAY:.0f} s...")
        self.close()
        time.sleep(RECONNECT_DELAY)
        self.connect()

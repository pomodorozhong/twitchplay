"""Chat moves a frog around a 4×4 grid drawn in the terminal."""

import sys
import threading

from twitchplay.chat import ChatMessage
from twitchplay.loop import Handler

DESCRIPTION = "chat moves a frog around a 4x4 grid with up, down, left and right"

SIZE = 4
FROG = "🐸"
EMPTY = "口"
STEPS = {"up": (-1, 0), "down": (1, 0), "left": (0, -1), "right": (0, 1)}


class Grid:
    def __init__(self, *, show: bool = True) -> None:
        self.row = self.col = SIZE // 2 - 1
        self.status = ""
        self.show = show
        self._lock = threading.Lock()

    def handle(self, message: ChatMessage) -> None:
        command = message.text.strip().lower()
        with self._lock:
            step = STEPS.get(command)
            if step is None:
                self.status = f'{message.username}: "{command}" is not a move (up, down, left, right).'
            else:
                row, col = self.row + step[0], self.col + step[1]
                if 0 <= row < SIZE and 0 <= col < SIZE:
                    self.row, self.col = row, col
                    self.status = f"{message.username} moved {command}."
                else:
                    self.status = f"{message.username}: can't move {command}, that's the wall."
            if self.show:
                self.draw()

    def render(self) -> str:
        lines = ["  ".join(FROG if (r, c) == (self.row, self.col) else EMPTY for c in range(SIZE)) for r in range(SIZE)]
        lines.append(f"({self.row}, {self.col})  {self.status}")
        return "\n".join(lines)

    def draw(self) -> None:
        if sys.stdout.isatty():
            sys.stdout.write("\033[2J\033[H")  # clear the screen
        print(self.render(), flush=True)


def create() -> Handler:
    grid = Grid()
    grid.draw()
    return grid.handle

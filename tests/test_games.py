from twitchplay.bus import EventBus, GameSignal
from twitchplay.chat import ChatMessage
from twitchplay.games import platformer
from twitchplay.games.grid import Grid


def test_grid_moves_and_stops_at_wall():
    grid = Grid(show=False)
    start = (grid.row, grid.col)
    grid.handle(ChatMessage("a", "Down"))
    assert (grid.row, grid.col) == (start[0] + 1, start[1])
    for _ in range(5):
        grid.handle(ChatMessage("b", "left"))
    assert grid.col == 0
    assert "wall" in grid.status


def test_grid_reports_unknown_command():
    grid = Grid(show=False)
    grid.handle(ChatMessage("c", "dance"))
    assert '"dance" is not a move' in grid.status
    assert "🐸" in grid.render()


def test_platformer_aliases_publish_signals():
    bus, seen = EventBus(), []
    bus.subscribe(seen.append)
    handle = platformer.make_handler(bus)
    for text in ["a", "RIGHT", "space", "hello"]:
        handle(ChatMessage("x", text))
    assert seen == [GameSignal("left"), GameSignal("right"), GameSignal("jump")]

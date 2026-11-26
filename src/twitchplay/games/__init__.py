"""Built-in games. Each module has a DESCRIPTION and a `create()` that returns a chat handler."""

from twitchplay.games import grid, platformer

GAMES = {"grid": grid, "platformer": platformer}

import pygame
from typing import Optional

class State:
    def __init__(self):
        self._game: Optional["Game"] = None

    def _bind(self, game: "Game"):
        self._game = game

    @property
    def game(self) -> "Game":
        assert self._game is not None
        return self._game

    # overridables
    def on_enter(self, ctx: "Game"): ...
    def on_exit(self): ...
    def handle_event(self, ev: pygame.event.Event): ...
    def update(self, dt: float): ...
    def render(self, surf: pygame.Surface): ...

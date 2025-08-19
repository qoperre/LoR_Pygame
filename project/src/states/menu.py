import pygame
from ..core.state import State
from ..core.config import COL
from .battle import BattleState

class MenuState(State):
    def on_enter(self, ctx):
        self.font = pygame.font.SysFont("Malgun Gothic", 36)

    def handle_event(self, ev):
        if ev.type == pygame.KEYDOWN and ev.key in (pygame.K_RETURN, pygame.K_SPACE):
            self.game.switch(BattleState(seed=1234))

    def render(self, surf):
        surf.fill(COL["bg"])
        t1 = self.font.render("Library-of-Ruina-like MVP", True, COL["text"])
        t2 = self.font.render("Press Enter to Start", True, COL["muted"])
        surf.blit(t1, (surf.get_width()/2 - t1.get_width()/2, 260))
        surf.blit(t2, (surf.get_width()/2 - t2.get_width()/2, 320))

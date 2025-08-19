import pygame
from .core.state import State

class Game:
    def __init__(self, width: int, height: int, title: str):
        pygame.init()
        pygame.display.set_caption(title)
        self.screen = pygame.display.set_mode((width, height))
        self.clock = pygame.time.Clock()
        self.running = True
        self.stack: list[State] = []

    def push(self, state: State):
        state._bind(self)
        self.stack.append(state)
        state.on_enter(self)

    def pop(self):
        if self.stack:
            st = self.stack.pop()
            st.on_exit()

    def switch(self, state: State):
        self.pop()
        self.push(state)

    def run(self):
        while self.running and self.stack:
            dt = self.clock.tick(60) / 1000.0
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    self.running = False
                elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
                    self.running = False
                else:
                    self.stack[-1].handle_event(ev)
            self.stack[-1].update(dt)
            self.stack[-1].render(self.screen)
            pygame.display.flip()
        pygame.quit()

    def quit(self):
        self.running = False

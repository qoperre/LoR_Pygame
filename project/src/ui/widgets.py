import pygame

class Button:
    def __init__(self, rect: pygame.Rect, text: str, font: pygame.font.Font, fg=(240,240,245), bg=(60,66,76)):
        self.rect = rect
        self.text = text
        self.font = font
        self.fg = fg
        self.bg = bg
        self.enabled = True

    def handle_event(self, ev):
        if not self.enabled: return False
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            if self.rect.collidepoint(ev.pos):
                return True
        return False

    def render(self, surf: pygame.Surface):
        col = self.bg if self.enabled else (90,90,96)
        pygame.draw.rect(surf, col, self.rect, border_radius=6)
        t = self.font.render(self.text, True, self.fg)
        surf.blit(t, (self.rect.centerx - t.get_width()/2, self.rect.centery - t.get_height()/2))

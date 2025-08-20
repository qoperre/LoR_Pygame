import pygame
from typing import List, Optional, Tuple, Dict, Any
from .themes import COLORS, SIZES

class HandView:
    def __init__(self, font: pygame.font.Font, skin=None):
        self.font = font
        self.skin = skin  # ⬅︎ LoR 스킨(없으면 폴백)
        self.rect = pygame.Rect(0, 0, 100, 100)
        self.cards: List[Dict[str, Any]] = []  # [{id,name,cost,dice}]
        self.card_rects: List[pygame.Rect] = []
        self.dragging: Optional[Tuple[int, Tuple[int,int]]] = None  # (idx, offset)
        self.drag_payload: Optional[Dict[str, Any]] = None

    def set_bounds(self, x: int, y: int, w: int, h: int):
        self.rect = pygame.Rect(x, y, w, h)
        self._layout_rects()

    def set_cards(self, cards: List[Dict[str, Any]]):
        self.cards = cards
        self._layout_rects()

    def _layout_rects(self):
        self.card_rects.clear()
        pad = SIZES["hand_pad"]; gap = SIZES["card_gap"]
        w = SIZES["card_w"]; h = SIZES["card_h"]
        x = self.rect.x + pad; y = self.rect.y + (self.rect.h - h) // 2
        for _ in self.cards:
            self.card_rects.append(pygame.Rect(x, y, w, h))
            x += w + gap

    def handle_event(self, ev: pygame.event.Event):
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            mx, my = ev.pos
            for i, r in enumerate(self.card_rects):
                if r.collidepoint(mx, my):
                    ox, oy = mx - r.x, my - r.y
                    self.dragging = (i, (ox, oy))
                    c = self.cards[i]
                    # drag_payload에 cost 포함
                    self.drag_payload = {"card_id": c["id"], "name": c["name"], "cost": c.get("cost", 0)}
                    return {"type": "drag_start", "card": self.drag_payload}
        elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
            if self.dragging:
                self.dragging = None
                payload = self.drag_payload
                self.drag_payload = None
                return {"type": "drag_end", "card": payload, "pos": ev.pos}
        elif ev.type == pygame.MOUSEMOTION and self.dragging:
            return {"type": "drag_move", "pos": ev.pos, "card": self.drag_payload}
        return None

    def render(self, surf: pygame.Surface):
        pygame.draw.rect(surf, (28, 30, 36), self.rect, border_radius=8)
        mx, my = pygame.mouse.get_pos()
        frame = self.skin.card_frame if self.skin else None

        for i, r in enumerate(self.card_rects):
            hovered = r.collidepoint(mx, my) and not self.dragging
            if frame:
                fr = pygame.transform.smoothscale(frame, r.size)
                surf.blit(fr, r.topleft)
            else:
                col = COLORS["card_hover"] if hovered else COLORS["card_bg"]
                pygame.draw.rect(surf, col, r, border_radius=6)

            c = self.cards[i]
            name = self.font.render(f"{c['name']} (c{c.get('cost',0)})", True, COLORS["text"])
            surf.blit(name, (r.x+8, r.y+6))
            dice_txt = " / ".join([f"{d['type']} {d['min']}-{d['max']}" for d in c["dice"]])
            t2 = self.font.render(dice_txt, True, COLORS["muted"])
            surf.blit(t2, (r.x+8, r.y+32))

        # 드래그 미리보기
        if self.dragging and self.drag_payload:
            idx, (ox, oy) = self.dragging
            w, h = SIZES["card_w"], SIZES["card_h"]
            dx, dy = mx - ox, my - oy
            dr = pygame.Rect(dx, dy, w, h)
            if frame:
                surf.blit(pygame.transform.smoothscale(frame, dr.size), dr.topleft)
            else:
                pygame.draw.rect(surf, COLORS["card_drag"], dr, border_radius=8)
            c = self.cards[idx]
            t = self.font.render(c["name"], True, COLORS["text"])
            surf.blit(t, (dr.x+8, dr.y+6))

import pygame
from typing import List, Dict, Any, Optional, Tuple
from .themes import COLORS, SIZES

class TimelineView:
    def __init__(self, font: pygame.font.Font):
        self.font = font
        self.rect = pygame.Rect(0, 0, 100, 100)
        self.slots: List[Dict[str, Any]] = []
        self.slot_rects: Dict[str, pygame.Rect] = {}
        self.selected_slot_id: Optional[str] = None
        self.hover_ally_slot: Optional[str] = None
        self.hover_enemy_slot: Optional[str] = None
        # ↓ 현재 드래그 카드 코스트/보유 라이트
        self.current_drag_cost: Optional[int] = None
        self.current_owner_light: Optional[int] = None
        # ↓ 거부 플래시
        self._reject_slot_id: Optional[str] = None
        self._reject_until_ms: int = 0

    def set_bounds(self, x: int, y: int, w: int, h: int):
        self.rect = pygame.Rect(x, y, w, h)

    def set_slots(self, slots: List[Dict[str, Any]]):
        self.slots = slots
        self._layout()

    def _layout(self):
        self.slot_rects.clear()
        top_y = self.rect.y + 8
        bot_y = self.rect.bottom - SIZES["slot_h"] - 8
        x = self.rect.x + 12
        gap = SIZES["slot_gap"]; w = SIZES["slot_w"]; h = SIZES["slot_h"]
        for s in self.slots:
            r = pygame.Rect(x, top_y if s["team"] == "ally" else bot_y, w, h)
            self.slot_rects[s["slot_id"]] = r
            x += w + gap

    def set_selected_slot(self, slot_id: Optional[str]):
        self.selected_slot_id = slot_id

    def set_drop_affordance(self, card_cost: Optional[int], owner_light: Optional[int]):
        self.current_drag_cost = card_cost
        self.current_owner_light = owner_light

    def flash_reject(self, slot_id: str, ms: int = 600):
        self._reject_slot_id = slot_id
        self._reject_until_ms = pygame.time.get_ticks() + ms

    def get_ally_slot_at(self, pos: Tuple[int,int]) -> Optional[str]:
        mx, my = pos
        for s in self.slots:
            if s["team"] != "ally": continue
            r = self.slot_rects.get(s["slot_id"])
            if r and r.collidepoint(mx, my):
                return s["slot_id"]
        return None

    def get_enemy_slot_at(self, pos: Tuple[int,int]) -> Optional[str]:
        mx, my = pos
        for s in self.slots:
            if s["team"] != "enemy": continue
            r = self.slot_rects.get(s["slot_id"])
            if r and r.collidepoint(mx, my):
                return s["slot_id"]
        return None

    def render(self, surf: pygame.Surface):
        pygame.draw.rect(surf, (26,28,34), self.rect, border_radius=8)
        mouse = pygame.mouse.get_pos()
        self.hover_ally_slot = self.get_ally_slot_at(mouse)
        self.hover_enemy_slot = self.get_enemy_slot_at(mouse)

        now = pygame.time.get_ticks()
        reject_id = self._reject_slot_id if now < self._reject_until_ms else None

        for s in self.slots:
            r = self.slot_rects[s["slot_id"]]
            base = COLORS["slot_me"] if s["team"] == "ally" else COLORS["slot_enemy"]

            # 선택/호버 시 색상 보정
            if s["team"] == "ally":
                if s["slot_id"] == self.selected_slot_id:
                    base = (base[0], min(255, base[1]+40), min(255, base[2]+40))
                elif s["slot_id"] == self.hover_ally_slot:
                    # 코스트 불가 시 빨간 오버레이
                    if self.current_drag_cost is not None and self.current_owner_light is not None:
                        if self.current_owner_light < self.current_drag_cost:
                            base = (220, 60, 60)  # 붉은 경고
                        else:
                            base = (min(255, base[0]+20), min(255, base[1]+20), min(255, base[2]+20))
            else:
                if s["slot_id"] == self.hover_enemy_slot and self.selected_slot_id:
                    base = (min(255, base[0]+40), base[1], base[2])

            pygame.draw.rect(surf, base, r, border_radius=6)
            # 거부 플래시(붉은 테두리)
            if reject_id == s["slot_id"]:
                pygame.draw.rect(surf, (255, 60, 60), r, width=3, border_radius=6)

            t = self.font.render(f"{s['speed']}", True, (10,10,12))
            surf.blit(t, (r.centerx - t.get_width()/2, r.y + 8))

            if s.get("card_name"):
                tn = self.font.render(s["card_name"], True, (240,240,245))
                surf.blit(tn, (r.x + 4, r.y - 18 if s["team"]=="ally" else r.bottom + 2))

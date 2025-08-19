import pygame
from typing import List, Dict, Any
from .themes import COLORS

class ClashLines:
    def __init__(self):
        self.pairs: List[tuple] = []
        self.solos: List[tuple] = []
        self.slot_pos: Dict[str, tuple[int,int]] = {}
        self.entity_pos: Dict[str, tuple[int,int]] = {}

    def set_geometry(self, slot_rects: Dict[str, pygame.Rect], entity_rects: Dict[str, pygame.Rect]):
        self.slot_pos = {k:(r.centerx, r.centery) for k,r in slot_rects.items()}
        self.entity_pos = {k:(r.centerx, r.centery) for k,r in entity_rects.items()}

    def set_preview_from_slots(self, slots: List[Dict[str, Any]]):
        self.pairs.clear(); self.solos.clear()
        # slot.target_ref를 해석
        for s in slots:
            t = s.get("target_ref")
            if not t: continue
            if t["type"] == "slot":
                self.pairs.append((s["slot_id"], t["slot_id"]))
            elif t["type"] == "entity":
                self.solos.append((s["slot_id"], t["entity_id"]))

    def render(self, surf: pygame.Surface):
        # clash lines
        for a, b in self.pairs:
            if a in self.slot_pos and b in self.slot_pos:
                ax, ay = self.slot_pos[a]; bx, by = self.slot_pos[b]
                pygame.draw.aaline(surf, COLORS["line_clash"], (ax, ay), (bx, by))
        # solo lines
        for s, eid in self.solos:
            if s in self.slot_pos and eid in self.entity_pos:
                ax, ay = self.slot_pos[s]; bx, by = self.entity_pos[eid]
                pygame.draw.aaline(surf, COLORS["line_solo"], (ax, ay), (bx, by))

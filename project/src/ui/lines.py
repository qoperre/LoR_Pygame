import pygame
from typing import List, Dict, Any

class ClashLines:
    def __init__(self, skin=None):
        self.skin = skin
        self.pairs: List[tuple] = []
        self.solos: List[tuple] = []
        self.slot_pos: Dict[str, tuple[int,int]] = {}
        self.entity_pos: Dict[str, tuple[int,int]] = {}

    def set_geometry(self, slot_rects: Dict[str, pygame.Rect], entity_rects: Dict[str, pygame.Rect]):
        self.slot_pos = {k:(r.centerx, r.centery) for k,r in slot_rects.items()}
        self.entity_pos = {k:(r.centerx, r.centery) for k,r in entity_rects.items()}

    def set_preview_from_slots(self, slots: List[Dict[str, Any]]):
        self.pairs.clear(); self.solos.clear()
        for s in slots:
            t = s.get("target_ref")
            if not t: continue
            if t["type"] == "slot":
                self.pairs.append((s["slot_id"], t["slot_id"]))
            elif t["type"] == "entity":
                self.solos.append((s["slot_id"], t["entity_id"]))

    def _draw_glow_line(self, surf, a, b, color):
        # 간단 글로우 라인
        pygame.draw.aaline(surf, (*color, 80), a, b)
        pygame.draw.line(surf, (*color, 60), a, b, 6)
        pygame.draw.line(surf, (*color, 180), a, b, 2)

    def render(self, surf: pygame.Surface):
        clash_tex = self.skin.line_clash if self.skin else None
        solo_tex  = self.skin.line_solo  if self.skin else None

        for a, b in self.pairs:
            if a in self.slot_pos and b in self.slot_pos:
                ax, ay = self.slot_pos[a]; bx, by = self.slot_pos[b]
                if clash_tex:
                    w = max(2, int(((ax-bx)**2+(ay-by)**2) ** 0.5))
                    h = clash_tex.get_height()
                    tex = pygame.transform.smoothscale(clash_tex, (w, h))
                    angle = -pygame.math.Vector2(bx-ax, by-ay).angle_to((1,0))
                    tex = pygame.transform.rotate(tex, angle)
                    rect = tex.get_rect(center=((ax+bx)//2, (ay+by)//2))
                    surf.blit(tex, rect)
                else:
                    self._draw_glow_line(surf, (ax, ay), (bx, by), (255, 180, 180))

        for s, eid in self.solos:
            if s in self.slot_pos and eid in self.entity_pos:
                ax, ay = self.slot_pos[s]; bx, by = self.entity_pos[eid]
                if solo_tex:
                    w = max(2, int(((ax-bx)**2+(ay-by)**2) ** 0.5))
                    h = solo_tex.get_height()
                    tex = pygame.transform.smoothscale(solo_tex, (w, h))
                    angle = -pygame.math.Vector2(bx-ax, by-ay).angle_to((1,0))
                    tex = pygame.transform.rotate(tex, angle)
                    rect = tex.get_rect(center=((ax+bx)//2, (ay+by)//2))
                    surf.blit(tex, rect)
                else:
                    self._draw_glow_line(surf, (ax, ay), (bx, by), (200, 200, 255))

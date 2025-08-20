import os, pygame

class Skin:
    """
    LoR-풍 스킨. assets/ui/* 경로의 이미지를 로딩하고, 없으면 None 반환(폴백 렌더 사용).
    """
    def __init__(self, base="assets/ui"):
        self.base = base
        self.cache: dict[str, pygame.Surface] = {}

    def _load(self, name: str) -> pygame.Surface | None:
        path = os.path.join(self.base, name)
        if not os.path.exists(path):
            return None
        try:
            img = pygame.image.load(path).convert_alpha()
            return img
        except Exception:
            return None

    def get(self, name: str) -> pygame.Surface | None:
        if name in self.cache:
            return self.cache[name]
        img = self._load(name)
        self.cache[name] = img
        return img

    # 편의 별칭
    @property
    def bg(self): return self.get("battle_bg.png") or self.get("battle_bg.jpg")
    @property
    def card_frame(self): return self.get("card_frame.png")
    @property
    def chip_ally(self): return self.get("chip_ally.png")
    @property
    def chip_enemy(self): return self.get("chip_enemy.png")
    @property
    def hp_bar(self): return self.get("bar_hp.png")
    @property
    def stagger_bar(self): return self.get("bar_stagger.png")
    @property
    def line_clash(self): return self.get("line_clash.png")
    @property
    def line_solo(self): return self.get("line_solo.png")

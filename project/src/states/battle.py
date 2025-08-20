import pygame, random, os
from ..core.state import State
from ..core.config import COL
from ..core.events import EventBus
from ..battle.controller import BattleController
from ..util.loader import load_cards, load_characters

from ..ui.handview import HandView
from ..ui.timeline import TimelineView
from ..ui.lines import ClashLines
from ..ui.themes import COLORS, SIZES
from ..ui.widgets import Button
from ..ui.skin import Skin

UI_FONT = None

def draw_bar(surf, x, y, w, h, ratio, col_front, col_back=(50,50,55)):
    pygame.draw.rect(surf, col_back, (x, y, w, h), border_radius=6)
    pygame.draw.rect(surf, col_front, (x, y, int(w*max(0,min(1,ratio))), h), border_radius=6)

class BattleState(State):
    def __init__(self, seed: int | None = None):
        super().__init__()
        self.seed = seed or random.randint(0, 10_000_000)
        self.awaiting_target_slot: str | None = None

    def on_enter(self, ctx):
        global UI_FONT
        if UI_FONT is None:
            UI_FONT = pygame.font.SysFont("Malgun Gothic", 18)

        # 이벤트 버스 / 컨트롤러
        self.bus = EventBus()
        rng = random.Random(self.seed)
        cards = load_cards("data/cards.json")
        allies, enemies = load_characters("data/characters.json", cards)
        self.ctrl = BattleController(self.bus, rng)
        self.ctrl.start_battle(allies + enemies)

        # 로그 및 UI 즉시 갱신 이벤트 구독
        self.status_text = []
        self.bus.subscribe("log", lambda msg: self._log(msg))
        self.bus.subscribe("hand_changed", lambda **k: self._refresh_ui_models())
        self.bus.subscribe("piles_changed", lambda **k: self._refresh_ui_models())
        self.bus.subscribe("resource_changed", lambda **k: self._refresh_ui_models())
        self.bus.subscribe("round_state", lambda **k: self._refresh_ui_models())

        # 스킨 생성
        self.skin = Skin()

        # UI 구성
        w, h = self.game.screen.get_size()
        self.hand = HandView(UI_FONT, skin=self.skin)
        self.hand.set_bounds(0, h - SIZES["hand_h"] - 8, w, SIZES["hand_h"])
        self.timeline = TimelineView(UI_FONT, skin=self.skin)
        self.timeline.set_bounds(180, h//2 - 80, w - 360, 160)
        self.lines = ClashLines(skin=self.skin)

        # 버튼
        self.btn_resolve = Button(pygame.Rect(16, h - SIZES["hand_h"] - 50, 140, 32), "Resolve (Enter)", UI_FONT)
        self.btn_next = Button(pygame.Rect(170, h - SIZES["hand_h"] - 50, 170, 32), "Next Round (Enter/R)", UI_FONT)

        # 첫 라운드
        self.ctrl.next_round()
        self._refresh_ui_models()

    def _log(self, msg: str):
        print(msg)
        self.status_text.append(msg)
        self.status_text = self.status_text[-8:]

    def _refresh_ui_models(self):
        # 손패(아군 1명 기준)
        ally = next(e for e in self.ctrl.entities if e.team=="ally")
        hand_cards = [{"id": cr.card.id, "name": cr.card.name, "cost": cr.card.cost,
                       "dice": [{"type": d.type, "min": d.min, "max": d.max} for d in cr.card.dice]}
                      for cr in ally.hand.cards]
        self.hand.set_cards(hand_cards)

        # 슬롯 목록
        slots_vm = []
        for s in self.ctrl.slots:
            owner = next(e for e in self.ctrl.entities if e.id == s.owner_id)
            slots_vm.append({
                "slot_id": s.slot_id, "owner_id": s.owner_id,
                "team": owner.team, "speed": s.speed_value,
                "card_name": s.card_ref.card.name if s.card_ref else None,
                "target_ref": s.target_ref
            })
        self.timeline.set_slots(slots_vm)
        self.timeline.set_selected_slot(self.awaiting_target_slot)
        self.timeline.set_drop_affordance(None, None)

        # 라인 프리뷰
        self.lines.set_geometry(self.timeline.slot_rects, {})
        self.lines.set_preview_from_slots(slots_vm)

        # 버튼 상태(Enter 토글 UX 반영)
        self.btn_next.enabled = self.ctrl.awaiting_next_round and not self.ctrl.ended
        self.btn_resolve.enabled = (not self.ctrl.awaiting_next_round) and not self.ctrl.ended

    def handle_event(self, ev):
        if self.ctrl.ended: 
            return

        # 버튼 클릭
        if self.btn_resolve.handle_event(ev):
            self.awaiting_target_slot = None
            self.timeline.set_selected_slot(None)
            self.ctrl.resolve_and_end_round()
            return
        if self.btn_next.handle_event(ev):
            self.awaiting_target_slot = None
            self.timeline.set_selected_slot(None)
            self.ctrl.next_round()
            return

        # Enter 토글: 진행 중이면 Resolve, 대기 중이면 Next Round
        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_RETURN:
            self.awaiting_target_slot = None
            self.timeline.set_selected_slot(None)
            if self.ctrl.awaiting_next_round:
                self.ctrl.next_round()
            else:
                self.ctrl.resolve_and_end_round()
            return

        # R/Backspace
        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_r:
            self.awaiting_target_slot = None
            self.timeline.set_selected_slot(None)
            self.ctrl.next_round()
            return
        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_BACKSPACE:
            self.awaiting_target_slot = None
            self.timeline.set_selected_slot(None)
            self.ctrl.clear_assignments()
            return

        # 드래그·드롭 / 클릭 처리
        ally = next(e for e in self.ctrl.entities if e.team=="ally")
        rv = self.hand.handle_event(ev)
        if rv:
            if rv["type"] == "drag_move":
                cost = rv.get("card", {}).get("cost", 0) if rv.get("card") else 0
                self.timeline.set_drop_affordance(cost, ally.light)
            elif rv["type"] == "drag_end":
                ally_slot_id = self.timeline.get_ally_slot_at(rv["pos"])
                if ally_slot_id:
                    ok = self.ctrl.apply_card_to_slot(ally.id, ally_slot_id, rv["card"]["card_id"])
                    if ok:
                        self.awaiting_target_slot = ally_slot_id
                        self.timeline.set_selected_slot(self.awaiting_target_slot)
                    else:
                        self.timeline.flash_reject(ally_slot_id)
                self._refresh_ui_models()
                return

        # 아군 슬롯 클릭 → 장착 취소(카드 있을 때)
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            ally_slot_id = self.timeline.get_ally_slot_at(ev.pos)
            if ally_slot_id and not self.awaiting_target_slot:
                slot = next((s for s in self.ctrl.slots if s.slot_id == ally_slot_id), None)
                if slot and slot.card_ref:
                    if self.ctrl.cancel_slot(ally.id, ally_slot_id):
                        return

        # 적 슬롯 클릭 → 타깃 지정(대기 중일 때)
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and self.awaiting_target_slot:
            enemy_slot_id = self.timeline.get_enemy_slot_at(ev.pos)
            if enemy_slot_id:
                if self.ctrl.set_slot_target(self.awaiting_target_slot, enemy_slot_id):
                    self.awaiting_target_slot = None
                    self.timeline.set_selected_slot(None)
                    self._refresh_ui_models()
                return

    def update(self, dt: float):
        pass

    def render(self, surf):
        # LoR-풍 배경
        if self.skin.bg:
            bg = pygame.transform.smoothscale(self.skin.bg, surf.get_size())
            surf.blit(bg, (0,0))
        else:
            surf.fill(COL["bg"])

        # 버튼 라벨/활성 토글(시각적 반영)
        self.btn_resolve.text = "Resolve (Enter)" if not self.ctrl.awaiting_next_round else "Resolve (Done)"
        self.btn_resolve.enabled = not self.ctrl.ended and not self.ctrl.awaiting_next_round
        self.btn_next.text = "Next Round (Enter/R)" if self.ctrl.awaiting_next_round else "Next Round [Wait]"
        self.btn_next.enabled = not self.ctrl.ended and self.ctrl.awaiting_next_round

        tip = UI_FONT.render(
            "드래그: 카드→아군 슬롯(장착) → 클릭: 적 슬롯(타깃).  Enter: Resolve/Next  |  R: Next  |  Backspace: Clear",
            True, COLORS["muted"]
        )
        surf.blit(tip, (16, 8))

        # 패널/HUD
        self._render_panels(surf)

        # 타임라인 & 라인
        self.timeline.render(surf)
        self.lines.render(surf)

        # 손패
        self.hand.render(surf)

        # 버튼
        self.btn_resolve.render(surf)
        self.btn_next.render(surf)

        # 로그
        y = surf.get_height()-20*(len(self.status_text)+1) - SIZES["hand_h"] - 8
        for i, line in enumerate(self.status_text):
            t = UI_FONT.render(line, True, COLORS["text"])
            surf.blit(t, (16, y + i*20))

    def _render_panels(self, surf):
        w = 380; h = 110
        ally_list = [e for e in self.ctrl.entities if e.team=="ally"]
        enemy_list = [e for e in self.ctrl.entities if e.team=="enemy"]
        ax, ay = 40, 60
        bx = self.game.screen.get_width()-420; by = 60
        for i, e in enumerate(ally_list):
            r = pygame.Rect(ax, ay + i*120, w, h)
            self._render_entity_panel(surf, e, r, COLORS["ally"])
        for i, e in enumerate(enemy_list):
            r = pygame.Rect(bx, by + i*120, w, h)
            self._render_entity_panel(surf, e, r, COLORS["enemy"])

    def _render_entity_panel(self, surf, e, r, team_col):
        # 프레임(폴백)
        pygame.draw.rect(surf, (35,38,44), r, border_radius=8)
        # 초상화(있으면)
        text_x = r.x + 10
        if getattr(e, "portrait", None) and os.path.exists(e.portrait):
            try:
                img = pygame.image.load(e.portrait).convert_alpha()
                ph = r.h - 14
                pw = ph
                pic = pygame.transform.smoothscale(img, (pw, ph))
                surf.blit(pic, (r.x+6, r.y+7))
                text_x = r.x + 6 + pw + 8
            except Exception:
                text_x = r.x + 10

        name = UI_FONT.render(f"{e.name}", True, team_col)
        surf.blit(name, (text_x, r.y+8))
        draw_bar(surf, text_x, r.y+35, r.w-(text_x-r.x)-10, 14, e.hp/e.hp_max, (70,220,120))
        draw_bar(surf, text_x, r.y+56, r.w-(text_x-r.x)-10, 10, e.stagger/e.stagger_max, (255,170,40))
        lg = UI_FONT.render(f"Light {e.light}/{e.light_max}", True, (210,200,80))
        surf.blit(lg, (text_x, r.y+72))
        counts = UI_FONT.render(
            f"Deck {len(e.deck.cards)} | Hand {len(e.hand.cards)} | Discard {len(e.discard.cards)} | Exhaust {len(e.exhaust.cards)}",
            True, (200,200,210)
        )
        surf.blit(counts, (text_x, r.bottom-22))

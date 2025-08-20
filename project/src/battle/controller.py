from __future__ import annotations
from random import Random
from typing import List, Optional, Dict, Any
from ..core.events import EventBus
from .models import *
from .timeline import roll_speed, assign_clashes
from .resolver import resolve_plan

class BattleController:
    def __init__(self, bus: EventBus, rng: Random):
        self.bus = bus
        self.rng = rng
        self.entities: list[Entity] = []
        self.round = 0
        self.slots: list[TimelineSlot] = []
        self.plan: ResolvePlan | None = None
        self.ended: bool = False
        self.awaiting_next_round: bool = False

        # 규칙
        self.base_draw_per_round = 3
        self.hand_limit = 9
        self.auto_reshuffle = True
        self.exhaust_keywords = {"consume", "banish"}

    # ---------- 수명주기 ----------
    def start_battle(self, entities: List[Entity]):
        self.entities = entities
        # 시작 시 덱 셔플 + 시작 패 드로우
        for e in self.entities:
            self.rng.shuffle(e.deck.cards)
            self._draw_cards(e, self.base_draw_per_round)  # 이벤트 내부 발행됨

    def _team_alive(self, team: str) -> bool:
        return any(e.alive for e in self.entities if e.team == team)

    def next_round(self):
        if self.ended:
            self.bus.emit("log", msg="[Battle] already ended."); return
        if not self._team_alive("ally") or not self._team_alive("enemy"):
            self._end_battle(); return
        self.awaiting_next_round = False
        self.bus.emit("round_state", state="running", round=self.round + 1)

        self.round += 1
        # 라이트 회복
        for e in self.entities:
            if e.alive:
                e.light = min(e.light_max, e.light + 1)
                self.bus.emit("resource_changed", entity_id=e.id, light=e.light)

        # 속도 슬롯 생성
        self.slots = roll_speed(self.rng, self.entities, self.round)
        self.bus.emit("log", msg=f"[Round {self.round}] speed: " +
                      ", ".join(f"{s.owner_id}:{s.speed_value}" for s in self.slots))

        # 프리뷰 초기화
        self.plan = self.build_preview_plan()

    def build_preview_plan(self) -> ResolvePlan:
        return assign_clashes(self.entities, self.slots)

    def resolve_and_end_round(self):
        """해석 → 사용 카드 더미 이동 → 라운드 종료 드로우/재셔플."""
        if self.ended: return
        self.plan = self.build_preview_plan()
        if self.plan:
            resolve_plan(self.bus, self.rng, self.entities, self.slots, self.plan)

        # 사용 카드 더미 이동(이벤트 발행 포함)
        self._finalize_used_cards()

        # 라운드 종료 드로우
        for e in self.entities:
            if e.alive:
                self._draw_cards(e, self.base_draw_per_round)

        # 다음 라운드 대기 상태로
        self.awaiting_next_round = True
        self.bus.emit("round_state", state="awaiting_next", round=self.round)

        # 승패 체크
        if not self._team_alive("ally") or not self._team_alive("enemy"):
            self._end_battle()

    # ---------- 카드 장착/타깃/취소 ----------
    def get_slot_by_id(self, slot_id: str) -> Optional[TimelineSlot]:
        for s in self.slots:
            if s.slot_id == slot_id:
                return s
        return None

    def apply_card_to_slot(self, owner_id: str, slot_id: str, card_id: str) -> bool:
        slot = self.get_slot_by_id(slot_id)
        if not slot or slot.owner_id != owner_id or slot.cancelled:
            self.bus.emit("log", msg=f"[Order] 슬롯 사용 불가: {slot_id}")
            return False
        if slot.locked:
            self.bus.emit("log", msg=f"[Order] 이미 장착된 슬롯: {slot_id}")
            return False

        owner = next((e for e in self.entities if e.id == owner_id and e.alive), None)
        if not owner:
            return False
        cr = next((cr for cr in owner.hand.cards if cr.card.id == card_id), None)
        if not cr:
            self.bus.emit("log", msg=f"[Order] 손패 없음: {card_id}")
            return False

        cost = cr.card.cost or 0
        if owner.light < cost:
            self.bus.emit("log", msg=f"[Cost] 라이트 부족: 필요 {cost}, 보유 {owner.light}")
            return False

        owner.light -= cost
        self.bus.emit("resource_changed", entity_id=owner.id, light=owner.light)

        slot.card_ref = cr
        slot.locked = True
        slot.target_ref = None
        slot.reserved_cost = cost
        owner.hand.cards.remove(cr)   # 손패에서 제거

        # 즉시 손패/더미 카운트 갱신
        self.bus.emit("hand_changed", entity_id=owner.id,
                      hand=len(owner.hand.cards), deck=len(owner.deck.cards),
                      discard=len(owner.discard.cards), exhaust=len(owner.exhaust.cards))

        self.plan = self.build_preview_plan()
        return True

    def set_slot_target(self, my_slot_id: str, enemy_slot_id: str) -> bool:
        my = self.get_slot_by_id(my_slot_id)
        enemy = self.get_slot_by_id(enemy_slot_id)
        if not my or not enemy: return False
        my_team = next(e.team for e in self.entities if e.id == my.owner_id)
        enemy_team = next(e.team for e in self.entities if e.id == enemy.owner_id)
        if my_team == enemy_team: return False
        if not my.card_ref:
            self.bus.emit("log", msg=f"[Order] 슬롯에 카드가 없음: {my_slot_id}")
            return False
        my.target_ref = {"type": "slot", "slot_id": enemy_slot_id}
        self.plan = self.build_preview_plan()
        return True

    def cancel_slot(self, owner_id: str, slot_id: str) -> bool:
        slot = self.get_slot_by_id(slot_id)
        if not slot or slot.owner_id != owner_id or not slot.locked or slot.cancelled:
            return False
        owner = next((e for e in self.entities if e.id == owner_id and e.alive), None)
        if not owner:
            return False
        cr = slot.card_ref
        if cr:
            owner.hand.cards.append(cr)  # 손패 복귀
        if slot.reserved_cost:
            owner.light = min(owner.light_max, owner.light + slot.reserved_cost)
            self.bus.emit("resource_changed", entity_id=owner.id, light=owner.light)

        slot.card_ref = None
        slot.locked = False
        slot.target_ref = None
        slot.reserved_cost = 0
        self.bus.emit("log", msg=f"[Cancel] 슬롯 해제: {slot_id}")

        # 즉시 손패/더미 카운트 갱신
        self.bus.emit("hand_changed", entity_id=owner.id,
                      hand=len(owner.hand.cards), deck=len(owner.deck.cards),
                      discard=len(owner.discard.cards), exhaust=len(owner.exhaust.cards))

        self.plan = self.build_preview_plan()
        return True

    def clear_assignments(self):
        for s in self.slots:
            if s.locked and s.card_ref and s.reserved_cost:
                owner = next((e for e in self.entities if e.id == s.owner_id), None)
                if owner and owner.alive:
                    owner.light = min(owner.light_max, owner.light + s.reserved_cost)
                    self.bus.emit("resource_changed", entity_id=owner.id, light=owner.light)
                    owner.hand.cards.append(s.card_ref)
            s.card_ref = None
            s.locked = False
            s.target_ref = None
            s.reserved_cost = 0
        # 손패/더미 카운트 갱신 (모든 엔티티)
        for e in self.entities:
            self.bus.emit("hand_changed", entity_id=e.id,
                          hand=len(e.hand.cards), deck=len(e.deck.cards),
                          discard=len(e.discard.cards), exhaust=len(e.exhaust.cards))
        self.plan = self.build_preview_plan()

    # ---------- 더미 이동/드로우 ----------
    def _finalize_used_cards(self):
        """해석 완료된 슬롯의 카드들을 discard/exhaust 더미로 이동."""
        for s in self.slots:
            if not s.resolved or not s.card_ref:
                continue
            owner = next((e for e in self.entities if e.id == s.owner_id), None)
            if not owner: continue
            card = s.card_ref.card
            if any(k in self.exhaust_keywords for k in card.keywords):
                owner.exhaust.cards.append(s.card_ref)
                self.bus.emit("log", msg=f"[Exhaust] {owner.name}: {card.name}")
            else:
                owner.discard.cards.append(s.card_ref)
                self.bus.emit("log", msg=f"[Discard] {owner.name}: {card.name}")

            # 슬롯 초기화
            s.card_ref = None
            s.locked = False
            s.target_ref = None
            s.reserved_cost = 0
            s.resolved = False

            # UI 갱신 이벤트
            self.bus.emit("piles_changed", entity_id=owner.id,
                          hand=len(owner.hand.cards), deck=len(owner.deck.cards),
                          discard=len(owner.discard.cards), exhaust=len(owner.exhaust.cards))

    def _reshuffle_discard_into_deck(self, e: Entity):
        if not e.discard.cards:
            return
        self.rng.shuffle(e.discard.cards)
        e.deck.cards.extend(e.discard.cards)
        e.discard.cards.clear()
        self.bus.emit("log", msg=f"[Reshuffle] {e.name} discard→deck")
        self.bus.emit("piles_changed", entity_id=e.id,
                      hand=len(e.hand.cards), deck=len(e.deck.cards),
                      discard=len(e.discard.cards), exhaust=len(e.exhaust.cards))

    def _draw_cards(self, e: Entity, n: int) -> int:
        drawn = 0
        for _ in range(n):
            if not e.deck.cards:
                if self.auto_reshuffle:
                    self._reshuffle_discard_into_deck(e)
                if not e.deck.cards:
                    break
            if len(e.hand.cards) >= self.hand_limit:
                break
            e.hand.cards.append(e.deck.cards.pop(0))
            drawn += 1
        if drawn:
            self.bus.emit("log", msg=f"[Draw] {e.name} +{drawn} (hand {len(e.hand.cards)})")
        # 항상 최종 카운트 이벤트 발행(0장일 때도 UI 동기화)
        self.bus.emit("hand_changed", entity_id=e.id,
                      hand=len(e.hand.cards), deck=len(e.deck.cards),
                      discard=len(e.discard.cards), exhaust=len(e.exhaust.cards))
        return drawn

    # ---------- 종료 ----------
    def _end_battle(self):
        if self.ended: return
        self.ended = True
        if self._team_alive("ally") and not self._team_alive("enemy"):
            self.bus.emit("log", msg="[Battle] Allies Win!")
        elif self._team_alive("enemy") and not self._team_alive("ally"):
            self.bus.emit("log", msg="[Battle] Enemies Win!")
        else:
            self.bus.emit("log", msg="[Battle] Draw/All dead.")
        self.bus.emit("round_state", state="ended", round=self.round)

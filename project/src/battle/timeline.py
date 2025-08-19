from __future__ import annotations
from typing import List, Optional, Dict
from random import Random
from .models import Entity, TimelineSlot, ResolvePlan

def roll_speed(rng: Random, entities: List[Entity], round_idx: int) -> list[TimelineSlot]:
    slots: list[TimelineSlot] = []
    counter = 0
    for e in entities:
        if not e.alive or e.is_staggered:
            continue
        for _ in range(e.speed_dice_count):
            val = rng.randint(4, 12)
            slots.append(TimelineSlot(
                slot_id=f"r{round_idx}_s{counter}",
                owner_id=e.id,
                speed_value=val
            ))
            counter += 1
    slots.sort(key=lambda s: s.speed_value, reverse=True)
    return slots

def assign_clashes(entities: list[Entity], slots: list[TimelineSlot]) -> ResolvePlan:
    # 1) 사용자 지정 타깃 우선: slot↔slot, slot→entity
    id2slot: Dict[str, TimelineSlot] = {s.slot_id: s for s in slots}
    used = set()
    plan = ResolvePlan()

    # slot-target
    for s in slots:
        if s.cancelled or not _alive_ent(entities, s.owner_id): 
            continue
        if not s.card_ref or not s.target_ref: 
            continue
        if s.target_ref["type"] == "slot":
            sid = s.target_ref["slot_id"]
            if sid in id2slot and sid not in used and s.slot_id not in used:
                plan.pairs.append((s.slot_id, sid))
                used.add(s.slot_id); used.add(sid)
        elif s.target_ref["type"] == "entity":
            eid = s.target_ref["entity_id"]
            if _alive_ent(entities, eid):
                plan.solos.append((s.slot_id, eid))
                used.add(s.slot_id)

    # 2) 나머지는 기본 매칭(속도순 ally↔enemy)
    rem = [s for s in slots if s.slot_id not in used and not s.cancelled and _alive_ent(entities, s.owner_id)]
    allies = [s for s in rem if _team_of(entities, s.owner_id) == "ally"]
    enemies = [s for s in rem if _team_of(entities, s.owner_id) == "enemy"]
    ai = iter(allies); ei = iter(enemies)
    try:
        a = next(ai); b = next(ei)
        while True:
            plan.pairs.append((a.slot_id, b.slot_id))
            a = next(ai); b = next(ei)
    except StopIteration:
        pass

    # 남은 솔로
    enemy_target = _maybe_first_alive_id(entities, "enemy")
    for rest in ai:
        if enemy_target: plan.solos.append((rest.slot_id, enemy_target))
    ally_target = _maybe_first_alive_id(entities, "ally")
    for rest in ei:
        if ally_target: plan.solos.append((rest.slot_id, ally_target))

    return plan

def _team_of(entities: list[Entity], ent_id: str) -> str:
    for e in entities:
        if e.id == ent_id:
            return e.team
    return "ally"

def _alive_ent(entities: list[Entity], ent_id: str) -> bool:
    for e in entities:
        if e.id == ent_id:
            return e.alive
    return False

def _maybe_first_alive_id(entities: list[Entity], team: str) -> Optional[str]:
    for e in entities:
        if e.team == team and e.alive:
            return e.id
    return None

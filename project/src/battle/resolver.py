from __future__ import annotations
from random import Random
from .models import *
from ..core.events import EventBus

def resolve_plan(bus: EventBus, rng: Random, entities: list[Entity], slots: list[TimelineSlot], plan: ResolvePlan):
    id2slot = {s.slot_id: s for s in slots}

    def team_alive(team: str) -> bool:
        return any(e.alive for e in entities if e.team == team)

    # Pairs
    for a_id, b_id in plan.pairs:
        sa = id2slot.get(a_id); sb = id2slot.get(b_id)
        if not sa or not sb: continue
        if sa.cancelled or sb.cancelled: continue
        a = _ent(entities, sa.owner_id); b = _ent(entities, sb.owner_id)
        if not a.alive or not b.alive: continue
        _resolve_pair(bus, rng, entities, sa, sb)
        sa.resolved = True; sb.resolved = True
        if not team_alive("ally") or not team_alive("enemy"):
            return

    # Solos
    for slot_id, target_id in plan.solos:
        s = id2slot.get(slot_id)
        if not s or s.cancelled: continue
        user = _ent(entities, s.owner_id)
        if not user.alive: continue
        tgt = _ent(entities, target_id)
        if not tgt.alive:  # 대상 사망 시 건너뜀
            continue
        _resolve_solo(bus, rng, entities, s, tgt)
        s.resolved = True
        if not team_alive("ally") or not team_alive("enemy"):
            return

def _resolve_pair(bus: EventBus, rng: Random, entities: list[Entity], sa: TimelineSlot, sb: TimelineSlot):
    a = _ent(entities, sa.owner_id); b = _ent(entities, sb.owner_id)
    ca = sa.card_ref.card if sa.card_ref else None
    cb = sb.card_ref.card if sb.card_ref else None
    if not ca or not cb:
        if a.alive and ca: _resolve_solo(bus, rng, entities, sa, b)
        if b.alive and cb: _resolve_solo(bus, rng, entities, sb, a)
        return

    ia = 0; ib = 0
    while (ia < len(ca.dice) or ib < len(cb.dice)) and a.alive and b.alive:
        da = ca.dice[ia] if ia < len(ca.dice) else None
        db = cb.dice[ib] if ib < len(cb.dice) else None
        if da and db and da.type == "atk" and db.type == "atk":
            ra = rng.randint(da.min, da.max)
            rb = rng.randint(db.min, db.max)
            bus.emit("log", msg=f"[Clash] {a.name} {ra} vs {b.name} {rb}")
            if ra > rb:
                _apply_damage(bus, a, b, ra, da.attr); ib += 1
            elif rb > ra:
                _apply_damage(bus, b, a, rb, db.attr); ia += 1
            else:
                ia += 1; ib += 1
        else:
            if da:
                _interpret_solo_die(bus, rng, a, b, da); ia += 1
            if b.alive and db:
                _interpret_solo_die(bus, rng, b, a, db); ib += 1

def _resolve_solo(bus: EventBus, rng: Random, entities: list[Entity], slot: TimelineSlot, target: Entity):
    user = _ent(entities, slot.owner_id)
    if not slot.card_ref or not user.alive or not target.alive:
        return
    card = slot.card_ref.card
    bus.emit("log", msg=f"[Solo] {user.name} uses {card.name} -> {target.name}")
    for d in card.dice:
        if not user.alive or not target.alive: break
        _interpret_solo_die(bus, rng, user, target, d)

def _interpret_solo_die(bus: EventBus, rng: Random, src: Entity, tgt: Entity, d: DiceSpec):
    if not src.alive: return
    roll = rng.randint(d.min, d.max)
    if d.type == "atk":
        if tgt.alive:
            _apply_damage(bus, src, tgt, roll, d.attr)
    elif d.type == "def":
        old = src.stagger
        src.stagger = min(src.stagger_max, src.stagger + roll)
        bus.emit("log", msg=f"[Def] {src.name} guard +{roll} (stagger {old}->{src.stagger})")
    else:
        old = src.light
        src.light = min(src.light_max, src.light + 1)
        bus.emit("log", msg=f"[Boost] {src.name} light {old}->{src.light}")

def _apply_damage(bus: EventBus, src: Entity, tgt: Entity, raw: int, attr: str):
    if not tgt.alive: return
    mult = tgt.resist.get(attr, 1.0)
    dmg = max(0, int(raw * mult))
    old = tgt.hp
    tgt.hp = max(0, tgt.hp - dmg)
    bus.emit("log", msg=f"[DMG] {src.name} → {tgt.name}: {raw}×{mult:.2f} = {dmg}  (HP {old}->{tgt.hp})")

def _ent(entities: list[Entity], ent_id: str) -> Entity:
    for e in entities:
        if e.id == ent_id:
            return e
    raise KeyError(ent_id)

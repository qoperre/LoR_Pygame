from __future__ import annotations
from dataclasses import dataclass, field
from typing import Literal, Optional

DiceType = Literal["atk","def","boost"]

@dataclass
class DiceSpec:
    type: DiceType
    min: int
    max: int
    attr: str = "slash"

@dataclass
class Card:
    id: str
    name: str
    cost: int
    dice: list[DiceSpec]
    keywords: set[str] = field(default_factory=set)

@dataclass
class CardRef:
    card: Card

@dataclass
class Deck:
    cards: list[CardRef] = field(default_factory=list)

    def draw(self, n: int) -> list[CardRef]:
        take = self.cards[:n]
        self.cards = self.cards[n:]
        return take

@dataclass
class Hand:
    cards: list[CardRef] = field(default_factory=list)

@dataclass
class Pile:
    cards: list[CardRef] = field(default_factory=list)

@dataclass
class Entity:
    id: str
    name: str
    team: Literal["ally","enemy"]
    hp_max: int
    stagger_max: int
    light_max: int
    speed_dice_count: int
    resist: dict[str,float]
    deck: Deck
    hand: Hand
    discard: Pile
    exhaust: Pile
    portrait: str | None = None 
    hp: int = 0
    stagger: int = 0
    light: int = 0
    is_staggered: bool = False

    def __post_init__(self):
        self.hp = self.hp_max
        self.stagger = self.stagger_max
        self.light = min(1, self.light_max)

    @property
    def alive(self) -> bool:
        return self.hp > 0

@dataclass
class TimelineSlot:
    slot_id: str
    owner_id: str
    speed_value: int
    card_ref: Optional[CardRef] = None
    target_ref: Optional[dict] = None
    locked: bool = False
    matched_with: Optional[str] = None
    reservation: Literal["idle","clash","solo"] = "idle"
    resolved: bool = False          # ← 해석 완료 여부
    cancelled: bool = False
    reserved_cost: int = 0          # ← 장착 시 선차감 코스트(환불용)

@dataclass
class ResolvePlan:
    pairs: list[tuple[str,str]] = field(default_factory=list)
    solos: list[tuple[str,str]] = field(default_factory=list)  # (slot_id, target_entity_id)

import json
from typing import Tuple
from ..battle.models import Card, DiceSpec, CardRef, Deck, Hand, Pile, Entity

def load_cards(path: str) -> dict[str, Card]:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    cards: dict[str, Card] = {}
    for c in data["cards"]:
        dice = [DiceSpec(**d) for d in c["dice"]]
        cards[c["id"]] = Card(
            id=c["id"], name=c["name"], cost=c.get("cost", 0),
            dice=dice, keywords=set(c.get("keywords", []))
        )
    return cards

def load_characters(path: str, cards: dict[str, Card]) -> Tuple[list[Entity], list[Entity]]:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    allies = []; enemies = []
    for e in data["entities"]:
        deck_refs = [CardRef(cards[cid]) for cid in e["deck"]]
        ent = Entity(
            id=e["id"], name=e["name"], team=e["team"],
            hp_max=e["hp_max"], stagger_max=e["stagger_max"],
            light_max=e["light_max"], speed_dice_count=e["speed_dice_count"],
            resist=e["resist"],
            deck=Deck(deck_refs[:]), hand=Hand([]), discard=Pile([]), exhaust=Pile([]),
            portrait=e.get("portrait")
        )
        if e["team"] == "ally": allies.append(ent)
        else: enemies.append(ent)
    return allies, enemies

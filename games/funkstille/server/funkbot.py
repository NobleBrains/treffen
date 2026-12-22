"""Computer-Stationen für „Funkstille“.

Der Computer bekommt nur die Ansicht seines eigenen Platzes (`FunkRules.view`), also genau das, was ein Mensch dort
sieht: Karte, Steine, Liste der möglichen Hinweise und den eigenen Hinweis. Er kann deshalb nicht schummeln.

Er führt Buch, welche Hinweise bei jeder Station noch möglich sind. Schwächere Stufen übersehen einen Teil der Steine
(immer dieselben, sonst wirkten sie sprunghaft).
"""
import math
import random
from typing import Dict, List, Optional

from landkarte import INDEX, NAMES, distance, masks

OVERLOOK = {0: 0.6, 1: 0.3, 2: 0.0}              # leicht, normal, schwer


def _entropy(p: float) -> float:
    return 0.0 if p <= 0 or p >= 1 else -(p * math.log2(p) + (1 - p) * math.log2(1 - p))


def possible(view: dict, station: int, overlook: float = 0.0, me: Optional[int] = None) -> List[str]:
    """Hinweise, die zu den Steinen einer Station passen."""
    ms, yes, no = masks(view["map"]), 0, 0
    for f, st in view["stones"].items():
        v = st.get(str(station))
        if v is None:
            continue
        if overlook and random.Random(f"{view['map']['land']}{f}{station}{me}").random() < overlook:
            continue
        if v:
            yes |= 1 << INDEX[f]
        else:
            no |= 1 << INDEX[f]
    left = [c for c in view["clues"] if not (yes & ~ms[c]) and not (no & ms[c])]
    return left or list(view["clues"])


class Mind:
    def __init__(self, view: dict, seat: int, level: int):
        self.v, self.seat = view, seat
        self.ms = masks(view["map"])
        self.own = self.ms[view["own"]]
        self.others = [s for s in view["stations"] if s != seat]
        self.p: Dict[int, List[float]] = {}
        for s in self.others:
            cs = [c for c in possible(view, s, OVERLOOK[level], seat) if c != view["own"]] or list(view["clues"])
            self.p[s] = [sum(self.ms[c] >> i & 1 for c in cs) / len(cs) for i in range(len(NAMES))]
        self.dead = {f for f, st in view["stones"].items() if 0 in st.values()}

    def chance(self, station: int, field: str) -> float:
        if station == self.seat:                             # nur noch die eigene Antwort fehlt
            return float(self.fits(field))
        v = self.v["stones"].get(field, {}).get(str(station))
        return float(v) if v is not None else self.p[station][INDEX[field]]

    def fits(self, field: str) -> bool:
        return bool(self.own >> INDEX[field] & 1)

    def hope(self, field: str) -> float:
        """Wie wahrscheinlich liegt die Sonde hier?"""
        if field in self.dead or not self.fits(field):
            return 0.0
        return math.prod(self.chance(s, field) for s in self.others)

    def news(self, field: str) -> float:
        """Wie viel erfahre ich hier höchstens beim ersten Funkspruch?"""
        st = self.v["stones"].get(field, {})
        return max((_entropy(self.chance(s, field)) for s in self.others if str(s) not in st), default=0.0)


def choose(view: dict, seat: int, level: int, actions: List[dict]) -> Optional[dict]:
    if not actions:
        return None
    mind = Mind(view, seat, level)
    if view["phase"] == "reveal":
        return _reveal(mind, actions)
    calls = [a for a in actions if a["type"] == "call"]
    drives = [a for a in actions if a["type"] == "move"]
    stop = next((a for a in actions if a["type"] == "pass"), None)
    here = view["wagons"][str(seat)]
    if drives and not (calls and calls[0]["to"] == seat and mind.fits(here)):     # sonst steht der Wagen schon richtig
        hope = {f: mind.hope(f) for f in NAMES}
        total = sum(hope.values()) or 1.0
        best = sorted(hope, key=hope.get, reverse=True)[:6]

        def worth(f):
            pull = max((hope[b] / total * 0.75 ** distance(f, b) for b in best), default=0)
            return 3.0 * hope[f] / total + 0.8 * mind.news(f) + 1.2 * pull + random.random() * 0.02
        top = max(drives, key=lambda a: worth(a["to"]))
        if not calls or worth(top["to"]) > worth(here) + 0.02:
            return top
    if calls and calls[0]["to"] == seat and mind.fits(here):
        return calls[0]
    if stop:                                                  # schon gefunkt: Reserveakkus sind für gute Aussichten da
        p = max((mind.chance(a["to"], here) for a in calls), default=0)
        if not calls or p < 0.5 or mind.hope(here) < 0.2:
            return stop
        return max(calls, key=lambda a: (mind.chance(a["to"], here), random.random()))
    return max(calls, key=lambda a: (_entropy(mind.chance(a["to"], here)), random.random()))


def _reveal(mind: Mind, actions: List[dict]) -> dict:
    """Ein Feld ausschließen, das möglichst wenig über den eigenen Hinweis verrät."""
    mine = possible(mind.v, mind.seat)

    def left(a):
        i = INDEX[a["at"]]
        return sum(not (mind.ms[c] >> i & 1) for c in mine)
    return max(actions, key=lambda a: (left(a), random.random()))

"""Hochland-Karte, Hinweise und Rätsel für „Funkstille“ – reine Rechnung, ohne Spieltisch.

Karte: Sechseck aus 91 Sechseck-Feldern (Radius 5). Reihe A liegt hinten (Norden), K vorn (Süden), Nummern von links.
Jede Partie bekommt eine neue Karte: fünf Landschaften, drei Arten von Bauwerken, zwei Zonen (Nebel, Funkloch).

Ein **Hinweis** ist eine wahre Aussage über das Feld der Sonde. Intern ist er eine Bitmaske: Bit i = Feld i passt.
Ein **Rätsel** ist eine Karte + ein Hinweis je Station, sodass genau ein Feld zu allen passt und kein Hinweis
überflüssig ist (ohne ihn blieben mindestens drei Felder, bei sechs Stationen zwei).

Alles ist einfach speicherbar: Karte = {"land": 91 Buchstaben, "marks": {art: [felder]}, "zones": {art: [felder]}}.
"""
import itertools
import random
from functools import lru_cache
from typing import Dict, List, Optional, Tuple

RADIUS = 5
AXIAL: List[Tuple[int, int]] = [(q, r) for r in range(-RADIUS, RADIUS + 1)
                                for q in range(max(-RADIUS, -r - RADIUS), min(RADIUS, -r + RADIUS) + 1)]


def _name(q: int, r: int) -> str:
    return f"{'ABCDEFGHIJK'[r + RADIUS]}{q - max(-RADIUS, -r - RADIUS) + 1}"


NAMES: List[str] = [_name(q, r) for q, r in AXIAL]
INDEX: Dict[str, int] = {n: i for i, n in enumerate(NAMES)}
N = len(NAMES)
ALL = (1 << N) - 1


def _dist(a: Tuple[int, int], b: Tuple[int, int]) -> int:
    dq, dr = a[0] - b[0], a[1] - b[1]
    return max(abs(dq), abs(dr), abs(dq + dr))


DIST: List[List[int]] = [[_dist(a, b) for b in AXIAL] for a in AXIAL]
NEIGHBORS: List[List[int]] = [[j for j in range(N) if DIST[i][j] == 1] for i in range(N)]
WITHIN: List[List[int]] = [[sum(1 << j for j in range(N) if DIST[i][j] <= k) for k in range(2 * RADIUS + 1)] for i in range(N)]
EDGE: List[int] = [RADIUS - max(abs(q), abs(r), abs(q + r)) for q, r in AXIAL]      # Abstand zum Kartenrand
LINES: List[int] = [sum(1 << j for j, (q, r) in enumerate(AXIAL) if q == a or r == b or q + r == a + b) for a, b in AXIAL]


def distance(a: str, b: str) -> int:
    return DIST[INDEX[a]][INDEX[b]]


def path(a: str, b: str) -> List[str]:
    """Weg von a nach b, Feld für Feld (ohne a), möglichst gerade."""
    i, j, out = INDEX[a], INDEX[b], []
    (q0, r0), (q1, r1) = AXIAL[i], AXIAL[j]
    n = DIST[i][j]
    while i != j:
        t = (len(out) + 1) / n
        q, r = q0 + (q1 - q0) * t, r0 + (r1 - r0) * t
        i = min((k for k in NEIGHBORS[i] if DIST[k][j] == DIST[i][j] - 1),
                key=lambda k: ((AXIAL[k][0] - q) ** 2 + (AXIAL[k][1] - r) ** 2 + (AXIAL[k][0] - q) * (AXIAL[k][1] - r), k))
        out.append(NAMES[i])
    return out


# ---------- Karte ----------
LANDS: Dict[str, str] = {"S": "Salzsee", "N": "Nadelwald", "G": "Geröll", "M": "Hochmoor", "E": "Gletscher"}
MARKS: Dict[str, Tuple[str, int]] = {"mast": ("Sendemast", 3), "rad": ("Windrad", 3), "warte": ("Sternwarte", 2)}
ZONES: Dict[str, Tuple[str, int]] = {"nebel": ("Nebel", 9), "loch": ("Funkloch", 8)}


def make_map(rng: random.Random) -> dict:
    """Zufällige Karte: Landschaften wachsen aus je drei Keimen, Bauwerke stehen auseinander, Zonen sind zusammenhängend."""
    land: List[Optional[str]] = [None] * N
    seeds = _spread(rng, 15, 2)
    for i, s in enumerate(seeds):
        land[s] = "SNGME"[i % 5]
    front = list(seeds)
    while front:
        i = rng.choice(front)
        free = [j for j in NEIGHBORS[i] if land[j] is None]
        if not free:
            front.remove(i)
            continue
        j = rng.choice(free)
        land[j] = land[i]
        front.append(j)
    spots = _spread(rng, sum(n for _, n in MARKS.values()), 2)
    marks, at = {}, 0
    for k, (_, n) in MARKS.items():
        marks[k] = sorted(NAMES[i] for i in spots[at:at + n])
        at += n
    zones, taken = {}, set()
    for k, (_, n) in ZONES.items():
        blob = _blob(rng, n, taken)
        taken |= blob | {j for i in blob for j in NEIGHBORS[i]}
        zones[k] = sorted(NAMES[i] for i in blob)
    return {"land": "".join(x or "S" for x in land), "marks": marks, "zones": zones}


def _spread(rng: random.Random, n: int, gap: int) -> List[int]:
    """n Felder, paarweise mindestens `gap` auseinander (gelingt es nicht, etwas enger)."""
    out: List[int] = []
    for i in rng.sample(range(N), N):
        if len(out) < n and all(DIST[i][j] >= gap for j in out):
            out.append(i)
    rest = [i for i in rng.sample(range(N), N) if i not in out]
    return out + rest[:n - len(out)]


def _blob(rng: random.Random, n: int, taken: set) -> set:
    start = [i for i in range(N) if i not in taken and EDGE[i] >= 1]
    for _ in range(40):
        blob = {rng.choice(start)}
        while len(blob) < n:
            # lieber Nachbarn, die schon an mehreren Feldern der Zone liegen: rundliche Form
            edge = [j for i in blob for j in NEIGHBORS[i] if j not in blob and j not in taken]
            if not edge:
                break
            blob.add(rng.choice(edge))
        if len(blob) == n:
            return blob
    return blob


# ---------- Hinweise ----------
def _catalog() -> Dict[str, dict]:
    """Alle Hinweise, die es im Spiel gibt: id → {family, title, text, icon}. Reihenfolge = Reihenfolge im Notizblock."""
    c: Dict[str, dict] = {}

    def add(cid, family, title, text, icon):
        c[cid] = {"family": family, "title": title, "text": text, "icon": icon}

    for a, b in itertools.combinations(LANDS, 2):
        add(f"land:{a}{b}", "Landschaft", f"{LANDS[a]} / {LANDS[b]}", f"Sie liegt auf {LANDS[a]} oder {LANDS[b]}.", "🗺️")
    for a, name in LANDS.items():
        add(f"nah:{a}", "Nähe zur Landschaft", f"Bei {name}", f"Sie liegt auf {name} oder direkt daneben.", "🥾")
    icons = {"mast": "📡", "rad": "🌬️", "warte": "🔭"}
    ein = {"mast": "einem Sendemast", "rad": "einem Windrad", "warte": "einer Sternwarte"}
    for k, (name, _) in MARKS.items():
        for d in (2, 3):
            add(f"um:{k}:{d}", "Bauwerke", f"{name} ≤ {d}", f"Bis zu {ein[k]} sind es höchstens {d} Felder.", icons[k])
    for k, (name, _) in MARKS.items():
        add(f"sicht:{k}", "Sichtlinie", f"Sicht: {name}", f"Sie liegt in gerader Linie zu {ein[k]}.", icons[k])
    for a, b in itertools.permutations(MARKS, 2):
        add(f"naeher:{a}:{b}", "Vergleich", f"{MARKS[a][0]} vor {MARKS[b][0]}",
            f"Sie liegt näher an {ein[a]} als an {ein[b]}.", icons[a])
    for k, (name, _) in ZONES.items():
        for d in (1, 2):
            add(f"zone:{k}:{d}", "Zonen", f"{name} ≤ {d}",
                f"Bis zum {name} {'ist es höchstens 1 Feld' if d == 1 else 'sind es höchstens 2 Felder'} – oder sie liegt darin.",
                "🌫️" if k == "nebel" else "📵")
    add("rand", "Lage", "Am Rand", "Sie liegt am Kartenrand oder ein Feld davor.", "🧭")
    add("mitte", "Lage", "Im Inneren", "Bis zum Kartenrand sind es mindestens 2 Felder.", "🧭")
    for k, name in (("nord", "Norden"), ("sued", "Süden"), ("west", "Westen"), ("ost", "Osten")):
        add(k, "Lage", f"Im {name}", f"Sie liegt in der Hälfte im {name} (ohne die Mittellinie).", "🧭")
    add("bunt", "Umgebung", "Buntes Umland", "Feld und Nachbarn zeigen mindestens 3 Landschaften.", "🧩")
    add("ruhig", "Umgebung", "Ruhiges Umland", "Mindestens 4 Nachbarn haben dieselbe Landschaft wie ihr Feld.", "🧩")
    for cid, x in list(c.items()):
        c["!" + cid] = {"family": "Verneint", "title": f"Nicht: {x['title']}", "text": f"Das stimmt nicht: „{x['text']}“", "icon": "🚫"}
    return c


CLUES: Dict[str, dict] = _catalog()
#: So viele Felder muss ein Hinweis treffen, damit er weder verrät noch nutzlos ist
MIN_FIELDS, MAX_FIELDS, MAX_FIELDS_NOT = 18, 56, 66


def map_key(m: dict) -> str:
    return m["land"] + "|" + ";".join(f"{k}={','.join(v)}" for part in ("marks", "zones") for k, v in sorted(m[part].items()))


def masks(m: dict) -> Dict[str, int]:
    """Hinweis → Bitmaske der passenden Felder auf dieser Karte (alle Hinweise des Katalogs, auch verneinte)."""
    return _masks(map_key(m))


@lru_cache(maxsize=256)
def _masks(key: str) -> Dict[str, int]:
    land, rest = key.split("|")
    sets = {k: [INDEX[f] for f in v.split(",")] for k, v in (p.split("=") for p in rest.split(";"))}
    by_land = {a: sum(1 << i for i in range(N) if land[i] == a) for a in LANDS}

    def near(src, d):
        out = 0
        for i in src:
            out |= WITHIN[i][d]
        return out

    def where(test):
        return sum(1 << i for i in range(N) if test(i))

    def gap(i, k):
        return min(DIST[i][j] for j in sets[k])

    out: Dict[str, int] = {}
    for cid in CLUES:
        if cid.startswith("!"):
            continue
        kind, *a = cid.split(":")
        if kind == "land":
            v = by_land[a[0][0]] | by_land[a[0][1]]
        elif kind == "nah":
            v = near([i for i in range(N) if land[i] == a[0]], 1)
        elif kind in ("um", "zone"):
            v = near(sets[a[0]], int(a[1]))
        elif kind == "sicht":
            v = 0
            for i in sets[a[0]]:
                v |= LINES[i]
        elif kind == "naeher":
            v = where(lambda i: gap(i, a[0]) < gap(i, a[1]))
        elif kind == "rand":
            v = where(lambda i: EDGE[i] <= 1)
        elif kind == "mitte":
            v = where(lambda i: EDGE[i] >= 2)
        elif kind in ("nord", "sued"):
            v = where(lambda i: AXIAL[i][1] < 0 if kind == "nord" else AXIAL[i][1] > 0)
        elif kind in ("west", "ost"):
            v = where(lambda i: 2 * AXIAL[i][0] + AXIAL[i][1] < 0 if kind == "west" else 2 * AXIAL[i][0] + AXIAL[i][1] > 0)
        elif kind == "bunt":
            v = where(lambda i: len({land[j] for j in NEIGHBORS[i]} | {land[i]}) >= 3)
        else:                                            # ruhig
            v = where(lambda i: sum(land[j] == land[i] for j in NEIGHBORS[i]) >= 4)
        out[cid] = v
        out["!" + cid] = ALL & ~v
    return out


def usable(m: dict, negated: bool = False) -> List[str]:
    """Hinweise, die auf dieser Karte vorkommen können – diese Liste kennen alle (Notizblock)."""
    ms = masks(m)
    return [c for c in CLUES if (negated or not c.startswith("!"))
            and MIN_FIELDS <= ms[c].bit_count() <= (MAX_FIELDS_NOT if c.startswith("!") else MAX_FIELDS)]


# ---------- Rätsel ----------
def _base(cid: str) -> str:
    return cid.lstrip("!").split(":")[0]


def find_puzzle(n: int, seed: int, negated: bool = False, maps: int = 12, tries: int = 1500) -> Optional[dict]:
    """Rätsel für n Stationen aus einer Startzahl – immer dasselbe Ergebnis, begrenzte Rechenzeit, None = keins gefunden."""
    rng = random.Random(seed)
    for _ in range(maps):
        m = make_map(rng)
        ms, names = masks(m), usable(m, negated)
        if len(names) < n + 4:
            continue
        for _ in range(tries):
            pick = rng.sample(names, n)
            inter = ALL
            for c in pick:
                inter &= ms[c]
            if inter == 0 or inter & (inter - 1):
                continue
            kinds = [_base(c) for c in pick]
            if any(kinds.count(k) > 2 for k in kinds):
                continue
            if all(_without(ms, pick, c).bit_count() >= (3 if n < 6 else 2) for c in pick):
                return {"map": m, "clues": pick, "goal": NAMES[inter.bit_length() - 1]}
    return None


def _without(ms: Dict[str, int], pick: List[str], skip: str) -> int:
    v = ALL
    for c in pick:
        if c != skip:
            v &= ms[c]
    return v


#: Notvorrat, falls der Zufall einmal nichts findet (geprüft in tests/test_landkarte.py)
FALLBACK_SEEDS = {n: 1 for n in range(3, 7)}


def new_puzzle(n: int, rng: random.Random, negated: bool = False) -> dict:
    """Neues Rätsel für n Stationen (3–6)."""
    for _ in range(6):
        p = find_puzzle(n, rng.getrandbits(48), negated)
        if p:
            return p
    p = find_puzzle(n, FALLBACK_SEEDS[n], negated, maps=400)
    if not p:
        raise RuntimeError(f"Kein Rätsel für {n} Stationen gefunden")
    return p

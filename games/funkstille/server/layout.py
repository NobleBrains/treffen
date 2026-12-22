"""Tisch für „Funkstille“: Karte in der Mitte, vor jedem Platz ein Funkgerät und die eigene Hinweiskarte.

Felder:  A1 … K6   91 Sechseck-Felder der Karte (server/landkarte.py)
         radio-<p> Funkgerät eines Platzes (antippen = anfunken)
         hand-<p>  Hinweiskarte eines Platzes (nur er sieht sie)
         box       Schachtel für alles, was nicht mitspielt
Figuren: wagen-<p> Messwagen, clue-<p> Hinweiskarte. Signal und Rauschen zeichnet der Client aus dem Spielstand.
Die Landschaft wechselt je Partie und steht deshalb im Spielstand (`play.map`), nicht hier.
"""
import math

from landkarte import AXIAL, CLUES, LANDS, MARKS, NAMES, ZONES
from tabletop_server.boards import layout
from tabletop_server.cards import zone
from tabletop_server.seating import seating

SPACING = 0.84
SEAT_NAMES = ["Rot", "Blau", "Gelb", "Lila", "Orange", "Türkis"]
SEAT_COLORS = ["#e0483e", "#2f6fe0", "#f4c22b", "#9a4fd0", "#f28a1e", "#12b3a6"]
HAND_INSET, HAND_RIGHT = 1.75, -2.5       # links neben dem Namensschild
RADIO_CORNER = (4.75, 3.65)      # freie Ecken neben dem Sechseck: auch am Handy im Bild
RADIO_RIGHT = 1.95               # sitzt schon jemand anderes näher an der Ecke: rechts neben der eigenen Karte
SEATING = {4: seating(4), 6: seating(6)}


def hex_xz(q: int, r: int):
    return round(SPACING * (q + r / 2), 4), round(SPACING * r * math.sqrt(3) / 2, 4)


def radio_spots(seats: int):
    """Jedes Funkgerät steht in der Ecke rechts vom eigenen Platz; Plätze in der Tischmitte behalten es bei sich."""
    out = []
    for s in range(seats):
        a, x = SEATING[seats].angle(s), SEATING[seats].spots[s]["x"]
        if seats == 6 and abs(x) < 1:
            out.append(SEATING[seats].at(s, 1.45, RADIO_RIGHT))
            continue
        # vorn → rechts vorn, links → links vorn, hinten → links hinten, rechts → rechts hinten
        sx, sz = {0: (1, 1), 90: (-1, 1), 180: (-1, -1), 270: (1, -1)}[round(a) % 360]
        if seats == 6:
            sx = 1 if x > 0 else -1
        out.append((sx * RADIO_CORNER[0], sz * RADIO_CORNER[1]))
    return out


def build_layout(seats: int) -> dict:
    sit = SEATING[seats]
    fields, radios = {}, radio_spots(seats)
    for name, (q, r) in zip(NAMES, AXIAL):
        x, z = hex_xz(q, r)
        fields[name] = {"x": x, "z": z, "kind": "hex", "q": q, "r": SPACING / 2, "share": True}
    for s in range(seats):
        x, z = sit.at(s, HAND_INSET, HAND_RIGHT)
        fields[f"hand-{s}"] = zone(x, z, "hand", owner=s, angle=sit.angle(s))
        x, z = radios[s]
        fields[f"radio-{s}"] = {"x": x, "z": z, "kind": "radio", "r": 0.75, "angle": sit.angle(s), "owner": s, "hidden": True}
    fields["box"] = {"x": 0.0, "z": -40.0, "kind": "box", "hidden": True}        # außer Sicht
    pieces = {}
    for s in range(seats):
        pieces[f"wagen-{s}"] = {"kind": "wagen", "seat": s, "color": SEAT_COLORS[s], "field": "box"}
        pieces[f"clue-{s}"] = {"kind": "card", "seat": None, "field": "box", "order": s}
    out = layout(fields, pieces, spacing=SPACING, kind="funkstille", size=round(SPACING * 11 + 0.9, 3), inspect=True,
                 lands=LANDS, marks={k: v[0] for k, v in MARKS.items()}, zones={k: v[0] for k, v in ZONES.items()})
    out["cards"] = {cid: {"title": c["title"], "text": c["text"], "icon": c["icon"], "family": c["family"]}
                    for cid, c in CLUES.items()}
    out["card_back"] = {"color": "#17384a", "pattern": "#6fc3d1"}
    return out


LAYOUTS = {n: build_layout(n) for n in SEATING}


def start_field(seats: int, seat: int, taken=()) -> str:
    """Randfeld, das dem Platz am nächsten liegt: dort startet sein Messwagen."""
    sit = SEATING[seats].spots[seat]
    rim = [(n, a) for n, a in zip(NAMES, AXIAL) if max(abs(a[0]), abs(a[1]), abs(a[0] + a[1])) == 5 and n not in taken]
    return min(rim, key=lambda x: (round(math.dist(hex_xz(*x[1]), (sit["x"], sit["z"])), 3), x[0]))[0]

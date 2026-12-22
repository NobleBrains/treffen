"""Regeln von „Funkstille“, Geheimhaltung, Computer, zweite Runde + Pflicht-Prüfung.

    python -I games/funkstille/tests/test_rules.py
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "packages" / "tabletop-server"))
sys.path.insert(0, str(ROOT / "games" / "funkstille" / "server"))
from tabletop_server.conformance import check_game  # noqa: E402
from tabletop_server.rooms import Room  # noqa: E402
from landkarte import NAMES, distance  # noqa: E402
from layout import LAYOUTS, SEATING  # noqa: E402
from main import GAME  # noqa: E402

fails = []


def ok(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond:
        fails.append(msg)


def fresh(n=3, bots=0, level=None, **settings):
    r = Room("F", GAME)
    for i in range(n - bots):
        r.join(f"m{i}", f"M{i}", False)
    for s in range(n - bots, n):
        r.add_bot("m0", s)
    if level is not None:
        settings["bots"] = level
    if settings:
        r.set_settings("m0", settings)
    r.start("m0")
    return r


def fits(r, s, f):
    return r.rules._fits(r.game, s, f)


def park(r, seat, field):
    r.game.update(turn=seat, phase="drive", called=0)
    r.pieces[f"wagen-{seat}"]["field"] = field


def find(r, test):
    return next((f for f in NAMES if f not in r.game["stones"] and test(f)), None)


def table(test, **kw):
    """Neue Partien, bis es ein Feld mit der gewünschten Lage gibt."""
    for _ in range(200):
        r = fresh(**kw)
        f = find(r, lambda x: test(r, x))
        if f:
            return r, f
    raise AssertionError("Lage nicht gefunden")


print("== Tisch ==")
for n, lay in LAYOUTS.items():
    fs = lay["fields"]
    half_w, half_d = SEATING[n].width / 2, SEATING[n].depth / 2
    radios = [fs[f"radio-{s}"] for s in range(n)]
    ok(all(math.dist((a["x"], a["z"]), (fs[h]["x"], fs[h]["z"])) > 1.1 for a in radios for h in NAMES), f"{n} Plätze: Funkgeräte stehen neben der Karte")
    ok(all(math.dist((a["x"], a["z"]), (b["x"], b["z"])) > 1.4 for i, a in enumerate(radios) for b in radios[:i]), "… und nicht ineinander")
    ok(all(math.dist((a["x"], a["z"]), (fs[f"hand-{s}"]["x"], fs[f"hand-{s}"]["z"])) > 1.0 for a in radios for s in range(n)), "… und nicht auf Handkarten")
    ok(all(math.dist((fs[f"hand-{s}"]["x"], fs[f"hand-{s}"]["z"]), (p["x"], p["z"])) > 2.4 for s in range(n) for p in SEATING[n].spots),
       "Hinweiskarten verdecken kein Namensschild")
    ok(all(abs(f["x"]) < half_w and abs(f["z"]) < half_d for k, f in fs.items() if k != "box"), "alles liegt auf dem Tisch")

print("== Aufbau ==")
r = fresh(3)
g = r.game
ok(g["stations"] == [0, 1, 2] and len({r.rules.wagon(r, s) for s in range(3)}) == 3, "drei Stationen, jeder Wagen auf eigenem Feld")
ok(all(fits(r, s, g["goal"]) for s in range(3)), "die Sonde passt zu allen Tatsachen")
ok(len(g["stones"]) == 3 and not any(1 in st.values() for st in g["stones"].values()), "je ein Feld vorab ausgeschlossen")
ok(all(not fits(r, int(s), f) for f, st in g["stones"].items() for s in st), "… und zu Recht")
two = fresh(2)
ok(len(two.game["stations"]) == 3 and two.game["seats"] == [0, 1], "zu zweit gibt es eine automatische Station")
auto = next(s for s in two.game["stations"] if s not in two.game["seats"])
ok(all(not two.visible_to(f"clue-{auto}", s) for s in (0, 1, auto, None)), "ihre Karte sieht niemand")

print("== Fahren und Funken ==")
r, f = table(lambda r, f: fits(r, 1, f) and not fits(r, 2, f))
park(r, 0, f)
acts = r.rules.actions(r, 0)
ok(all(distance(f, a["to"]) <= 3 for a in acts if a["type"] == "move"), "höchstens 3 Felder weit")
ok(not r.act("m1", {"type": "call", "to": 0}), "wer nicht dran ist, kann nicht funken")
ok(not r.act("m0", {"type": "pass"}), "ohne Funkspruch kein Zugende")
ok(r.act("m0", {"type": "call", "to": 1}) and r.game["stones"][f] == {"1": 1} and r.game["turn"] == 0, "Signal → man bleibt dran")
ok(not any(a["type"] == "move" for a in r.rules.actions(r, 0)), "nach dem Funken nicht mehr fahren")
ok(r.act("m0", {"type": "call", "to": 2}) and r.game["phase"] == "reveal" and r.game["reserve"]["0"] == 0, "Weiterfunken kostet einen Reserveakku, Rauschen → Preis")
wrong = find(r, lambda x: fits(r, 0, x))
ok(not r.act("m0", {"type": "reveal", "at": wrong}), "passendes Feld lässt sich nicht ausschließen")
right = find(r, lambda x: not fits(r, 0, x))
ok(r.act("m0", {"type": "reveal", "at": right}) and r.game["turn"] == 1 and r.game["stones"][right] == {"0": 0}, "Feld ausgeschlossen → der Nächste")
ok(f not in r.rules._targets(r, 1), "auf Rauschen fährt niemand mehr")

r, f = table(lambda r, f: fits(r, 1, f) and not fits(r, 0, f), reserve=0)
park(r, 0, f)
r.act("m0", {"type": "call", "to": 1})
ok(r.game["turn"] == 1, "ohne Reserveakku endet der Zug nach dem Signal")
r, f = table(lambda r, f: fits(r, 1, f) and fits(r, 2, f) and not fits(r, 0, f))
park(r, 0, f)
r.act("m0", {"type": "call", "to": 1})
r.act("m0", {"type": "call", "to": 2})
ok(r.game["stones"][f] == {"1": 1, "2": 1, "0": 0} and r.game["turn"] == 1 and r.status == "playing", "Bluff: eigene Station rauscht, Zug vorbei")
r = fresh(3)
f = r.game["goal"]
park(r, 0, f)
r.act("m0", {"type": "call", "to": 1})
end = r.act("m0", {"type": "call", "to": 2})
ok(r.status == "finished" and r.game["result"]["winners"] == [0], "alle geben Signal → gefunden")
ok(all(r.state(None)["pieces"][f"clue-{s}"].get("show") == r.game["own"][str(s)] for s in range(3)), "am Ende liegen alle Hinweise offen")
r = fresh(3)
r.game["stones"][r.game["goal"]] = {"1": 1, "2": 1}
near = next(x for x in NAMES if distance(x, r.game["goal"]) == 1)
park(r, 0, near)
r.grab("m0", "wagen-0")
r.drop("m0", "wagen-0", r.game["goal"])
ok(r.status == "finished", "fehlt nur die eigene Antwort, reicht das Hinfahren")
r = fresh(3)
r.game["stones"][r.game["goal"]] = {"1": 1, "2": 1}
park(r, 0, r.game["goal"])
ok([a["to"] for a in r.rules.actions(r, 0) if a["type"] == "call"] == [0] and r.act("m0", {"type": "call", "to": 0}) and r.status == "finished",
   "… und wer schon dort steht, tippt das eigene Funkgerät an")
r = fresh(3)
for x in NAMES:
    if x != r.game["goal"]:
        r.game["stones"][x] = {"1": 0}
far = max(NAMES, key=lambda x: distance(x, r.game["goal"]))
park(r, 0, far)
ok(r.rules._targets(r, 0) == [r.game["goal"]], "nichts in Reichweite → freie Fahrt")

print("== Geheimhaltung ==")


def leaks(r, msgs=()):
    """Was ein Platz erfährt, darf sich nicht ändern, wenn die anderen Hinweise (bei gleichen Steinen) andere wären."""
    out = []
    for seat in list(range(r.seats)) + [None]:
        st = r.play_state(seat)
        if "goal" in st or "solution" in st:
            out.append(f"{seat}: Lösung")
        if st.get("own") != (r.game["own"][str(seat)] if seat in r.game["seats"] else None):
            out.append(f"{seat}: fremder oder fehlender Hinweis")
        for pid, p in r.state(seat)["pieces"].items():
            if p.get("show") and pid != f"clue-{seat}":
                out.append(f"{seat} sieht {pid}")
    for m in msgs:
        ev = m["event"]
        for mid in list(r.members) + ["gast"]:
            got = r.personalize(m, mid)["event"]
            seat = r.seat_of(mid)
            if got.get("show") and got.get("piece") != f"clue-{seat}":
                out.append(f"{mid} bekommt {got['piece']}")
            play = got.get("play") or {}
            if "solution" in play or play.get("own") != (r.game["own"][str(seat)] if seat is not None else None) and ev["type"] == "GAME_UPDATED":
                out.append(f"{mid}: Ansicht im Ereignis")
        if ev["type"] == "NOTE" and "you" in ev:
            out.append("NOTE.you geht an alle")
    return out


r = Room("L", GAME)
for i in range(3):
    r.join(f"m{i}", f"M{i}", False)
msgs = r.start("m0")
found = leaks(r, msgs)
steps = 0
while r.status == "playing" and steps < 400:
    s = r.game["turn"]
    evs = r.bot_apply(s, r.bot_plan(s))
    steps += 1
    if r.status == "playing":
        found += leaks(r, evs)
ok(not found, f"kein Platz erfährt fremde Hinweise oder das Ziel ({steps} Aktionen) {found[:3]}")
r = fresh(3)
seen = json.dumps(r.play_state(None))
before = {s: json.dumps({k: v for k, v in r.play_state(s).items() if k not in ("own", "moves", "taps")}) for s in range(3)}
r.game["own"] = {s: c for s, c in zip(r.game["own"], reversed(list(r.game["own"].values())))}
r.game["goal"] = "A1"
ok(json.dumps(r.play_state(None)) == seen and all(
    json.dumps({k: v for k, v in r.play_state(s).items() if k not in ("own", "moves", "taps")}) == before[s] for s in range(3)),
   "Ansichten hängen nicht von fremden Hinweisen ab")

print("== Zweite Runde im selben Raum ==")
r = fresh(3)
park(r, 0, r.game["goal"])
r.act("m0", {"type": "call", "to": 1})
r.act("m0", {"type": "call", "to": 2})
r.new_round("m0")
msgs = r.start("m0")
ok(r.status == "playing" and not any(r.pieces[f"clue-{s}"]["up"] for s in range(3)), "Karten liegen wieder verdeckt")
ok(not leaks(r, msgs), "neue Hinweise bleiben geheim")
ok(len(r.game["stones"]) == 3 and r.game["reserve"] == {"0": 1, "1": 1, "2": 1}, "Steine und Akkus zurückgesetzt")

print("== Computer ==")
for n in (2, 3, 4, 5, 6):
    done = 0
    for level in (0, 1, 2):
        r = fresh(n, bots=n - 1, level=level)
        for _ in range(600):
            if r.status != "playing":
                break
            s = r.game["turn"]
            if not r.bot_apply(s, r.bot_plan(s)):
                break
        done += r.status == "finished" and r.game["stones"][r.game["goal"]] == {str(s): 1 for s in r.game["stations"]}
    ok(done == 3, f"{n} Spieler: alle Stufen finden die Sonde")

print("== Pflicht-Prüfung ==")
check_game(GAME, games=6)
check_game(GAME, games=3, settings={"negated": True, "reserve": 0, "start": 3, "reach": 2, "bots": 2})

print("\n" + (f"❌ {len(fails)} Fehler" if fails else "✅ Funkstille-Regeln bestanden"))
sys.exit(1 if fails else 0)

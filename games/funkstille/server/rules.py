"""„Funkstille“ – eine Wettersonde ist im Hochland verstummt. Wer sie zuerst findet, gewinnt.

Jede Station kennt eine wahre Tatsache über das Feld, auf dem die Sonde liegt. Nur ein Feld passt zu allen Tatsachen.

Ein Zug:
  1. Messwagen fahren (höchstens `reach` Felder) oder stehen bleiben. Ziel sind nur Felder ohne Rauschen.
     Gibt es in Reichweite keins mehr, darf man beliebig weit fahren.
  2. Funken: ein anderes Funkgerät antippen. Ein Funkspruch je Zug ist frei, jeder weitere kostet einen Reserveakku
     (`reserve` Stück für die ganze Partie). Die Station antwortet wahrheitsgemäß für das Feld des Wagens:
       Signal   = das Feld passt zu ihrer Tatsache → weiterfunken oder den Zug beenden
       Rauschen = es passt nicht → das Feld ist erledigt, der Zug fast vorbei: Als Preis schließt man selbst ein Feld
                  aus, das nicht zur eigenen Tatsache passt.
  3. Haben alle anderen auf dem Feld Signal gegeben, antwortet von selbst auch die eigene Station.
     Signal → Sonde gefunden, gewonnen. Rauschen → Bluff aufgeflogen, Zug vorbei.

Zu zweit steht am dritten Platz eine automatische Station: Sie antwortet, ist aber nie am Zug.

game (alles einfache Werte, wird als JSON gespeichert):
  seats, stations, turn, phase ("drive" | "call" | "reveal" | "over"), called, round, map, clues, own, goal,
  reserve {"<platz>": Akkus}, stones {feld: {"<platz>": 1 Signal | 0 Rauschen}}, last (zuletzt gefragtes Feld), calls (Funksprüche je Platz), result
Geheim sind `own` und `goal`: `view` zählt deshalb einzeln auf, was hinausgeht.
"""
import random
from typing import List, Optional

import funkbot
from landkarte import INDEX, NAMES, distance, masks, new_puzzle, path, usable
from layout import start_field
from tabletop_server.rules import GameRules

MIN_STATIONS = 3


class FunkRules(GameRules):
    shared_view = False
    action_buttons = True
    min_players = 2
    settings_schema = {
        "reach": {"default": 3, "label": "Reichweite der Messwagen", "min": 2, "max": 6, "hint": "Felder je Zug"},
        "reserve": {"default": 1, "label": "Reserveakkus je Spieler", "min": 0, "max": 6,
                    "hint": "Ein Funkspruch je Zug ist frei, jeder weitere kostet einen Reserveakku. Mehr = kürzere Partie."},
        "start": {"default": 1, "label": "Rauschen zu Beginn", "min": 0, "max": 3,
                  "hint": "So viele Felder schließt jede Station vorab aus. Mehr = kürzere Partie."},
        "negated": {"default": False, "label": "Verneinte Hinweise",
                    "hint": "Schwerer: Tatsachen können auch lauten „Sie liegt nicht …“."},
        "helper": {"default": False, "label": "Mitdenkender Notizblock",
                   "hint": "Streicht unmögliche Hinweise von selbst. Aus: jeder streicht selbst."},
        "bots": {"default": 1, "label": "Computer", "choices": [0, 1, 2],
                 "labels": {"0": "leicht", "1": "normal", "2": "schwer"}},
    }

    # ---------- Aufbau ----------
    def setup(self, room) -> List[dict]:
        rng = random.SystemRandom()
        opt = room.settings()
        seats = sorted(m.seat for m in room.members.values() if m.seat is not None)
        free = [s for s in range(room.seats) if s not in seats]
        stations = sorted(seats + free[:max(0, MIN_STATIONS - len(seats))])
        puzzle = new_puzzle(len(stations), rng, bool(opt.get("negated")))
        own = {str(s): c for s, c in zip(stations, puzzle["clues"])}
        m = puzzle["map"]
        clues, ms = usable(m, bool(opt.get("negated"))), masks(m)
        first = rng.choice(seats)
        room.game = {"seats": seats, "stations": stations, "turn": first, "first": first, "phase": "drive", "called": 0,
                     "round": 1, "map": m, "clues": clues, "own": own, "goal": puzzle["goal"], "stones": {}, "last": None,
                     "calls": {str(s): 0 for s in seats}, "result": None,
                     "reserve": {str(s): int(opt.get("reserve", 1)) for s in seats}}
        events, taken = [], []
        for s in range(room.seats):
            card, wagon = f"clue-{s}", f"wagen-{s}"
            room.pieces[card].pop("face", None)
            if s in stations:
                room.pieces[card]["face"] = own[str(s)]
            events += room.move_piece(card, f"hand-{s}" if s in stations else "box", up=False, reason="deal")
            spot = "box"
            if s in seats:
                spot = start_field(room.seats, s, taken)
                taken.append(spot)
            events += room.move_piece(wagon, spot, reason="reset")
        # Jede Station schließt vorab Felder aus
        for _ in range(int(opt.get("start", 1))):
            for s in stations:
                f = rng.choice([f for f in NAMES if not self._fits(room.game, s, f, ms) and f not in room.game["stones"]
                                and f not in taken])
                self._put(room.game, f, s, 0)
        return events

    # ---------- Hilfen ----------
    @staticmethod
    def _fits(g, station: int, field: str, ms=None) -> bool:
        return bool((ms or masks(g["map"]))[g["own"][str(station)]] >> INDEX[field] & 1)

    @staticmethod
    def _put(g, field: str, station: int, value: int) -> None:
        g["stones"].setdefault(field, {})[str(station)] = value

    @staticmethod
    def dead(g, field: str) -> bool:
        """Auf dem Feld liegt Rauschen – die Sonde ist hier sicher nicht."""
        return 0 in g["stones"].get(field, {}).values()

    @staticmethod
    def wagon(room, seat: int) -> str:
        return room.pieces[f"wagen-{seat}"]["field"]

    def _calls(self, room, seat: int) -> List[dict]:
        """Wen kann ich vom Feld meines Wagens anfunken? Fehlt nur noch die eigene Antwort: die eigene Station."""
        g, f = room.game, self.wagon(room, seat)
        if self.dead(g, f):
            return []
        st = g["stones"].get(f, {})
        others = [s for s in g["stations"] if s != seat and str(s) not in st]
        if others and g["called"] and not g["reserve"][str(seat)]:
            return []
        return [{"type": "call", "to": s} for s in others or [seat]]

    def _targets(self, room, seat: int) -> List[str]:
        g, here = room.game, self.wagon(room, seat)
        live = [f for f in NAMES if f != here and not self.dead(g, f)]
        reach = int(room.settings().get("reach", 3))
        return [f for f in live if distance(here, f) <= reach] or live

    # ---------- API 2 ----------
    def actions(self, room, seat: int) -> List[dict]:
        g = room.game or {}
        if g.get("turn") != seat:
            return []
        if g["phase"] == "reveal":
            ms = masks(g["map"])
            return [{"type": "reveal", "at": f} for f in NAMES if not self.dead(g, f) and not self._fits(g, seat, f, ms)]
        if g["phase"] not in ("drive", "call"):
            return []
        acts = self._calls(room, seat)
        if g["phase"] == "drive":
            acts += [{"type": "move", "piece": f"wagen-{seat}", "to": f, "walk": True} for f in self._targets(room, seat)]
        if g["called"]:
            acts.append({"type": "pass", "label": "Zug beenden"})
        return acts

    def apply(self, room, seat: int, action: dict) -> Optional[List[dict]]:
        t = action.get("type")
        keys = {"move": ("piece", "to"), "call": ("to",), "reveal": ("at",), "pass": ()}.get(t)
        if keys is None:
            return None
        if not any(a["type"] == t and all(a[k] == action.get(k) for k in keys) for a in self.actions(room, seat)):
            return None
        g = room.game
        if t == "move":
            way = path(self.wagon(room, seat), action["to"])
            events = room.move_piece(action["piece"], action["to"], path=way, reason="drive")
            g["phase"] = "call"
            calls = self._calls(room, seat)
            return events + (self._own_answer(room, seat) if calls == [{"type": "call", "to": seat}] else [])
        if t == "call":
            return self._own_answer(room, seat) if action["to"] == seat else self._call(room, seat, action["to"])
        if t == "reveal":
            self._put(g, action["at"], seat, 0)
            g["last"] = action["at"]
            return [{"type": "RAUSCHEN", "seat": seat, "at": action["at"]},
                    {"type": "NOTE", "text": f"{{p{seat}}} schließt {action['at']} aus."}] + self._next(room)
        return self._next(room)

    def _call(self, room, seat: int, to: int) -> List[dict]:
        g, f = room.game, self.wagon(room, seat)
        yes = self._fits(g, to, f)
        self._put(g, f, to, int(yes))
        if g["called"]:
            g["reserve"][str(seat)] -= 1
        g.update(phase="call", called=g["called"] + 1, last=f)
        g["calls"][str(seat)] += 1
        events = [{"type": "FUNK", "from": seat, "to": to, "at": f, "yes": yes},
                  {"type": "NOTE", "text": f"{'📶 Signal' if yes else '📵 Rauschen'} von {{p{to}}} auf {f}"}]
        if yes:
            missing = [s for s in g["stations"] if str(s) not in g["stones"][f]]
            if missing in ([seat], []):
                return events + self._own_answer(room, seat)
            return events if self._calls(room, seat) else events + self._next(room)     # kein Akku mehr: der Nächste ist dran
        g["phase"] = "reveal"
        return events if self.actions(room, seat) else events + self._next(room)

    def _own_answer(self, room, seat: int) -> List[dict]:
        """Alle anderen haben Signal gegeben – jetzt zeigt sich, ob das Feld auch zur eigenen Tatsache passt."""
        g, f = room.game, self.wagon(room, seat)
        yes = self._fits(g, seat, f)
        self._put(g, f, seat, int(yes))
        g["last"] = f
        events = [{"type": "FUNK", "from": seat, "to": seat, "at": f, "yes": yes}]
        if not yes:
            return events + [{"type": "NOTE", "text": f"📵 {{p{seat}}} hat geblufft: Rauschen auf {f}."}] + self._next(room)
        land = room.layout["board"]["lands"][g["map"]["land"][INDEX[f]]]
        n = g["calls"][str(seat)]
        g.update(phase="over", turn=None, result={
            "winners": [seat], "reason": "found",
            "text": f"Die Sonde lag auf {f} ({land}). Gefunden in Runde {g['round']} mit {n} {'Funkspruch' if n == 1 else 'Funksprüchen'}."})
        room.status = "finished"
        events.append({"type": "SONDE", "seat": seat, "at": f})
        for s in g["stations"]:
            events += room.flip_piece(f"clue-{s}", True)
        return events

    def _next(self, room) -> List[dict]:
        g = room.game
        i = (g["seats"].index(g["turn"]) + 1) % len(g["seats"])
        g.update(turn=g["seats"][i], phase="drive", called=0)
        if g["turn"] == g["first"]:
            g["round"] += 1
        return []

    def can_see(self, room, seat: int, pid: str) -> Optional[bool]:
        """Die Karte der automatischen Station kennt niemand."""
        g = room.game or {}
        return False if pid.startswith("clue-") and int(pid[5:]) not in g.get("seats", []) else None

    # ---------- Ansicht (nur, was dieser Platz wissen darf) ----------
    def view(self, room, seat) -> dict:
        g = room.game
        if not g:
            return {}
        ms, over = masks(g["map"]), g["phase"] == "over"
        v = {k: g[k] for k in ("seats", "stations", "turn", "first", "phase", "called", "round", "map", "clues", "stones", "last",
                               "calls", "reserve", "result")}
        v["masks"] = [f"{ms[c]:x}" for c in g["clues"]]
        v["wagons"] = {str(s): self.wagon(room, s) for s in g["seats"]}
        v["helper"] = bool(room.settings().get("helper"))
        if seat is not None and seat in g["seats"]:
            v["own"] = g["own"][str(seat)]
        if over:
            v["solution"] = {"goal": g["goal"], "clues": g["own"]}
        if seat is not None and seat == g["turn"]:
            acts = self.actions(room, seat)
            v["moves"] = [{"piece": a["piece"], "to": a["to"], "walk": True} for a in acts if a["type"] == "move"]
            v["taps"] = [{"field": f"radio-{a['to']}", "type": "call", "to": a["to"]} for a in acts if a["type"] == "call"] + \
                        [{"field": a["at"], "type": "reveal", "at": a["at"]} for a in acts if a["type"] == "reveal"]
        if g["last"]:
            v["marks"] = [{"field": g["last"], "kind": "last"}]
        v["say"] = self._say(room, g)
        return v

    def _say(self, room, g) -> dict:
        s = g["turn"]
        if s is None:
            return {}
        f = self.wagon(room, s)
        if g["phase"] == "reveal":
            return {"me": "Rauschen! Schließ jetzt selbst ein Feld aus: tipp eins an, das nicht zu deinem Hinweis passt.",
                    "all": "Rauschen! {who} muss ein Feld ausschließen …"}
        if g["phase"] == "call" and g["called"]:
            return {"me": f"Signal auf {f}! Mit Reserveakku weiterfunken – oder Zug beenden?", "all": f"Signal auf {f}! {{who}} überlegt …"}
        if g["phase"] == "call":
            return {"me": f"Du stehst auf {f}. Tipp ein Funkgerät an, um dort nachzufragen.", "all": f"{{who}} steht auf {f} und funkt …"}
        stay = " – oder funk gleich von hier" if self._calls(room, s) else ""
        return {"me": f"Fahr deinen Messwagen auf ein Feld{stay}.", "all": "{who} ist unterwegs …"}

    # ---------- Computer ----------
    def bot_action(self, room, seat: int) -> Optional[dict]:
        return funkbot.choose(self.view(room, seat), seat, int(room.settings().get("bots", 1)), self.actions(room, seat))

    def bot_pause(self, room, seat: int, action: dict) -> float:
        return {"call": 1.1, "reveal": 1.4, "pass": 0.4}.get(action.get("type"), 0.6)

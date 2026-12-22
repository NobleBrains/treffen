"""Karte, Hinweise und Rätsel von „Funkstille“:  python -I games/funkstille/tests/test_landkarte.py"""
import json
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "server"))
import landkarte as L  # noqa: E402

fails = []


def ok(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond:
        fails.append(msg)


print("== Karte ==")
ok(L.N == 91 and L.NAMES[0] == "A1" and L.NAMES[-1] == "K6" and len(set(L.NAMES)) == 91, "91 Felder A1 … K6")
ok(all(len(L.NEIGHBORS[i]) == (6 if L.EDGE[i] else L.WITHIN[i][1].bit_count() - 1) for i in range(L.N)), "innen 6 Nachbarn")
ok(L.path("A1", "K6")[-1] == "K6" and all(
    len(w := L.path(a, b)) == L.distance(a, b) and w[-1] == b and all(L.distance(x, y) == 1 for x, y in zip([a] + w, w))
    for a in L.NAMES[::7] for b in L.NAMES[::5] if a != b), "Wege sind so kurz wie möglich und lückenlos")
maps = [L.make_map(random.Random(i)) for i in range(60)]
ok(all(len(m["land"]) == 91 and set(m["land"]) == set(L.LANDS) for m in maps), "jede Karte hat alle fünf Landschaften")
ok(all(len(m["marks"][k]) == n for m in maps for k, (_, n) in L.MARKS.items()), "Zahl der Bauwerke stimmt")
ok(all(len({f for v in m["marks"].values() for f in v}) == 8 for m in maps), "nie zwei Bauwerke auf einem Feld")
ok(all(len(m["zones"][k]) == n for m in maps for k, (_, n) in L.ZONES.items()), "Zonen haben ihre Größe")
ok(all(not set(m["zones"]["nebel"]) & set(m["zones"]["loch"]) for m in maps), "Nebel und Funkloch überlappen nicht")
ok(L.make_map(random.Random(5)) == L.make_map(random.Random(5)), "gleiche Startzahl, gleiche Karte")

print("== Hinweise (nachgerechnet, ohne die Bitmasken-Tricks) ==")


def slow(m, cid, i):
    land, kind, a = m["land"], cid.split(":")[0], cid.split(":")[1:]
    q, r = L.AXIAL[i]

    def d(fs):
        return min(L.DIST[i][L.INDEX[f]] for f in fs)
    around = [land[j] for j in range(91) if L.DIST[i][j] == 1]
    return {
        "land": lambda: land[i] in a[0],
        "nah": lambda: a[0] in around + [land[i]],
        "um": lambda: d(m["marks"][a[0]]) <= int(a[1]),
        "zone": lambda: d(m["zones"][a[0]]) <= int(a[1]),
        "sicht": lambda: any(q == L.AXIAL[L.INDEX[f]][0] or r == L.AXIAL[L.INDEX[f]][1] or q + r == sum(L.AXIAL[L.INDEX[f]])
                             for f in m["marks"][a[0]]),
        "naeher": lambda: d(m["marks"][a[0]]) < d(m["marks"][a[1]]),
        "rand": lambda: L.EDGE[i] <= 1, "mitte": lambda: L.EDGE[i] >= 2,
        "nord": lambda: r < 0, "sued": lambda: r > 0, "west": lambda: q + r / 2 < 0, "ost": lambda: q + r / 2 > 0,
        "bunt": lambda: len(set(around + [land[i]])) >= 3, "ruhig": lambda: around.count(land[i]) >= 4,
    }[kind]()


bad = [(cid, L.NAMES[i]) for m in maps[:15] for cid, v in L.masks(m).items() if not cid.startswith("!")
       for i in range(91) if bool(v >> i & 1) != bool(slow(m, cid, i))]
ok(not bad, f"alle {len(L.CLUES) // 2} Hinweise stimmen auf 15 Karten {bad[:3]}")
ok(all(L.masks(m)["!" + c] == L.ALL & ~v for m in maps[:15] for c, v in L.masks(m).items() if not c.startswith("!")), "Verneinung ist das Gegenteil")
ok(all(len(c["title"]) <= 24 and c["text"] and c["icon"] for c in L.CLUES.values() if c["family"] != "Verneint"), "Texte passen auf die Karte")

print("== Rätsel ==")
rng = random.Random(11)
for n in (3, 4, 5, 6):
    for neg in (False, True):
        slowest, good = 0.0, True
        for _ in range(25):
            t = time.perf_counter()
            p = L.new_puzzle(n, rng, neg)
            slowest = max(slowest, time.perf_counter() - t)
            ms, inter = L.masks(p["map"]), L.ALL
            for c in p["clues"]:
                inter &= ms[c]
            good &= inter == 1 << L.INDEX[p["goal"]] and len(set(p["clues"])) == n
            good &= set(p["clues"]) <= set(L.usable(p["map"], neg)) and json.loads(json.dumps(p)) == p
            good &= all(L._without(ms, p["clues"], c).bit_count() >= 2 for c in p["clues"])
        ok(good and slowest < 3, f"{n} Stationen{', verneint' if neg else ''}: genau ein Feld, jeder Hinweis nötig (max {slowest * 1000:.0f} ms)")
    ok(all(L.find_puzzle(n, L.FALLBACK_SEEDS[n], neg, maps=400) for neg in (False, True)), f"Notvorrat für {n} Stationen")

print("\n" + (f"❌ {len(fails)} Fehler" if fails else "✅ Karte und Rätsel bestanden"))
sys.exit(1 if fails else 0)

"""Browser-Test Funkstille mit echten Klicks (PC) und Tipps (Handy): fahren, funken, ausschließen, Notizblock, Geheimhaltung.

    podman run --rm --network=host -v "$PWD/games/funkstille":/work:z -w /work localhost/mono-ui-test \
        python tests/ui/funkstille_smoke.py http://127.0.0.1:8102 /work/tests/ui/shots
"""
import asyncio, os, random, sys
from playwright.async_api import async_playwright

BASE, OUT = sys.argv[1].rstrip("/"), sys.argv[2]
os.makedirs(OUT, exist_ok=True)
ARGS = ["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"]
PC = dict(viewport={"width": 1280, "height": 860})
HANDY = dict(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
FAILS = []
LANGE = 30000          # großzügig: ohne Grafikkarte und unter Last dauert ein Bild auch mal Sekunden
# Bildschirmpunkt eines Feldes
POS = """f => { const t = __tisch.table, a = __tisch.client.state.layout.fields[f], v = t.camera.position.clone().set(a.x, f.startsWith('radio') ? 0.2 : 0.17, a.z).project(t.camera),
    r = t.renderer.domElement.getBoundingClientRect(); return [r.left + (v.x + 1) / 2 * r.width, r.top + (1 - v.y) / 2 * r.height]; }"""
PLAY = "({me: __tisch.client.myTurn, seat: __tisch.client.me.seat, st: __tisch.client.state.status, p: __tisch.client.state.play})"


def ok(c, m):
    print(("  OK  " if c else "  FAIL") + " " + m, flush=True)
    if not c:
        FAILS.append(m)


async def seat(pw, room, name, view, extra=""):
    b = await pw.chromium.launch(args=ARGS)
    p = await (await b.new_context(locale="de-DE", **view)).new_page()
    p.errs = []
    p.on("pageerror", lambda e: p.errs.append(str(e)))
    p.on("console", lambda m: p.errs.append(m.text) if m.type == "error" else None)
    await p.goto(f"{BASE}/?room={room}&name={name}{extra}")
    await p.wait_for_function("window.__tisch && __tisch.client.state && __tisch.client.me", timeout=30000)
    p.tap = p.touchscreen.tap if "has_touch" in view else p.mouse.click
    return b, p


async def tap(p, field):
    await p.wait_for_function("__tisch.pieces.isResting()", timeout=LANGE)
    x, y = await p.evaluate(POS, field)
    await p.tap(x, y)
    return x, y


async def turn(p, who, seen):
    """Einen eigenen Zug nur mit Fingern spielen."""
    s = await p.evaluate(PLAY)
    if s["p"]["phase"] == "drive" and s["p"]["moves"]:
        here = s["p"]["wagons"][str(s["seat"])]
        free = [m["to"] for m in s["p"]["moves"] if m["to"] not in s["p"]["stones"] and m["to"] not in s["p"]["wagons"].values()]
        to = random.choice(free or [m["to"] for m in s["p"]["moves"]])
        if who == "pc" and "ziehen" not in seen:              # einmal mit der Maus ziehen, sonst antippen
            await p.wait_for_function("__tisch.pieces.isResting()", timeout=20000)
            (x, y), (x2, y2) = await p.evaluate(POS, here), await p.evaluate(POS, to)
            await p.mouse.move(x, y)
            await p.mouse.down()
            for i in range(1, 9):
                await p.mouse.move(x + (x2 - x) * i / 8, y + (y2 - y) * i / 8)
                await p.wait_for_timeout(40)
            await p.mouse.up()
            seen.add("ziehen")
        else:
            await tap(p, here)
            try:
                await p.wait_for_function(f"__tisch.pieces.selectedId() === 'wagen-{s['seat']}'", timeout=LANGE)
            except Exception:
                ok(False, f"{who}: Messwagen auf {here} antippen wählt ihn aus")
                return
            await p.tap(*await p.evaluate(POS, to))
        try:
            await p.wait_for_function(f"__tisch.client.state.play.wagons['{s['seat']}'] === '{to}'", timeout=LANGE)
            seen.add("fahren")
        except Exception:
            ok(False, f"{who}: Messwagen {here} → {to}")
            return
        s = await p.evaluate(PLAY)
    if not s["me"] or s["st"] != "playing":
        return
    calls = [t for t in s["p"]["taps"] if t["type"] == "call"]
    if s["p"]["phase"] == "call" and calls:
        before = await p.evaluate("Object.values(__tisch.client.state.play.stones).reduce((n, x) => n + Object.keys(x).length, 0)")
        await tap(p, calls[0]["field"])
        try:
            await p.wait_for_function(f"Object.values(__tisch.client.state.play.stones).reduce((n, x) => n + Object.keys(x).length, 0) > {before}", timeout=LANGE)
            seen.add("funken")
        except Exception:
            ok(False, f"{who}: Funkgerät {calls[0]['field']} antippen")
            return
        await p.wait_for_timeout(1300)
        s = await p.evaluate(PLAY)
    if s["me"] and s["p"]["phase"] == "reveal":
        await p.screenshot(path=f"{OUT}/funkstille_{who}_rauschen.png")
        at = random.choice([t["at"] for t in s["p"]["taps"]])
        await tap(p, at)
        try:
            await p.wait_for_function(f"__tisch.client.state.play.stones['{at}']?.['{s['seat']}'] === 0", timeout=LANGE)
            seen.add("ausschließen")
        except Exception:
            ok(False, f"{who}: Feld {at} ausschließen")
    elif s["me"] and s["p"]["phase"] == "call":
        await p.click("#acts button")
        seen.add("beenden")


async def main():
    async with async_playwright() as pw:
        room = f"FUNK{random.randint(1000, 9999)}"
        b1, pc = await seat(pw, room, "Anna", PC)
        b2, handy = await seat(pw, room, "Ben", HANDY, "&raum=0")       # ein Browser ohne Zimmer: schneller
        await pc.evaluate("__tisch.client.addBot(2)")
        await pc.wait_for_function("__tisch.client.state.members.length === 3")
        await pc.wait_for_timeout(600)
        await pc.click("#start-btn")
        for p in (pc, handy):
            await p.wait_for_function("__tisch.client.state.status === 'playing' && !document.querySelector('.fs-btn').hidden", timeout=20000)
        a, b = [await p.evaluate("__tisch.client.state") for p in (pc, handy)]
        ok(a["play"]["own"] != b["play"]["own"] and a["play"]["map"] == b["play"]["map"], "gleiche Karte, jeder ein eigener Hinweis")
        ok(all("goal" not in s["play"] and "solution" not in s["play"] and
               [k for k, v in s["pieces"].items() if v.get("show")] == [f"clue-{i}"] for i, s in enumerate((a, b))), "Browser kennt weder Ziel noch fremde Hinweise")

        # Notizblock: Felder zeigen, abstreichen, nach dem Neuladen noch da
        for p, who in ((pc, "pc"), (handy, "handy")):
            await p.click(".fs-btn")
            await p.click(".fs-own button")
            await p.locator(".fs-list .fs-cell").first.click()
            ok(await p.locator(".fs-list .fs-cell.no").count() == 1, f"{who}: Hinweis abgestrichen")
            await p.wait_for_timeout(700)
            await p.screenshot(path=f"{OUT}/funkstille_{who}_notizen.png")
            await p.click(".fs-close")
        await handy.reload()
        await handy.wait_for_function("window.__tisch && __tisch.client.state?.play && !document.querySelector('.fs-btn').hidden", timeout=30000)
        await handy.click(".fs-btn")
        ok(await handy.locator(".fs-list .fs-cell.no").count() == 1, "Notizen überstehen das Neuladen")
        await handy.click(".fs-close")
        ok(await pc.evaluate("!JSON.stringify(__tisch.client.state).includes('struck')"), "Notizen bleiben im eigenen Browser")

        seen = {"pc": set(), "handy": set()}
        for _ in range(60):
            done = False
            for p, who in ((pc, "pc"), (handy, "handy")):
                s = await p.evaluate(PLAY)
                done |= s["st"] == "finished"
                if s["me"] and s["st"] == "playing":
                    await turn(p, who, seen[who])
            if done and not FAILS and not any("ausschließen" in x for x in seen.values()):
                # Partie vorbei, bevor jemand Rauschen bekam: gleich noch eine Runde (prüft auch „Neue Suche“)
                ok(await pc.evaluate("!!__tisch.client.state.play.solution"), "am Ende liegt die Auflösung offen")
                await pc.wait_for_timeout(3500)
                await pc.click("#newround-btn")
                await pc.wait_for_function("__tisch.client.state.status === 'lobby'", timeout=10000)
                await pc.click("#start-btn")
                await pc.wait_for_function("__tisch.client.state.status === 'playing' && !__tisch.client.state.play.solution", timeout=20000)
                await pc.wait_for_timeout(1200)
                continue
            if done or FAILS or all({"fahren", "funken", "ausschließen"} <= x for x in seen.values()):
                break
            await pc.wait_for_timeout(500)
        for who, x in seen.items():
            ok({"fahren", "funken"} | ({"ziehen"} if who == "pc" else set()) <= x, f"{who}: mit Klick bzw. Tipp gespielt: {', '.join(sorted(x))}")
        ok(any("ausschließen" in x for x in seen.values()), "nach Rauschen ein Feld ausgeschlossen")
        await pc.wait_for_timeout(1500)
        await pc.screenshot(path=f"{OUT}/funkstille_pc_spiel.png")
        ok(not pc.errs and not handy.errs, f"keine Fehler in der Konsole {(pc.errs + handy.errs)[:3]}")
        await b1.close()
        await b2.close()
    if FAILS:
        sys.exit(1)
    print("✅ Browser-Test bestanden")

asyncio.run(main())

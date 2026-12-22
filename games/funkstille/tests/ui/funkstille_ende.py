"""Browser-Test Funkstille, Spielende: Computer spielen zu Ende, Auflösung, Sonde, dann „Neue Suche“ mit neuer Karte.

    podman run --rm --network=host -v "$PWD/games/funkstille":/work:z -w /work localhost/mono-ui-test \
        python tests/ui/funkstille_ende.py http://127.0.0.1:8102 /work/tests/ui/shots [4|6|handy]
"""
import asyncio, os, random, sys
from playwright.async_api import async_playwright

BASE, OUT = sys.argv[1].rstrip("/"), sys.argv[2]
MODE = sys.argv[3] if len(sys.argv) > 3 else "4"
SEATS = 6 if MODE == "6" else 4
os.makedirs(OUT, exist_ok=True)
VIEW = dict(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True) if MODE == "handy" else dict(viewport={"width": 1200, "height": 800})
FAILS = []
S = "__tisch.client.state"


def ok(c, m):
    print(("  OK  " if c else "  FAIL") + f" [{MODE}] " + m, flush=True)
    if not c:
        FAILS.append(m)


async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"])
        p = await (await b.new_context(locale="de-DE", **VIEW)).new_page()
        errs = []
        p.on("pageerror", lambda e: errs.append(str(e)))
        p.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        await p.goto(f"{BASE}/?room=ENDE{random.randint(1000, 9999)}&name=Anna&raum=0")       # ohne Zimmer: schneller
        await p.wait_for_function(f"window.__tisch && {S} && __tisch.client.me", timeout=30000)
        if SEATS == 6:
            await p.evaluate("__tisch.client.setSettings({variant: '6'})")
            await p.wait_for_function(f"{S}.game.seats === 6")
        await p.evaluate("__tisch.client.stand()")                                    # zuschauen, Computer spielen
        await p.wait_for_function("__tisch.client.me.seat === null")
        for s in range(SEATS):
            await p.evaluate(f"__tisch.client.addBot({s})")
            await p.wait_for_function(f"{S}.members.some(m => m.seat === {s})")
        await p.click("#start-btn")
        await p.wait_for_function(f"{S}.status === 'playing'")
        first = await p.evaluate(f"{S}.play.map")
        await p.click(".fs-btn")
        await p.evaluate("document.querySelector('.fs-list .fs-cell').click()")          # auch wenn die Partie schon vorbei ist
        await p.click(".fs-close")
        await p.wait_for_function(f"{S}.status === 'finished'", timeout=80000)
        st = await p.evaluate(S)
        goal = st["play"]["solution"]["goal"]
        ok(st["play"]["stones"][goal] == {str(s): 1 for s in range(SEATS)}, f"alle {SEATS} Stationen geben Signal auf {goal}")
        ok(all(st["pieces"][f"clue-{s}"].get("show") for s in range(SEATS)), "alle Hinweise liegen offen")
        await p.wait_for_function("__tisch.board.probe && !__tisch.board.probe.children[0].children.at(-1).visible", timeout=25000)
        await p.wait_for_timeout(600)
        await p.screenshot(path=f"{OUT}/funkstille_ende_{MODE}.png")
        if MODE == "handy":
            await p.click(".fs-btn")
            await p.wait_for_timeout(500)
            last = p.locator(".fs-own button").last
            await last.scroll_into_view_if_needed()
            await last.click()
            ok(await p.locator(".fs-own button.on").count() == 1, "Auflösung lässt sich durchblättern")
            await p.wait_for_timeout(700)
            await p.screenshot(path=f"{OUT}/funkstille_aufloesung_handy.png")
            await p.click(".fs-close")
        if MODE == "4":                                                               # Sonde aus der Nähe
            await p.add_style_tag(content=".gameover { display: none !important; }")
            await p.evaluate(f"""(() => {{ const t = __tisch.table, f = {S}.layout.fields['{goal}']; t.controls.minDistance = 1; t.controls.target.set(f.x, 0.4, f.z);
                t.camera.position.set(f.x, 2.4, f.z + 3); t.controls.update(); t.invalidate(); }})()""")
            await p.wait_for_timeout(900)
            await p.screenshot(path=f"{OUT}/funkstille_sonde.png")
            await p.evaluate("[...document.querySelectorAll('style')].at(-1).remove()")
        await p.click("#newround-btn")
        await p.wait_for_function(f"{S}.status === 'lobby'")
        await p.click("#start-btn")
        await p.wait_for_function(f"{S}.status === 'playing'")
        await p.wait_for_function("__tisch.board.probe === null", timeout=10000)
        st = await p.evaluate(S)
        ok(st["play"]["map"] != first and "solution" not in st["play"], "neue Karte, Auflösung wieder geheim")
        ok(not any(v.get("show") for v in st["pieces"].values()), "Hinweise liegen wieder verdeckt")
        ok(await p.evaluate(f"__tisch.board.stones.size === Object.values({S}.play.stones).reduce((n, x) => n + Object.keys(x).length, 0)"), "keine alten Steine auf der Karte")
        if await p.locator(".fs-notes").is_hidden():
            await p.click(".fs-btn")
        ok(await p.locator(".fs-list .fs-cell.no").count() == 0, "Notizblock ist wieder leer")
        ok(not errs, f"keine Fehler in der Konsole {errs[:3]}")
        await b.close()
    if FAILS:
        sys.exit(1)
    print(f"✅ Spielende [{MODE}] bestanden")

asyncio.run(main())

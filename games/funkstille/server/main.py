"""Funkstille – Suchspiel mit geheimen Hinweisen auf dem Treffen-Spieltisch (3D).

Karte, Hinweise, Rätsel: landkarte.py · Regeln: rules.py · Computer: funkbot.py · Tisch: layout.py
Start:  python games/funkstille/server/main.py   (Port 8102, Client vorher bauen: games/funkstille/client)
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, os.environ.get("TABLETOP_SERVER_PATH", str(ROOT / "packages" / "tabletop-server")))

from tabletop_server import GameDef, Variant, create_app  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from layout import LAYOUTS, SEAT_COLORS, SEAT_NAMES, SEATING  # noqa: E402
from rules import FunkRules  # noqa: E402

GAME_VERSION = "0.1.0"

GAME = GameDef(
    "funkstille", "Funkstille", min_players=2, version=GAME_VERSION, auto_variant=True, variant_label="Tisch",
    free_play=False, undo=False,
    variants=[Variant(str(n), f"Bis zu {n}", SEAT_COLORS[:n], layout=LAYOUTS[n], rules=FunkRules(), seating=SEATING[n],
                      players=(1, 4) if n == 4 else (5, 6), seat_names=SEAT_NAMES[:n],
                      lobby="Eine Wettersonde ist verstummt. Jeder kennt eine Tatsache über den Ort – findet sie zuerst! "
                            "Setzt euch hin (2–6) oder holt Computer dazu.")
              for n in (4, 6)],
)
CLIENT_DIST = Path(os.environ.get("FUNKSTILLE_CLIENT_DIST", Path(__file__).resolve().parents[1] / "static"))
DB_PATH = os.environ.get("TABLETOP_DB", str(Path(__file__).resolve().parents[1] / "data" / "funkstille.sqlite3"))

app = create_app(GAME, client_dist=CLIENT_DIST, db_path=DB_PATH)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=os.environ.get("HOST", "0.0.0.0"), port=int(os.environ.get("PORT", "8102")))

# Funkstille

Suchspiel mit geheimen Hinweisen am Treffen-Spieltisch (Engine ab 2.13, Regel-API 2), 2–6 Spieler und Computer.
Eigenes Spiel: Karte, Hinweise, Texte, Modelle und Klänge entstehen per Code, nichts davon ist aus einem anderen Spiel übernommen.

**Stand: 0.1.0, bereit zum Playtest, noch nicht im Hub.** Ob es in den Hub kommt, entscheidet Luk nach dem Playtest
(dann `game.json`, Titelbild, `games-server/tests/test_catalog.py` und `party-hub/tests/funkstille_via_hub.py`).

## Worum es geht
Eine Wettersonde ist im Hochland verstummt. Jede Station kennt eine wahre Tatsache über ihr Feld, nur ein Feld passt zu allen.
1. **Fahren:** Messwagen bis zu 3 Felder weit auf ein Feld ohne Rauschen setzen (oder stehen bleiben).
2. **Funken:** ein Funkgerät antippen. **Signal** = das Feld passt zum Hinweis dieser Station. **Rauschen** = es passt nicht; dafür
   schließt man selbst ein Feld aus, das nicht zum eigenen Hinweis passt, und der Nächste ist dran.
3. Ein Funkspruch je Zug ist frei, jeder weitere kostet einen **Reserveakku** (einer je Partie).
4. Haben alle anderen Signal gegeben, antwortet die eigene Station: Signal = gefunden und gewonnen, Rauschen = Bluff aufgeflogen.

Zu zweit steht am dritten Platz eine automatische Station, deren Hinweis niemand kennt.
Hausregeln: Reichweite, Reserveakkus, Rauschen zu Beginn, verneinte Hinweise, mitdenkender Notizblock, Stärke der Computer.

## Dateien
| Datei | Inhalt |
|---|---|
| `server/landkarte.py` | 91 Felder, zufällige Karte, 42 Hinweise (+ verneint), Rätsel: genau eine Lösung, kein Hinweis überflüssig |
| `server/rules.py` | Ablauf, Ansicht je Platz (Geheimes bleibt im Server) |
| `server/funkbot.py` | Computer; bekommt nur die Ansicht seines Platzes |
| `server/layout.py`, `server/main.py` | Tisch für 4 und 6, `GameDef` |
| `client/src/terrain.ts` | gemalte Karte, Bewuchs, Bauwerke |
| `client/src/board.ts`, `tokens.ts`, `sound.ts` | Steine, Funkwellen, Sonde, Messwagen, Funkgeräte, Hinweiskarte, Klang |
| `client/src/notes.ts` | Notizblock und eigene Feldmarken – nur im Browser, der Server erfährt nichts |

## Gut zu wissen
- Die Landschaft wechselt je Partie und steht deshalb in `play.map`, nicht im Layout. Das Brett zeichnet nur bei neuer Karte neu.
- `room.game["own"]` und `["goal"]` sind geheim. Neue Felder im Spielstand gehen erst hinaus, wenn `view` sie nennt; `NOTE.you` geht an alle.
- Ausgewogenheit (nur Computer gegeneinander, nicht mit Menschen gemessen): im Mittel 2–4 Züge je Spieler. „Leicht“ gewinnt gegen zwei
  „schwere“ 21 % der Partien (gleich stark wären 33 %). Wie viele Felder der eigene Hinweis hat, verschiebt die Chancen nur wenig.

## Testen
`python games/funkstille/server/main.py` (Port 8102), Client `games/funkstille/client` (`npm run build`).
`python -I games/funkstille/tests/test_landkarte.py`, `… test_rules.py`, Browser: `tests/ui/funkstille_smoke.py`
(PC und Handy mit echten Klicks, Ziehen, Tipps) und `tests/ui/funkstille_ende.py` (`4`, `6` oder `handy`: Spielende und „Neue Suche“).

## Offen
- Playtest mit Menschen: Partielänge, Verständlichkeit der Hinweise, Standardwerte der Hausregeln.
- Zu sechst gewinnt häufiger, wer früh dran ist.
- Auf echten Handys noch nicht geprüft (nur im Browser-Test im Handyformat).

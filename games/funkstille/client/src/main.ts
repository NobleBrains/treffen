/**
 * Funkstille – 3D-Spieltisch (eigenständig auf Port 8102). Regeln und Texte kommen vom Server, Oberfläche und Tisch aus
 * der Engine; hier stehen Karte (terrain.ts, board.ts), Spielmaterial (tokens.ts), Notizblock (notes.ts) und Klang.
 */
import { colorOf, startTable, type TableApp, type TableEvent } from '@treffen/tabletop';
import { FunkBoard } from './board';
import { createClueCard, createWagon } from './tokens';
import { setupNotes } from './notes';
import { seatColor } from './model';
import { callSound, foundSound, placeSound } from './sound';
import './style.css';

type FunkEvent = { type: 'FUNK'; from: number; to: number; at: string; yes: boolean } | { type: 'RAUSCHEN'; seat: number; at: string } | { type: 'SONDE'; at: string };
let app: TableApp | null = null;

void startTable({
    id: 'funkstille',
    title: 'Funkstille',
    hint: 'Messwagen antippen, dann Ziel antippen · Funkgerät antippen = anfunken · Ziehen: drehen · Doppeltipp: zurück',
    texts: { start: 'Suche', newRound: 'Neue Suche', rejected: 'Dorthin kann der Messwagen gerade nicht.' },
    board: (layout, ctx) => new FunkBoard(layout, ctx),
    // `app` ist gesetzt, bevor der erste Spielstand kommt (setup läuft gleich nach dem Verbinden)
    piece: (id, spec, layout) => spec.kind === 'card'
        ? createClueCard(app?.client.state?.pieces[id]?.show ?? null, layout) : createWagon(colorOf(spec, layout)),
    setup: a => {
        app = a;
        setupNotes(a);
        a.client.onEvent((raw: TableEvent) => {
            const ev = raw as unknown as FunkEvent, s = a.client.state;
            if (!s) return;
            if (ev.type === 'FUNK') {
                (a.board as FunkBoard | null)?.wave(seatColor(s, ev.to), ev.to, ev.at, ev.yes);
                callSound(ev.yes);
            } else if (ev.type === 'RAUSCHEN') placeSound();
            else if (ev.type === 'SONDE') foundSound();
        });
    },
});

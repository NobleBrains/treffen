/** Was die Regeln von „Funkstille“ in den Spielstand schreiben (server/rules.py: view) + kleine Rechenhilfen. */
import type { Layout, TableState } from '@treffen/tabletop';

export interface FunkMap { land: string; marks: Record<string, string[]>; zones: Record<string, string[]> }
export interface FunkPlay {
    seats: number[]; stations: number[]; turn: number | null; phase: string; called: number; round: number;
    map: FunkMap; clues: string[]; masks: string[]; own?: string; helper: boolean;
    stones: Record<string, Record<string, 0 | 1>>; reserve: Record<string, number>;
    taps?: { field: string; type: string; to?: number; at?: string }[];
    solution?: { goal: string; clues: Record<string, string> };
}
export interface ClueText { title: string; text: string; icon: string; family: string }

export const playOf = (s: TableState | null | undefined): FunkPlay | null =>
    s?.play && (s.status === 'playing' || s.status === 'finished') && 'map' in s.play ? s.play as unknown as FunkPlay : null;
export const cluesOf = (l: Layout): Record<string, ClueText> => (l as Layout & { cards?: Record<string, ClueText> }).cards ?? {};
export const label = (l: Layout, part: 'lands' | 'marks' | 'zones', key: string): string =>
    ((l.board?.[part] ?? {}) as Record<string, string>)[key] ?? key;

/** Kartenfelder in der Reihenfolge des Servers (A1 … K6) – Bit i einer Maske gehört zu Feld i */
const hexCache = new WeakMap<Layout, string[]>();
export function hexes(l: Layout): string[] {
    let h = hexCache.get(l);
    if (!h) { h = Object.keys(l.fields).filter(f => l.fields[f].kind === 'hex'); hexCache.set(l, h); }
    return h;
}
export const mask = (hex: string): bigint => BigInt('0x' + hex);
export const has = (m: bigint, i: number): boolean => ((m >> BigInt(i)) & 1n) === 1n;
export function count(m: bigint): number {
    let n = 0;
    for (; m; m &= m - 1n) n++;
    return n;
}
export const isDead = (p: FunkPlay, f: string): boolean => Object.values(p.stones[f] ?? {}).includes(0);
export const seatColor = (s: TableState, seat: number): string => s.game.seat_colors[seat] ?? '#999999';

export function seeded(text: string): () => number {
    let h = 2166136261;
    for (let i = 0; i < text.length; i++) h = Math.imul(h ^ text.charCodeAt(i), 16777619);
    return () => {
        h = Math.imul(h ^ (h >>> 15), 2246822507) + 0x6d2b79f5 | 0;
        let t = Math.imul(h ^ (h >>> 13), 3266489909);
        t ^= t >>> 16;
        return (t >>> 0) / 4294967296;
    };
}

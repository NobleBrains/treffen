/**
 * Notizblock von „Funkstille“ – rein privat: liegt nur im Browser (localStorage), nichts davon geht an den Server.
 *   - Liste aller Hinweise, die es auf dieser Karte gibt; je fremder Station abstreichen, was nicht mehr sein kann.
 *   - Hinweis antippen (oder darüberfahren): seine Felder leuchten auf der Karte.
 *   - „Was bleibt?“: Felder, die nach den eigenen Notizen noch in Frage kommen.
 *   - Rechtsklick bzw. langer Druck auf ein Feld: eigene Marke (Kreuz → Fragezeichen → weg).
 * Mit der Hausregel „Mitdenkender Notizblock“ streicht er selbst, was die Steine schon ausschließen.
 */
import * as THREE from 'three';
import { escapeHtml } from '@treffen/boardgame-kit';
import type { TableApp, TableState } from '@treffen/tabletop';
import type { FunkBoard } from './board';
import { TILE_Y } from './terrain';
import { cluesOf, count, has, hexes, isDead, label, mask, playOf, seatColor, type FunkPlay } from './model';

interface Saved { struck: Record<string, string[]>; marks: Record<string, 1 | 2> }

export function setupNotes(app: TableApp): void {
    const { client, table } = app;
    const btn = document.createElement('button');
    btn.className = 'fs-btn';
    btn.innerHTML = '📓 <span>Notizblock</span>';
    btn.hidden = true;
    const panel = document.createElement('aside');
    panel.className = 'fs-notes';
    panel.hidden = true;
    const chip = document.createElement('div');
    chip.className = 'fs-chip';
    chip.hidden = true;
    document.body.append(btn, panel, chip);

    let data: Saved = { struck: {}, marks: {} }, key = '', pinned: string | null = null, seen = '', wasOver = false;
    const board = () => app.board as FunkBoard | null;
    const save = () => { try { localStorage.setItem(key, JSON.stringify(data)); } catch { /* privat */ } };

    function load(s: TableState, p: FunkPlay): void {
        const k = `funkstille_notizen_${s.room}`, id = p.map.land + JSON.stringify(p.map.marks);
        if (key === `${k}|${id}`) return;
        key = `${k}|${id}`;
        data = { struck: {}, marks: {} };
        pinned = null;
        try {
            const old = JSON.parse(localStorage.getItem(key) ?? 'null');
            if (old?.struck && old?.marks) data = old;
            // nur die Notizen der laufenden Karte behalten
            for (const x of Object.keys(localStorage)) if (x.startsWith(k + '|') && x !== key) localStorage.removeItem(x);
        } catch { /* privat */ }
    }

    /** Hinweise, die den Steinen dieser Station widersprechen */
    function impossible(p: FunkPlay, station: number, names: string[]): Set<string> {
        const out = new Set<string>();
        p.clues.forEach((c, i) => {
            const m = mask(p.masks[i]);
            if (names.some((f, k) => { const v = p.stones[f]?.[String(station)]; return v !== undefined && has(m, k) !== (v === 1); })) out.add(c);
        });
        return out;
    }
    const struckOf = (p: FunkPlay, station: number, names: string[]) =>
        new Set([...(data.struck[String(station)] ?? []), ...(p.helper ? impossible(p, station, names) : [])]);

    const fieldsOf = (p: FunkPlay, clue: string, names: string[]) => {
        const i = p.clues.indexOf(clue);
        return i < 0 ? [] : names.filter((_, k) => has(mask(p.masks[i]), k));
    };

    function rest(s: TableState, p: FunkPlay): string[] {
        const names = hexes(s.layout), me = client.me?.seat;
        const left = p.stations.filter(x => x !== me).map(x => {
            const no = struckOf(p, x, names);
            return p.clues.filter(c => !no.has(c) && c !== p.own).map(c => mask(p.masks[p.clues.indexOf(c)]));
        });
        const own = p.own ? mask(p.masks[p.clues.indexOf(p.own)]) : null;
        return names.filter((f, i) => !isDead(p, f) && (own === null || has(own, i)) && left.every(ms => ms.some(m => has(m, i))));
    }

    function highlight(id: string | null): void {
        const s = client.state, p = playOf(s), b = board();
        if (!s || !p || !b) { board()?.overlay('note', [], '#ffd34d', 0.45); return; }
        const list = id === '*' ? rest(s, p) : id ? fieldsOf(p, id, hexes(s.layout)) : [];
        b.overlay('note', list, id === '*' ? '#7dff9a' : '#ffd34d', 0.24, 'fill', 0.007);
        b.overlay('noteLine', list, id === '*' ? '#3dff74' : '#ffd21f', 0.95, 'line', 0.009);
    }

    const row = (p: FunkPlay, s: TableState, id: string, cells: string) => {
        const c = cluesOf(s.layout)[id];
        return `<div class="fs-row${pinned === id ? ' on' : ''}" data-clue="${escapeHtml(id)}">
            <button class="fs-clue" title="${escapeHtml(c?.text ?? '')}">${escapeHtml(c?.icon ?? '')} ${escapeHtml(c?.title ?? id)}
            <small>${count(mask(p.masks[p.clues.indexOf(id)] ?? '0'))}</small></button>${cells}</div>`;
    };

    function render(s: TableState, p: FunkPlay): void {
        const names = hexes(s.layout), me = client.me?.seat, cat = cluesOf(s.layout), others = p.stations.filter(x => x !== me);
        const struck = new Map(others.map(x => [x, struckOf(p, x, names)]));
        const dot = (x: number) => `<i style="background:${seatColor(s, x)}"></i>`;
        const name = (x: number) => escapeHtml(app.hud.ctx.name(s, x));
        let html = '<header><b>Notizblock</b><button class="fs-close" aria-label="Schließen">✕</button></header>';
        if (p.solution) {
            html += '<section class="fs-own"><small>Auflösung – antippen zeigt die Felder</small>' + p.stations.map(x => {
                const id = p.solution!.clues[String(x)];
                return `<button data-show="${escapeHtml(id)}" class="${pinned === id ? 'on' : ''}">${dot(x)} <b>${name(x)}:</b> ${escapeHtml(cat[id]?.text ?? id)}</button>`;
            }).join('') + '</section>';
        } else if (p.own) {
            html += `<section class="fs-own"><small>Dein Hinweis – antippen zeigt die Felder</small>
                <button data-show="${escapeHtml(p.own)}" class="${pinned === p.own ? 'on' : ''}">${escapeHtml(cat[p.own]?.icon ?? '')} ${escapeHtml(cat[p.own]?.text ?? '')}</button></section>`;
        }
        html += `<button class="fs-rest${pinned === '*' ? ' on' : ''}" data-show="*">🎯 Was bleibt nach meinen Notizen? <b>${rest(s, p).length}</b></button>`;
        html += `<div class="fs-row fs-head"><span>${p.helper ? 'Unmögliches streicht der Block selbst' : 'Streich ab, was nicht sein kann'}</span>${
            others.map(x => `<span class="fs-cell" title="${name(x)}">${dot(x)}<small>${p.clues.length - struck.get(x)!.size}</small></span>`).join('')}</div>`;
        let family = '';
        html += '<div class="fs-list">';
        for (const id of p.clues) {
            const f = cat[id]?.family ?? '';
            if (f !== family) { family = f; html += `<h4>${escapeHtml(f)}</h4>`; }
            html += row(p, s, id, others.map(x => {
                const no = struck.get(x)!.has(id), mine = data.struck[String(x)]?.includes(id);
                return `<button class="fs-cell${no ? ' no' : ''}${no && !mine ? ' auto' : ''}" data-seat="${x}" aria-label="${name(x)}: ${escapeHtml(cat[id]?.title ?? id)}">${no ? '✕' : ''}</button>`;
            }).join(''));
        }
        html += '</div><footer>Nur du siehst das. Feld auf der Karte: Rechtsklick oder lange drücken = eigene Marke.</footer>';
        panel.classList.toggle('fertig', !!p.solution);
        const list = panel.querySelector('.fs-list'), top = list?.scrollTop ?? 0;
        panel.innerHTML = html;
        panel.querySelector('.fs-list')!.scrollTop = top;
    }

    // ---------- Eigene Marken auf Feldern ----------
    const markGroup = new THREE.Group();
    table.scene.add(markGroup);
    const sprites: Partial<Record<1 | 2, THREE.CanvasTexture>> = {};
    function sprite(kind: 1 | 2): THREE.CanvasTexture {
        if (sprites[kind]) return sprites[kind]!;
        const c = document.createElement('canvas');
        c.width = c.height = 96;
        const g = c.getContext('2d')!;
        g.font = '800 78px system-ui, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
        g.lineWidth = 12; g.lineJoin = 'round'; g.strokeStyle = 'rgba(10,14,18,0.85)'; g.fillStyle = kind === 1 ? '#ff7a6b' : '#ffe27a';
        const t = kind === 1 ? '✕' : '?';
        g.strokeText(t, 48, 52); g.fillText(t, 48, 52);
        const tex = new THREE.CanvasTexture(c);
        tex.colorSpace = THREE.SRGBColorSpace;
        return sprites[kind] = tex;
    }
    function drawMarks(s: TableState | null): void {
        for (const o of [...markGroup.children]) {
            markGroup.remove(o);
            (o as THREE.Mesh).geometry.dispose();
            ((o as THREE.Mesh).material as THREE.Material).dispose();
        }
        if (s && playOf(s)) for (const [f, k] of Object.entries(data.marks)) {
            const at = s.layout.fields[f];
            if (!at) continue;
            const m = new THREE.Mesh(new THREE.PlaneGeometry(0.34, 0.34).rotateX(-Math.PI / 2),
                new THREE.MeshBasicMaterial({ map: sprite(k), transparent: true, depthWrite: false }));
            m.position.set(at.x, TILE_Y + 0.011, at.z);
            m.rotation.y = table.controls.getAzimuthalAngle();
            m.renderOrder = 4;
            markGroup.add(m);
        }
        table.invalidate();
    }
    function hexAt(x: number, y: number): string | null {
        const s = client.state, q = s && table.pickPlane(x, y, TILE_Y);
        if (!s || !q) return null;
        return hexes(s.layout).find(f => Math.hypot(s.layout.fields[f].x - q.x, s.layout.fields[f].z - q.z) < s.layout.board!.spacing! / 2) ?? null;
    }
    function toggleMark(x: number, y: number): void {
        const f = hexAt(x, y), p = playOf(client.state);
        if (!f || !p || p.solution) return;
        const next = ((data.marks[f] ?? 0) + 1) % 3 as 0 | 1 | 2;
        if (next) data.marks[f] = next; else delete data.marks[f];
        save();
        drawMarks(client.state);
        navigator.vibrate?.(12);
    }
    function describe(x: number, y: number): void {
        const s = client.state, p = playOf(s), f = p ? hexAt(x, y) : null;
        chip.hidden = !f;
        if (!s || !p || !f) return;
        const parts = [label(s.layout, 'lands', p.map.land[hexes(s.layout).indexOf(f)])];
        for (const part of ['marks', 'zones'] as const) for (const [k, list] of Object.entries(p.map[part])) if (list.includes(f)) parts.push(label(s.layout, part, k));
        chip.innerHTML = `<b>${f}</b> ${parts.map(escapeHtml).join(' · ')}`;
    }

    const stage = table.renderer.domElement.parentElement!;
    let press: ReturnType<typeof setTimeout> | undefined, down = { x: 0, y: 0 };
    const picking = () => !!playOf(client.state)?.taps?.some(t => t.type === 'reveal');
    stage.addEventListener('pointerdown', ev => {
        down = { x: ev.clientX, y: ev.clientY };
        clearTimeout(press);
        // Beim Ausschließen zählt der Tipp aufs Feld als Zug – dann keine Marken per langem Druck
        if (ev.pointerType !== 'mouse' && ev.isPrimary && !picking()) press = setTimeout(() => toggleMark(down.x, down.y), 550);
    });
    stage.addEventListener('pointermove', ev => {
        if (Math.hypot(ev.clientX - down.x, ev.clientY - down.y) > 9) clearTimeout(press);
        if (ev.pointerType === 'mouse' && !ev.buttons) describe(ev.clientX, ev.clientY);
    });
    stage.addEventListener('pointerleave', () => { chip.hidden = true; });
    window.addEventListener('pointercancel', () => clearTimeout(press));
    window.addEventListener('pointerup', ev => {
        clearTimeout(press);
        if (ev.target !== table.renderer.domElement && !stage.contains(ev.target as Node)) return;
        if (Math.hypot(ev.clientX - down.x, ev.clientY - down.y) > 9) return;
        if (ev.pointerType === 'mouse' && ev.button === 2) toggleMark(ev.clientX, ev.clientY);
        else if (ev.pointerType !== 'mouse') describe(ev.clientX, ev.clientY);
    });

    // ---------- Bedienung ----------
    function open(v: boolean): void {
        panel.hidden = !v;
        document.documentElement.classList.toggle('fs-offen', v);
        if (!v) { pinned = null; highlight(null); }
        shift();
        refresh(true);
    }
    /** Bild verschieben, damit die Karte neben (PC) bzw. über (Handy) dem Notizblock frei bleibt */
    function shift(): void {
        const cam = table.camera, r = table.renderer.domElement.getBoundingClientRect();
        if (panel.hidden) cam.clearViewOffset();
        else {
            const below = innerWidth <= 700 || innerWidth / innerHeight <= 0.8;
            cam.setViewOffset(r.width, r.height, below ? 0 : 150, below ? r.height * 0.2 : 0, r.width, r.height);
        }
        table.invalidate();
    }
    window.addEventListener('resize', () => requestAnimationFrame(shift));
    function refresh(force = false): void {
        const s = client.state, p = playOf(s);
        btn.hidden = !p || !panel.hidden;
        if (!s || !p) {
            if (!panel.hidden) { panel.hidden = true; shift(); document.documentElement.classList.remove('fs-offen'); }
            chip.hidden = true;
            if (seen) { seen = ''; pinned = null; highlight(null); drawMarks(null); }
            wasOver = false;
            return;
        }
        load(s, p);
        const now = JSON.stringify([key, p.stones, p.solution, p.own, s.members.map(m => [m.seat, m.name])]);
        if (now !== seen || force) {
            if (now !== seen) drawMarks(s);
            seen = now;
            if (!panel.hidden) render(s, p);
            highlight(pinned);
        }
        const over = !!p.solution;
        if (over && !wasOver && innerWidth > 900) { wasOver = true; open(true); }
        wasOver = over;
    }
    btn.addEventListener('click', () => open(true));
    panel.addEventListener('click', ev => {
        const el = ev.target as HTMLElement, clue = el.closest<HTMLElement>('[data-clue]')?.dataset.clue;
        const seat = el.closest<HTMLElement>('[data-seat]')?.dataset.seat, show = el.closest<HTMLElement>('[data-show]')?.dataset.show ?? (seat ? undefined : clue);
        if (el.closest('.fs-close')) { open(false); return; }
        if (seat && clue) {
            const list = data.struck[seat] ??= [], i = list.indexOf(clue);
            if (i >= 0) list.splice(i, 1); else list.push(clue);
            save();
        } else if (show) pinned = pinned === show ? null : show;
        refresh(true);
    });
    panel.addEventListener('pointerover', ev => {
        if (ev.pointerType !== 'mouse') return;
        const el = (ev.target as HTMLElement).closest<HTMLElement>('.fs-clue, [data-show]');
        highlight(el ? el.dataset.show ?? el.closest<HTMLElement>('[data-clue]')?.dataset.clue ?? pinned : pinned);
    });
    panel.addEventListener('pointerleave', () => highlight(pinned));
    client.onState(() => refresh());
}

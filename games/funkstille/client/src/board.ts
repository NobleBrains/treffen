/**
 * Brett von „Funkstille“: Karte, Funkgeräte, Steine, Hervorhebungen, Funkwellen. Zeichnet nur, was sich geändert hat.
 * Private Hervorhebungen (Notizblock, eigene Feldnotizen) setzt notes.ts – sie verlassen den Browser nie.
 */
import * as THREE from 'three';
import type { BoardContext, BoardHandle, Layout, TableState } from '@treffen/tabletop';
import { corner, createFrame, createTerrain, TILE_Y } from './terrain';
import { createProbe, createRadio, createStone, type Radio } from './tokens';
import { isDead, playOf, seatColor, type FunkPlay } from './model';

const WAVE_SEC = 0.5;
/** Plätze der Steine rund um die Feldmitte in Grad (90 = vorn); hinten bleibt frei fürs Bauwerk */
const SLOTS = [60, 120, 8, 172, 217, 323];
/** Der Finder steht immer auf dem Feld der Sonde: sie schwebt gut sichtbar über seinem Wagen */
const PROBE_Y = 0.5;

function dispose(o: THREE.Object3D): void {
    o.traverse(x => {
        const m = x as THREE.Mesh;
        m.geometry?.dispose();
        for (const t of Array.isArray(m.material) ? m.material : m.material ? [m.material] : []) {
            // Oberseiten der Steine teilen sich ihre Bilder (tokens.ts) – nur das Kartenbild gehört uns allein
            if (o.userData.ownMap) (t as THREE.MeshStandardMaterial).map?.dispose();
            t.dispose();
        }
    });
}

export class FunkBoard implements BoardHandle {
    object = new THREE.Group();
    surfaceY = TILE_Y;
    focusRadius = 6.0;
    private terrain: THREE.Group;
    private mapKey: string | null = null;
    private radios: Radio[] = [];
    private stones = new Map<string, THREE.Mesh>();
    private overlays: Record<string, THREE.Group> = {};
    private overlayKeys: Record<string, string> = {};
    private probe: THREE.Object3D | null = null;
    private hexFill: THREE.BufferGeometry;
    private hexLine: THREE.BufferGeometry;
    private fresh = true;

    constructor(private layout: Layout, private ctx: BoardContext) {
        const C = corner(layout.board!.spacing!);
        this.hexFill = new THREE.CircleGeometry(C * 0.93, 6).rotateX(-Math.PI / 2).rotateY(Math.PI / 6);
        this.hexLine = new THREE.RingGeometry(C * 0.78, C * 0.94, 6).rotateX(-Math.PI / 2).rotateY(Math.PI / 6);
        this.object.add(createFrame(layout));
        this.terrain = createTerrain(layout, null, ctx.anisotropy, ctx.hiRes);
        this.terrain.userData.ownMap = true;
        this.object.add(this.terrain);
    }

    private at(field: string, y = 0): THREE.Vector3 {
        const f = this.layout.fields[field];
        return new THREE.Vector3(f.x, TILE_Y + y, f.z);
    }

    update(s: TableState): void {
        const p = playOf(s);
        const key = p ? p.map.land + JSON.stringify(p.map.marks) + JSON.stringify(p.map.zones) : '';
        if (key !== (this.mapKey ?? '')) {
            this.mapKey = key;
            this.object.remove(this.terrain);
            dispose(this.terrain);
            this.terrain = createTerrain(this.layout, p?.map ?? null, this.ctx.anisotropy, this.ctx.hiRes);
            this.terrain.userData.ownMap = true;
            this.object.add(this.terrain);
        }
        this.syncRadios(s, p);
        this.syncStones(s, p);
        this.overlay('dead', p ? Object.keys(p.stones).filter(f => isDead(p, f)) : [], '#0a1014', 0.5, 'fill', 0.003);
        this.overlay('reveal', (p?.taps ?? []).filter(t => t.type === 'reveal').map(t => t.at!), '#00f0d0', 0.95, 'line', 0.006);
        this.syncProbe(p);
        this.fresh = false;
        this.ctx.table.invalidate();
    }

    /** Felder einfärben; gleiche Liste → nichts zu tun */
    overlay(name: string, fields: string[], color: string, opacity: number, shape: 'fill' | 'line' = 'fill', y = 0.004): void {
        const key = `${color}${fields.join()}`;
        if (this.overlayKeys[name] === key) return;
        this.overlayKeys[name] = key;
        const old = this.overlays[name];
        if (old) { this.object.remove(old); old.traverse(o => { ((o as THREE.Mesh).material as THREE.Material | undefined)?.dispose(); }); }
        const g = this.overlays[name] = new THREE.Group();
        if (fields.length) {
            const m = new THREE.InstancedMesh(shape === 'fill' ? this.hexFill : this.hexLine,
                new THREE.MeshBasicMaterial({ color, transparent: true, opacity, depthWrite: false }), fields.length);
            fields.forEach((f, i) => m.setMatrixAt(i, new THREE.Matrix4().setPosition(this.at(f, y))));
            m.renderOrder = 2;
            g.add(m);
        }
        this.object.add(g);
        this.ctx.table.invalidate();
    }

    private syncRadios(s: TableState, p: FunkPlay | null): void {
        for (let seat = 0; seat < s.game.seats; seat++) {
            let r = this.radios[seat];
            if (!r) {
                const f = this.layout.fields[`radio-${seat}`];
                r = this.radios[seat] = createRadio(seatColor(s, seat), f.angle ?? 0);
                r.object.position.set(f.x, 0, f.z);
                this.object.add(r.object);
            }
            const seated = s.members.some(m => m.seat === seat);
            r.object.visible = p ? p.stations.includes(seat) : seated;
            r.ring.visible = !!p?.taps?.some(t => t.type === 'call' && t.to === seat);
            const n = p?.reserve[String(seat)] ?? 0;
            r.cells.forEach((c, i) => { c.visible = i < n; });
        }
    }

    private syncStones(s: TableState, p: FunkPlay | null): void {
        const want = new Map<string, { field: string; seat: number; yes: boolean }>();
        for (const [field, st] of Object.entries(p?.stones ?? {})) {
            for (const [seat, v] of Object.entries(st)) want.set(`${field}:${seat}:${v}`, { field, seat: Number(seat), yes: v === 1 });
        }
        for (const [k, m] of this.stones) if (!want.has(k)) { this.object.remove(m); dispose(m); this.stones.delete(k); }
        for (const [k, w] of want) {
            if (this.stones.has(k)) continue;
            const m = createStone(seatColor(s, w.seat), w.yes), a = SLOTS[w.seat % 6] * Math.PI / 180;      // fester Platz je Station
            const R = this.layout.board!.spacing! * 0.35;
            m.position.copy(this.at(w.field)).add(new THREE.Vector3(Math.cos(a) * R, 0, Math.sin(a) * R));
            this.object.add(m);
            this.stones.set(k, m);
            if (!this.fresh) this.drop(m, WAVE_SEC);
        }
    }

    private drop(m: THREE.Object3D, wait: number): void {
        const y = m.position.y;
        let t = -wait;
        m.visible = false;
        this.ctx.table.addAnimator(dt => {
            t += dt;
            const k = Math.min(1, Math.max(0, t / 0.35));
            m.visible = t > 0;
            m.position.y = y + (1 - k * k) * 0.9;
            m.scale.setScalar(k < 1 ? 1 : 1 + Math.max(0, 0.18 - (t - 0.35)) * Math.sin(t * 40));
            if (t < 0.55) return true;
            m.scale.setScalar(1);
            return false;
        });
    }

    /** Funkspruch: Wellen laufen vom Wagen zum Gerät und mit der Antwort zurück aufs Feld */
    wave(color: string, station: number, field: string, yes: boolean): void {
        const radio = this.layout.fields[`radio-${station}`], a = new THREE.Vector3(radio.x, 0.5, radio.z), b = this.at(field, 0.12);
        const lamp = this.radios[station]?.lamp;
        const rings = [0, 1, 2, 3].map(i => {
            const m = new THREE.Mesh(new THREE.RingGeometry(0.15, 0.2, 40).rotateX(-Math.PI / 2),
                new THREE.MeshBasicMaterial({ color: yes || i < 3 ? color : '#2a3238', transparent: true, opacity: 0, depthWrite: false, side: THREE.DoubleSide }));
            m.renderOrder = 6;
            this.object.add(m);
            return m;
        });
        let t = 0;
        this.ctx.table.addAnimator(dt => {
            t += dt;
            rings.slice(0, 3).forEach((m, i) => {
                const k = (t - i * 0.09) / WAVE_SEC;
                (m.material as THREE.MeshBasicMaterial).opacity = k > 0 && k < 1 ? 0.9 * Math.sin(k * Math.PI) : 0;
                m.position.lerpVectors(a, b, Math.min(1, Math.max(0, k))).y += Math.sin(Math.min(1, Math.max(0, k)) * Math.PI) * 0.7;
                m.scale.setScalar(0.7 + k * 0.9);
            });
            const k = (t - WAVE_SEC) / 0.6, last = rings[3];
            last.position.copy(b);
            last.scale.setScalar(1 + Math.max(0, k) * (yes ? 4 : 2));
            (last.material as THREE.MeshBasicMaterial).opacity = k > 0 && k < 1 ? 1 - k : 0;
            if (lamp) lamp.emissiveIntensity = t < 1.1 ? 0.4 + 1.6 * Math.abs(Math.sin(t * 14)) : 0.15;
            if (t < 1.2) return true;
            for (const m of rings) { this.object.remove(m); m.geometry.dispose(); (m.material as THREE.Material).dispose(); }
            return false;
        });
    }

    private syncProbe(p: FunkPlay | null): void {
        const goal = p?.solution?.goal;
        if (!goal) {
            if (this.probe) { this.object.remove(this.probe); dispose(this.probe); this.probe = null; }
            return;
        }
        if (this.probe) return;
        const g = this.probe = new THREE.Group(), { object, chute } = createProbe();
        g.position.copy(this.at(goal));
        const beam = new THREE.Mesh(new THREE.CylinderGeometry(0.34, 0.42, 5, 32, 1, true).translate(0, 2.5, 0),
            new THREE.MeshBasicMaterial({ color: '#9dffc0', transparent: true, opacity: 0.22, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending }));
        g.add(object, beam);
        this.object.add(g);
        object.scale.setScalar(1.5);
        object.position.y = PROBE_Y;
        if (this.fresh) { chute.visible = false; return; }
        let t = -0.7;
        object.position.y = PROBE_Y + 4;
        object.visible = beam.visible = false;
        this.ctx.table.addAnimator(dt => {
            t += dt;
            object.visible = t > 0;
            const k = Math.min(1, Math.max(0, t / 1.8));
            object.position.y = PROBE_Y + 4 * (1 - k) * (1 - k * 0.3);
            object.rotation.y = (1 - k) * 2.5;
            if (k === 1) {
                beam.visible = true;
                const c = Math.min(1, (t - 1.8) / 0.5);
                chute.scale.set(1 + c * 0.2, 1 - c * 0.95, 1 + c * 0.2);
                if (c === 1) { chute.visible = false; return false; }
            }
            return true;
        });
    }
}

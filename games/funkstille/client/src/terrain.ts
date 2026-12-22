/**
 * Die Hochland-Karte: 91 Sechseck-Plättchen mit gemalter Landschaft, Bewuchs und Bauwerken – alles per Code.
 * Jede Landschaft hat Farbe UND Muster UND eigene kleine Modelle, damit sie auch ohne Farbsehen zu unterscheiden ist.
 */
import * as THREE from 'three';
import type { Layout } from '@treffen/tabletop';
import { hexes, seeded, type FunkMap } from './model';

export const BASE_H = 0.09;
export const TILE_Y = 0.17;
type Rnd = () => number;
type G2 = CanvasRenderingContext2D;

const BASE: Record<string, string> = { S: '#eea9ad', N: '#2f7443', G: '#666d7c', M: '#a8803a', E: '#6db9ea', '?': '#5d7480' };

export const corner = (S: number) => S / Math.sqrt(3);
/** Ecke k eines Sechsecks mit der Spitze nach hinten (0 = rechts oben, im Uhrzeigersinn von oben gesehen) */
const cornerAt = (k: number, r: number): [number, number] => {
    const a = THREE.MathUtils.degToRad(-30 + 60 * k);
    return [Math.cos(a) * r, Math.sin(a) * r];
};

function hexPath(g: G2, x: number, y: number, r: number): void {
    g.beginPath();
    for (let k = 0; k < 6; k++) {
        const [dx, dy] = cornerAt(k, r);
        if (k) g.lineTo(x + dx, y + dy); else g.moveTo(x + dx, y + dy);
    }
    g.closePath();
}

function blob(g: G2, x: number, y: number, r: number, rnd: Rnd, squash = 0.7): void {
    g.beginPath();
    for (let i = 0; i <= 10; i++) {
        const a = i / 10 * Math.PI * 2, d = r * (0.8 + (i % 10 ? rnd() : 0.5) * 0.4);
        const px = x + Math.cos(a) * d, py = y + Math.sin(a) * d * squash;
        if (i) g.lineTo(px, py); else g.moveTo(px, py);
    }
    g.closePath();
}

/** Muster einer Landschaft in ein Feld malen (g ist schon auf das Sechseck beschnitten) */
function paintLand(g: G2, land: string, x: number, y: number, R: number, rnd: Rnd): void {
    const spot = (): [number, number] => [x + (rnd() - 0.5) * 2 * R, y + (rnd() - 0.5) * 2 * R];
    if (land === 'S') {                                         // Salzsee: helle Kruste mit Trockenrissen
        g.strokeStyle = 'rgba(150,62,76,0.55)';
        g.lineWidth = R * 0.03;
        for (let i = 0; i < 9; i++) {
            let [px, py] = spot(), a = rnd() * 6.3;
            g.beginPath(); g.moveTo(px, py);
            for (let k = 0; k < 4; k++) { a += (rnd() - 0.5) * 1.9; px += Math.cos(a) * R * 0.3; py += Math.sin(a) * R * 0.3; g.lineTo(px, py); }
            g.stroke();
        }
        g.fillStyle = 'rgba(255,255,255,0.6)';
        for (let i = 0; i < 16; i++) { const [a, b] = spot(); g.fillRect(a, b, R * 0.05, R * 0.05); }
    } else if (land === 'N') {                                  // Nadelwald: dichte Wipfel von oben
        for (let i = 0; i < 26; i++) {
            const [a, b] = spot(), r = R * (0.1 + rnd() * 0.12);
            g.fillStyle = `rgba(${18 + rnd() * 24},${58 + rnd() * 42},${34 + rnd() * 20},0.75)`;
            g.beginPath();
            for (let k = 0; k < 14; k++) {
                const t = k / 14 * Math.PI * 2, d = k % 2 ? r : r * 0.55;
                g.lineTo(a + Math.cos(t) * d, b + Math.sin(t) * d);
            }
            g.fill();
        }
    } else if (land === 'G') {                                  // Geröll: Steine mit Schattenkante
        for (let i = 0; i < 24; i++) {
            const [a, b] = spot(), r = R * (0.06 + rnd() * 0.12), v = 84 + rnd() * 62;
            g.fillStyle = 'rgba(35,38,48,0.45)';
            blob(g, a + r * 0.2, b + r * 0.25, r, rnd, 0.8); g.fill();
            g.fillStyle = `rgb(${v},${v + 3},${v + 11})`;
            blob(g, a, b, r, rnd, 0.8); g.fill();
        }
    } else if (land === 'M') {                                  // Hochmoor: dunkle Tümpel und Gras
        for (let i = 0; i < 4; i++) {
            const [a, b] = spot(), r = R * (0.17 + rnd() * 0.16);
            g.fillStyle = '#6d5325'; blob(g, a, b, r * 1.2, rnd, 0.6); g.fill();
            g.fillStyle = '#29535a'; blob(g, a, b, r, rnd, 0.55); g.fill();
        }
        g.strokeStyle = 'rgba(225,204,120,0.75)';
        g.lineWidth = R * 0.025;
        for (let i = 0; i < 26; i++) {
            const [a, b] = spot();
            g.beginPath(); g.moveTo(a, b); g.lineTo(a + (rnd() - 0.5) * R * 0.1, b - R * 0.14); g.stroke();
        }
    } else if (land === 'E') {                                  // Gletscher: Spalten im Eis, alle in eine Richtung
        for (let i = 0; i < 8; i++) {
            const [a, b] = spot(), l = R * (0.4 + rnd() * 0.7);
            g.strokeStyle = i % 2 ? 'rgba(255,255,255,0.85)' : 'rgba(22,92,150,0.65)';
            g.lineWidth = R * (0.03 + rnd() * 0.05);
            g.beginPath(); g.moveTo(a - l / 2, b + l * 0.22);
            g.quadraticCurveTo(a, b + (rnd() - 0.5) * R * 0.2, a + l / 2, b - l * 0.22); g.stroke();
        }
    } else {                                                    // noch keine Karte: nur ein Fragezeichen
        g.fillStyle = 'rgba(255,255,255,0.16)';
        g.font = `700 ${R * 0.9}px system-ui, sans-serif`;
        g.textAlign = 'center'; g.textBaseline = 'middle';
        g.fillText('?', x, y);
    }
}

function paint(l: Layout, map: FunkMap | null, E: number, px: number): HTMLCanvasElement {
    const S = l.board!.spacing!, k = px / (2 * E), R = corner(S) * k;
    const cv = document.createElement('canvas');
    cv.width = cv.height = px;
    const g = cv.getContext('2d')!;
    const at = (f: string): [number, number] => [(l.fields[f].x + E) * k, (l.fields[f].z + E) * k];
    const rnd = seeded(map?.land ?? 'leer');
    const names = hexes(l);
    names.forEach((f, i) => {
        const [x, y] = at(f), land = map?.land[i] ?? '?';
        g.save();
        hexPath(g, x, y, R * 1.04);
        g.clip();
        g.fillStyle = BASE[land];
        g.fillRect(x - R * 1.1, y - R * 1.1, R * 2.2, R * 2.2);
        g.fillStyle = rnd() < 0.5 ? 'rgba(255,255,255,0.05)' : 'rgba(0,0,0,0.05)';
        g.fillRect(x - R * 1.1, y - R * 1.1, R * 2.2, R * 2.2);
        paintLand(g, land, x, y, R, rnd);
        const soft = g.createRadialGradient(x, y, R * 0.1, x, y, R * 0.75);      // ruhige Mitte: hier stehen Wagen und Steine
        soft.addColorStop(0, BASE[land] + 'cc');
        soft.addColorStop(1, BASE[land] + '00');
        g.fillStyle = soft;
        g.fillRect(x - R, y - R, R * 2, R * 2);
        g.restore();
    });
    if (!map) return cv;
    // Zonen: Nebel weißer Schleier, Funkloch dunkle Schraffur – beide mit deutlicher Grenze
    for (const [zone, list] of Object.entries(map.zones)) {
        const fog = zone === 'nebel', inside = new Set(list);
        for (const f of list) {
            const [x, y] = at(f);
            g.save();
            hexPath(g, x, y, R * 1.02);
            g.clip();
            if (fog) {
                g.fillStyle = 'rgba(240,247,251,0.34)';
                g.fillRect(x - R, y - R, R * 2, R * 2);
                g.strokeStyle = 'rgba(255,255,255,0.75)';
                g.lineWidth = R * 0.08; g.lineCap = 'round';
                for (let i = -2; i <= 2; i++) {
                    g.beginPath(); g.moveTo(x - R, y + i * R * 0.4);
                    g.bezierCurveTo(x - R * 0.4, y + (i - 0.35) * R * 0.4, x + R * 0.4, y + (i + 0.35) * R * 0.4, x + R, y + i * R * 0.4);
                    g.stroke();
                }
            } else {
                g.fillStyle = 'rgba(32,14,52,0.42)';
                g.fillRect(x - R, y - R, R * 2, R * 2);
                g.strokeStyle = 'rgba(190,120,255,0.5)';
                g.lineWidth = R * 0.05;
                for (let i = -6; i <= 6; i++) { g.beginPath(); g.moveTo(x + i * R * 0.3 - R, y + R); g.lineTo(x + i * R * 0.3 + R, y - R); g.stroke(); }
            }
            g.restore();
        }
        g.lineCap = 'round';
        for (const f of list) {
            const [x, y] = at(f), a = l.fields[f];
            for (let e = 0; e < 6; e++) {                       // Kante e liegt in Richtung e · 60°
                const t = e * Math.PI / 3, nx = a.x + Math.cos(t) * S, nz = a.z + Math.sin(t) * S;
                if (names.some(n => inside.has(n) && Math.hypot(l.fields[n].x - nx, l.fields[n].z - nz) < 0.1)) continue;
                const [x0, y0] = cornerAt(e, R * 0.93), [x1, y1] = cornerAt(e + 1, R * 0.93);
                g.beginPath(); g.moveTo(x + x0, y + y0); g.lineTo(x + x1, y + y1);
                g.setLineDash([]);
                g.strokeStyle = fog ? 'rgba(70,96,112,0.9)' : 'rgba(24,6,42,0.95)'; g.lineWidth = R * 0.15; g.stroke();
                if (!fog) g.setLineDash([R * 0.16, R * 0.17]);
                g.strokeStyle = fog ? '#ffffff' : '#cf8bff'; g.lineWidth = R * 0.08; g.stroke();
            }
        }
        g.setLineDash([]);
    }
    // Koordinaten klein am vorderen Eck („ich stehe auf F6“)
    g.textAlign = 'center'; g.textBaseline = 'middle';
    g.font = `700 ${R * 0.24}px system-ui, "Segoe UI", sans-serif`;
    g.lineJoin = 'round';
    for (const f of names) {
        const [x, y] = at(f);
        g.strokeStyle = 'rgba(12,20,26,0.75)'; g.lineWidth = R * 0.07;
        g.strokeText(f, x, y + R * 0.72);
        g.fillStyle = '#fff';
        g.fillText(f, x, y + R * 0.72);
    }
    return cv;
}

/** Alle Plättchen als ein Netz: Oberseite, Fase, Seiten – Farbe kommt überall aus demselben Bild */
function tileGeometry(l: Layout, E: number): THREE.BufferGeometry {
    const C = corner(l.board!.spacing!), pos: number[] = [], uv: number[] = [];
    const rings: [number, number, number][] = [[0.93, TILE_Y, 0.93], [0.975, TILE_Y - 0.018, 0.95], [0.975, BASE_H - 0.02, 0.96]];
    for (const f of hexes(l)) {
        const { x, z } = l.fields[f];
        const put = (dx: number, y: number, dz: number, ux: number, uz: number) => {
            pos.push(x + dx, y, z + dz);
            uv.push((x + ux + E) / (2 * E), 1 - (z + uz + E) / (2 * E));
        };
        const vert = (k: number, ring: number) => {
            const [r, y, t] = rings[ring], [dx, dz] = cornerAt(k, C * r), [ux, uz] = cornerAt(k, C * t);
            put(dx, y, dz, ux, uz);
        };
        for (let k = 0; k < 6; k++) {
            put(0, TILE_Y, 0, 0, 0); vert(k + 1, 0); vert(k, 0);
            for (let r = 0; r < 2; r++) {
                vert(k, r); vert(k + 1, r); vert(k + 1, r + 1);
                vert(k, r); vert(k + 1, r + 1); vert(k, r + 1);
            }
        }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
    g.computeVertexNormals();
    return g;
}

const solid = (color: string, roughness = 0.8) => new THREE.MeshStandardMaterial({ color, roughness, flatShading: true });

function part(geo: THREE.BufferGeometry, mat: THREE.Material, x = 0, y = 0, z = 0): THREE.Mesh {
    const m = new THREE.Mesh(geo, mat);
    m.position.set(x, y, z);
    m.castShadow = true;
    return m;
}

/** Bauwerke: rot-weißer Sendemast, weißes Windrad, Sternwarte mit Kuppelspalt */
export function landmark(kind: string): THREE.Group {
    const g = new THREE.Group();
    if (kind === 'mast') {
        for (let i = 0; i < 5; i++) g.add(part(new THREE.CylinderGeometry(0.034 - i * 0.005, 0.039 - i * 0.005, 0.13, 4), solid(i % 2 ? '#f7f3ec' : '#d5372c'), 0, 0.065 + i * 0.13));
        g.add(part(new THREE.SphereGeometry(0.03, 10, 8), new THREE.MeshStandardMaterial({ color: '#ff5a48', emissive: '#ff2a18', emissiveIntensity: 1.4 }), 0, 0.67));
        const dish = part(new THREE.SphereGeometry(0.065, 12, 6, 0, Math.PI * 2, 0, 1.1), new THREE.MeshStandardMaterial({ color: '#f3f5f7', side: THREE.DoubleSide }), 0, 0.46, 0.05);
        dish.rotation.x = -Math.PI / 2;
        g.add(dish);
    } else if (kind === 'rad') {
        const white = solid('#f7f8f8', 0.5);
        g.add(part(new THREE.CylinderGeometry(0.014, 0.03, 0.52, 8), white, 0, 0.26));
        g.add(part(new THREE.BoxGeometry(0.045, 0.045, 0.09), solid('#3d8fc4'), 0, 0.53));
        for (let i = 0; i < 3; i++) {
            const arm = new THREE.Group();
            arm.position.set(0, 0.53, 0.055);
            arm.rotation.z = i * Math.PI * 2 / 3 + 0.3;
            arm.add(part(new THREE.BoxGeometry(0.036, 0.24, 0.01), white, 0, 0.125));
            g.add(arm);
        }
    } else {
        g.add(part(new THREE.CylinderGeometry(0.105, 0.115, 0.13, 14), solid('#e9dcc0'), 0, 0.065));
        g.add(part(new THREE.SphereGeometry(0.11, 16, 8, 0, Math.PI * 2, 0, Math.PI / 2), new THREE.MeshStandardMaterial({ color: '#c98d3c', roughness: 0.35, metalness: 0.5 }), 0, 0.13));
        const slit = part(new THREE.BoxGeometry(0.035, 0.115, 0.13), solid('#1c2633'), 0, 0.175, 0.052);
        slit.rotation.x = -0.35;
        g.add(slit);
        const tube = part(new THREE.CylinderGeometry(0.018, 0.018, 0.12, 8), solid('#dfe7ee', 0.4), 0, 0.25, 0.09);
        tube.rotation.x = 0.9;
        g.add(tube);
    }
    return g;
}

/** Bewuchs und Kleinkram an den Ecken der Felder (die Mitte bleibt frei) */
function props(l: Layout, map: FunkMap): THREE.Object3D[] {
    const C = corner(l.board!.spacing!), rnd = seeded(map.land + 'deko'), taken = new Set(Object.values(map.marks).flat());
    const kinds: Record<string, { geo: THREE.BufferGeometry; mat: THREE.Material; at: THREE.Matrix4[] }> = {
        tree: { geo: new THREE.ConeGeometry(0.06, 0.2, 7).translate(0, 0.12, 0), mat: solid('#1f5534'), at: [] },
        trunk: { geo: new THREE.CylinderGeometry(0.014, 0.018, 0.05, 5).translate(0, 0.02, 0), mat: solid('#5d4028'), at: [] },
        rock: { geo: new THREE.DodecahedronGeometry(0.055, 0).translate(0, 0.025, 0), mat: solid('#5a606e'), at: [] },
        ice: { geo: new THREE.ConeGeometry(0.045, 0.17, 5).translate(0, 0.08, 0), mat: new THREE.MeshPhysicalMaterial({ color: '#b4e2ff', roughness: 0.15, clearcoat: 1, flatShading: true }), at: [] },
        reed: { geo: new THREE.CylinderGeometry(0.004, 0.009, 0.14, 4).translate(0, 0.07, 0), mat: solid('#cfae55'), at: [] },
        salt: { geo: new THREE.OctahedronGeometry(0.035, 0).translate(0, 0.02, 0), mat: solid('#fff0ee', 0.35), at: [] },
        fog: { geo: new THREE.SphereGeometry(0.1, 12, 8), mat: new THREE.MeshStandardMaterial({ color: '#ffffff', transparent: true, opacity: 0.5, roughness: 1, depthWrite: false }), at: [] },
    };
    const add = (k: string, x: number, z: number, s: number, tilt = 0, y = TILE_Y) => kinds[k].at.push(new THREE.Matrix4().compose(
        new THREE.Vector3(x, y, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(tilt * (rnd() - 0.5), rnd() * 6.3, tilt * (rnd() - 0.5))), new THREE.Vector3(s, s * (0.8 + rnd() * 0.4), s)));
    hexes(l).forEach((f, i) => {
        const land = map.land[i], { x, z } = l.fields[f], foggy = map.zones.nebel?.includes(f);
        for (let k = 0; k < 6; k++) {
            if (k === 2 || (k === 5 && taken.has(f))) continue;         // vorn steht der Name, hinten das Bauwerk
            const [dx, dz] = cornerAt(k, C * (0.76 + rnd() * 0.06)), px = x + dx, pz = z + dz;
            const roll = rnd();
            if (foggy && roll < 0.35) { add('fog', px, pz, 0.9 + rnd() * 0.5, 0, TILE_Y + 0.07); continue; }
            if (land === 'N' && roll < 0.95) { const s = 0.8 + rnd() * 0.5; add('tree', px, pz, s); add('trunk', px, pz, s); }
            else if (land === 'G' && roll < 0.7) add('rock', px, pz, 0.6 + rnd() * 0.8, 2);
            else if (land === 'E' && roll < 0.6) add('ice', px, pz, 0.6 + rnd() * 0.6, 0.5);
            else if (land === 'M' && roll < 0.65) for (let j = 0; j < 4; j++) add('reed', px + (rnd() - 0.5) * 0.07, pz + (rnd() - 0.5) * 0.07, 0.8 + rnd() * 0.5, 0.5);
            else if (land === 'S' && roll < 0.45) add('salt', px, pz, 0.6 + rnd() * 0.7, 1);
        }
    });
    return Object.entries(kinds).filter(([, k]) => k.at.length).map(([name, k]) => {
        const m = new THREE.InstancedMesh(k.geo, k.mat, k.at.length);
        k.at.forEach((mx, i) => m.setMatrixAt(i, mx));
        m.castShadow = name !== 'fog';
        m.renderOrder = name === 'fog' ? 5 : 0;
        return m;
    });
}

/** Karte bauen (null = Lobby: unbekanntes Gelände) */
export function createTerrain(l: Layout, map: FunkMap | null, anisotropy: number, hiRes: boolean): THREE.Group {
    const S = l.board!.spacing!, E = 5.5 * S + 0.06, group = new THREE.Group();
    const tex = new THREE.CanvasTexture(paint(l, map, E, hiRes ? 2048 : 1536));
    tex.colorSpace = THREE.SRGBColorSpace;
    tex.anisotropy = anisotropy;
    const tiles = new THREE.Mesh(tileGeometry(l, E), new THREE.MeshStandardMaterial({ map: tex, roughness: 0.82 }));
    tiles.castShadow = tiles.receiveShadow = true;
    group.add(tiles);
    if (map) {
        group.add(...props(l, map));
        for (const [kind, list] of Object.entries(map.marks)) for (const f of list) {
            const m = landmark(kind);
            m.position.set(l.fields[f].x, TILE_Y, l.fields[f].z - corner(S) * 0.76);
            m.scale.setScalar(0.92);
            group.add(m);
        }
    }
    return group;
}

/** Fassung der Karte: dunkler Rahmen in der Form des großen Sechsecks */
export function createFrame(l: Layout): THREE.Mesh {
    const R = 5 * l.board!.spacing! + corner(l.board!.spacing!) + 0.36;
    const m = new THREE.Mesh(new THREE.CylinderGeometry(R, R + 0.05, BASE_H, 6).rotateY(Math.PI / 6).translate(0, BASE_H / 2, 0),
        new THREE.MeshPhysicalMaterial({ color: '#22343d', roughness: 0.5, clearcoat: 0.4, flatShading: true }));
    m.castShadow = m.receiveShadow = true;
    return m;
}

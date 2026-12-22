/** Spielmaterial von „Funkstille“: Messwagen, Funkgerät, Signal/Rauschen, Wettersonde. */
import * as THREE from 'three';
import { createCard, type Layout } from '@treffen/tabletop';
import { cluesOf } from './model';

const mat = (color: string, o: THREE.MeshPhysicalMaterialParameters = {}) => new THREE.MeshPhysicalMaterial({ color, roughness: 0.45, clearcoat: 0.5, ...o });
function add(g: THREE.Object3D, geo: THREE.BufferGeometry, m: THREE.Material, x = 0, y = 0, z = 0): THREE.Mesh {
    const o = new THREE.Mesh(geo, m);
    o.position.set(x, y, z);
    o.castShadow = o.receiveShadow = true;
    g.add(o);
    return o;
}

/** Messwagen: kleiner Geländewagen mit Dachantenne, Karosserie in Spielerfarbe */
export function createWagon(color: string): THREE.Object3D {
    const g = new THREE.Group(), paint = mat(color), dark = mat('#20262b', { roughness: 0.8, clearcoat: 0 }), glass = mat('#bfe3ee', { roughness: 0.1 });
    add(g, new THREE.BoxGeometry(0.21, 0.085, 0.34), paint, 0, 0.105);
    add(g, new THREE.BoxGeometry(0.185, 0.09, 0.19), paint, 0, 0.19, 0.045);
    add(g, new THREE.BoxGeometry(0.19, 0.055, 0.15), glass, 0, 0.192, 0.045);
    add(g, new THREE.BoxGeometry(0.15, 0.05, 0.196), glass, 0, 0.192, 0.045);
    add(g, new THREE.BoxGeometry(0.22, 0.03, 0.36), dark, 0, 0.07);
    const wheel = new THREE.CylinderGeometry(0.05, 0.05, 0.04, 14).rotateZ(Math.PI / 2);
    for (const x of [-0.11, 0.11]) for (const z of [-0.105, 0.105]) add(g, wheel, dark, x, 0.05, z);
    add(g, new THREE.CylinderGeometry(0.007, 0.007, 0.15, 6), dark, 0, 0.3, 0.08);
    const dish = add(g, new THREE.SphereGeometry(0.075, 16, 8, 0, Math.PI * 2, 0, 1.15), mat('#f5f2ea', { side: THREE.DoubleSide }), 0, 0.335, 0.06);
    dish.rotation.x = -2.2;
    for (const x of [-0.065, 0.065]) add(g, new THREE.SphereGeometry(0.016, 8, 6), new THREE.MeshStandardMaterial({ color: '#fff3c4', emissive: '#ffe08a', emissiveIntensity: 0.8 }), x, 0.11, -0.17);
    return g;
}

export interface Radio { object: THREE.Group; ring: THREE.Mesh; lamp: THREE.MeshStandardMaterial; cells: THREE.Mesh[] }

/** Funkgerät eines Platzes: Kasten mit Skala, Hörer, Antenne, Lampe. Davor liegen die Reserveakkus. */
export function createRadio(color: string, angle: number): Radio {
    const g = new THREE.Group(), metal = mat('#2c3a42', { roughness: 0.6 });
    add(g, new THREE.BoxGeometry(0.72, 0.4, 0.36), metal, 0, 0.2);
    add(g, new THREE.BoxGeometry(0.74, 0.07, 0.38), mat(color), 0, 0.42);
    const dial = add(g, new THREE.CylinderGeometry(0.105, 0.105, 0.02, 24).rotateX(Math.PI / 2), mat('#f6ecd2'), -0.17, 0.21, 0.185);
    dial.castShadow = false;
    add(g, new THREE.BoxGeometry(0.012, 0.09, 0.012), mat('#c33'), -0.155, 0.235, 0.2).rotation.z = -0.5;
    for (let i = 0; i < 4; i++) add(g, new THREE.BoxGeometry(0.2, 0.018, 0.012), mat('#11181c'), 0.17, 0.15 + i * 0.045, 0.183);
    add(g, new THREE.CylinderGeometry(0.009, 0.014, 0.75, 8), mat('#c9d2d6', { metalness: 0.7, roughness: 0.3 }), 0.29, 0.8, -0.1);
    add(g, new THREE.SphereGeometry(0.026, 10, 8), mat(color), 0.29, 1.18, -0.1);
    const lamp = new THREE.MeshStandardMaterial({ color, emissive: color, emissiveIntensity: 0.15 });
    add(g, new THREE.SphereGeometry(0.045, 14, 10), lamp, -0.24, 0.475);
    const cells = Array.from({ length: 6 }, (_, i) => {
        const c = new THREE.Group() as unknown as THREE.Mesh;
        add(c, new THREE.CylinderGeometry(0.05, 0.05, 0.17, 14), mat('#1f7a4a'), 0, 0.085);
        add(c, new THREE.CylinderGeometry(0.022, 0.022, 0.03, 10), mat('#e8c25a', { metalness: 0.8, roughness: 0.25 }), 0, 0.185);
        c.position.set(-0.3 + i * 0.125, 0, 0.33);
        g.add(c);
        return c;
    });
    const ring = new THREE.Mesh(new THREE.RingGeometry(0.56, 0.66, 48).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: '#ffe6a8', transparent: true, opacity: 0.8, depthWrite: false }));
    ring.position.y = 0.012;
    g.add(ring);
    g.rotation.y = -THREE.MathUtils.degToRad(angle);
    return { object: g, ring, lamp, cells };
}

const faces = new Map<string, THREE.CanvasTexture>();
/** Oberseite eines Steins: Signal = Funkwellen, Rauschen = Kreuz (auch ohne Farbe zu unterscheiden) */
function face(color: string, yes: boolean): THREE.CanvasTexture {
    const key = color + yes;
    let t = faces.get(key);
    if (t) return t;
    const c = document.createElement('canvas');
    c.width = c.height = 128;
    const g = c.getContext('2d')!;
    g.fillStyle = color; g.fillRect(0, 0, 128, 128);
    g.lineCap = 'round';
    if (yes) {
        g.fillStyle = '#fff'; g.beginPath(); g.arc(64, 88, 11, 0, 7); g.fill();
        g.strokeStyle = '#fff'; g.lineWidth = 11;
        for (const r of [32, 56]) { g.beginPath(); g.arc(64, 88, r, -Math.PI * 0.78, -Math.PI * 0.22); g.stroke(); }
    } else {
        g.fillStyle = 'rgba(14,18,22,0.78)'; g.fillRect(12, 12, 104, 104);
        g.strokeStyle = color; g.lineWidth = 17;
        g.beginPath(); g.moveTo(40, 40); g.lineTo(88, 88); g.moveTo(88, 40); g.lineTo(40, 88); g.stroke();
    }
    t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace;
    t.anisotropy = 4;
    faces.set(key, t);
    return t;
}

export function createStone(color: string, yes: boolean): THREE.Mesh {
    const top = new THREE.MeshStandardMaterial({ map: face(color, yes), roughness: 0.4 });
    if (yes) { top.emissive.set('#ffffff'); top.emissiveMap = top.map; top.emissiveIntensity = 0.35; }
    const side = mat(yes ? color : '#1a2025');
    const m = yes
        ? new THREE.Mesh(new THREE.CylinderGeometry(0.13, 0.135, 0.075, 28).rotateY(Math.PI / 2).translate(0, 0.0375, 0), [side, top, side])
        : new THREE.Mesh(new THREE.BoxGeometry(0.215, 0.075, 0.215).translate(0, 0.0375, 0), [side, side, top, side, side, side]);
    m.castShadow = true;
    return m;
}

/** Wettersonde am Fallschirm; der Schirm fällt nach der Landung in sich zusammen */
export function createProbe(): { object: THREE.Group; chute: THREE.Group } {
    const object = new THREE.Group(), chute = new THREE.Group();
    add(object, new THREE.BoxGeometry(0.17, 0.17, 0.17), mat('#f4f6f7'), 0, 0.12);
    add(object, new THREE.BoxGeometry(0.178, 0.05, 0.178), mat('#ff8a2a'), 0, 0.12);
    add(object, new THREE.SphereGeometry(0.045, 12, 8), new THREE.MeshStandardMaterial({ color: '#9dffb8', emissive: '#39ff7a', emissiveIntensity: 1.6 }), 0, 0.225);
    for (const [x, z] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) {
        const leg = add(object, new THREE.CylinderGeometry(0.008, 0.008, 0.13, 6), mat('#59656c'), x * 0.105, 0.05, z * 0.105);
        leg.rotation.set(z * -0.5, 0, x * 0.5);
    }
    const canopy = new THREE.Mesh(new THREE.SphereGeometry(0.42, 16, 6, 0, Math.PI * 2, 0, 1.25), new THREE.MeshStandardMaterial({ color: '#ff8a2a', side: THREE.DoubleSide, flatShading: true }));
    canopy.position.y = 0.55;
    chute.add(canopy);
    const pts: THREE.Vector3[] = [];
    for (let i = 0; i < 8; i++) { const a = i / 8 * Math.PI * 2; pts.push(new THREE.Vector3(0, 0.22, 0), new THREE.Vector3(Math.cos(a) * 0.4, 0.68, Math.sin(a) * 0.4)); }
    chute.add(new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineBasicMaterial({ color: '#e9eef0' })));
    object.add(chute);
    return { object, chute };
}

const clueFaces = new Map<string, THREE.CanvasTexture>();
/** Hinweiskarte: Funkprotokoll mit Stempel – große Schrift, weil man sie oft liest */
function clueFace(id: string, layout: Layout): THREE.CanvasTexture | null {
    const c = cluesOf(layout)[id];
    if (!c) return null;
    let t = clueFaces.get(id);
    if (t) return t;
    const W = 512, H = Math.round(512 * 0.88 / 0.62), cv = document.createElement('canvas');
    cv.width = W; cv.height = H;
    const g = cv.getContext('2d')!;
    g.fillStyle = '#f6efdc'; g.fillRect(0, 0, W, H);
    g.strokeStyle = 'rgba(40,90,105,0.16)'; g.lineWidth = 2;
    for (let y = 150; y < H; y += 34) { g.beginPath(); g.moveTo(0, y); g.lineTo(W, y); g.stroke(); }
    g.fillStyle = '#17384a'; g.fillRect(0, 0, W, 96);
    g.fillStyle = '#f6efdc'; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.font = '800 40px system-ui, "Segoe UI", sans-serif';
    g.fillText('FUNKPROTOKOLL', W / 2, 50, W - 50);
    g.font = '118px "Segoe UI Emoji", "Noto Color Emoji", system-ui, sans-serif';
    g.fillStyle = '#17384a';
    g.fillText(c.icon, W / 2, 196);
    g.fillStyle = '#1b2a31';
    g.font = '700 47px system-ui, "Segoe UI", sans-serif';
    const lines: string[] = [];
    for (const w of c.text.split(' ')) {
        const last = lines[lines.length - 1];
        if (last !== undefined && g.measureText(`${last} ${w}`).width < W - 64) lines[lines.length - 1] = `${last} ${w}`;
        else lines.push(w);
    }
    lines.forEach((l, i) => g.fillText(l, W / 2, 440 + (i - (lines.length - 1) / 2) * 56, W - 40));
    g.save();
    g.translate(W / 2, H - 62); g.rotate(-0.05);
    g.strokeStyle = g.fillStyle = 'rgba(190,48,40,0.8)'; g.lineWidth = 5;
    g.strokeRect(-104, -30, 208, 60);
    g.font = '800 38px system-ui, sans-serif'; g.fillText('GEHEIM', 0, 3);
    g.restore();
    t = new THREE.CanvasTexture(cv);
    t.colorSpace = THREE.SRGBColorSpace;
    t.anisotropy = 8;
    clueFaces.set(id, t);
    return t;
}

/** Karte der Engine (Form, Rückseite) mit eigener Vorderseite */
export function createClueCard(id: string | null, layout: Layout): THREE.Object3D {
    const card = createCard(id, layout), tex = id ? clueFace(id, layout) : null;
    if (tex) card.traverse(o => {
        const m = o as THREE.Mesh, old = m.material as THREE.MeshStandardMaterial | undefined;
        if (old?.map && m.rotation.y === 0) m.material = new THREE.MeshStandardMaterial({ map: tex, roughness: 0.6 });
    });
    return card;
}

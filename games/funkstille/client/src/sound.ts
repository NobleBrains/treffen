/** Funkgeräusche, im Browser erzeugt: Tastenklick, „Ping“ bei Signal, Knistern bei Rauschen, Dreiklang beim Fund. */
import { audio } from '@treffen/tabletop/audio/sfx';

function tone(c: AudioContext, f: number, at: number, len: number, vol: number, type: OscillatorType = 'sine'): void {
    const o = c.createOscillator(), g = c.createGain(), t = c.currentTime + at;
    o.type = type;
    o.frequency.value = f;
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(vol, t + 0.012);
    g.gain.exponentialRampToValueAtTime(0.0001, t + len);
    o.connect(g).connect(c.destination);
    o.start(t);
    o.stop(t + len + 0.05);
}

function hiss(c: AudioContext, at: number, len: number, vol: number, freq: number): void {
    const n = Math.floor(c.sampleRate * len), buf = c.createBuffer(1, n, c.sampleRate), d = buf.getChannelData(0);
    for (let i = 0, gate = 1; i < n; i++) {
        if (i % 700 === 0) gate = Math.random() < 0.3 ? 0.25 : 1;            // Aussetzer wie bei schlechtem Empfang
        d[i] = (Math.random() * 2 - 1) * gate;
    }
    const s = c.createBufferSource(), f = c.createBiquadFilter(), g = c.createGain(), t = c.currentTime + at;
    s.buffer = buf;
    f.type = 'bandpass'; f.frequency.value = freq; f.Q.value = 0.7;
    g.gain.setValueAtTime(vol, t);
    g.gain.setValueAtTime(vol, t + len * 0.7);
    g.gain.exponentialRampToValueAtTime(0.0001, t + len);
    s.connect(f).connect(g).connect(c.destination);
    s.start(t);
}

export function callSound(yes: boolean): void {
    const c = audio();
    if (!c) return;
    hiss(c, 0, 0.09, 0.1, 2600);
    if (yes) { tone(c, 880, 0.5, 0.5, 0.16); tone(c, 1318.5, 0.62, 0.7, 0.13); } else hiss(c, 0.5, 0.55, 0.2, 1500);
}
export function placeSound(): void {
    const c = audio();
    if (c) hiss(c, 0, 0.25, 0.12, 1100);
}
export function foundSound(): void {
    const c = audio();
    if (c) [523.3, 659.3, 784, 1046.5].forEach((f, i) => tone(c, f, 0.9 + i * 0.14, 1.3, 0.13, 'triangle'));
}

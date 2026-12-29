// Mengayun, memutar, dan menjatuhkan kepala selama beberapa menit, lalu melaporkan apakah rambutnya tetap waras, untuk RambutUji.
import { RUAS, Rambut } from "../web/dunia/rambut.js";
const { sin, cos, hypot, max, min, abs, PI } = Math;
const matriks = (x, y, z, putar, miring) => { const [a, b, c, d] = [cos(putar), sin(putar), cos(miring), sin(miring)]; return [a, 0, -b, 0, b * d, c, a * d, 0, b * c, -d, a * c, 0, x, y, z, 1]; };
const balik = (m) => { const r = [m[0], m[4], m[8], 0, m[1], m[5], m[9], 0, m[2], m[6], m[10], 0], t = [0, 1, 2].map((i) => -(r[i] * m[12] + r[i + 4] * m[13] + r[i + 8] * m[14])); return [...r, ...t, 1]; };
const helai = [];
for (let i = 0; i < 14; i++) { const a = PI * .3 + i / 13 * PI * 1.4; helai.push({ titik: Array.from({ length: RUAS }, (_, k) => { const y = .45 - k * .25, r = y > 0 ? .68 * Math.sqrt(1 - (y / .75) ** 2) : .68; return [sin(a) * r, y, cos(a) * r]; }) }); }
const jari = (y) => y > 1.16 ? 0 : max(.3, .84 - .46 * y), r = new Rambut(helai, jari), h = { rusak: 0, molor: 0, menembus: 0, ayunan: 0, sisa: 0, lompat: 0, goyang_diam: 0 };
const jalan = (dt, m, b) => r.langkah(dt, m, balik(m), b, balik(b), jari), ujung = () => { let d = 0; for (let i = 0; i < helai.length; i++) { const j = (i * RUAS + RUAS - 1) * 3; d = max(d, hypot(r.geser[j], r.geser[j + 1], r.geser[j + 2])); } return d; };
const periksa = (m, b) => {
  if (![...r.p, ...r.geser].every(Number.isFinite)) h.rusak++;
  const Bi = balik(b);
  for (let k = 0; k < helai.length * RUAS; k++) {
    const j = k * 3; if (k % RUAS) h.molor = max(h.molor, abs(hypot(r.p[j] - r.p[j - 3], r.p[j + 1] - r.p[j - 2], r.p[j + 2] - r.p[j - 1]) / r.panjang[k] - 1));
    const x = r.p[j] * Bi[0] + r.p[j + 1] * Bi[4] + r.p[j + 2] * Bi[8] + Bi[12], y = r.p[j] * Bi[1] + r.p[j + 1] * Bi[5] + r.p[j + 2] * Bi[9] + Bi[13], z = r.p[j] * Bi[2] + r.p[j + 1] * Bi[6] + r.p[j + 2] * Bi[10] + Bi[14];
    if (r.f[k] > .3) h.menembus = max(h.menembus, jari(y) && jari(y) + r.sela[k] - hypot(x, z));
  }
};
let m = matriks(0, 1.65, 0, 0, 0), b = matriks(0, 0, 0, 0, 0);
for (let i = 0; i < 300; i++) { jalan(1 / 60, m, b); periksa(m, b); h.goyang_diam = max(h.goyang_diam, ujung()); }                  // berdiri diam: hanya angin
for (const dt of [1 / 144, 1 / 60, 1 / 30, 1 / 12]) for (let i = 0; i < 40 / dt; i++) {                                               // bergerak liar pada berbagai kecepatan layar
  const t = i * dt, x = 3 * sin(t * 1.3), y = abs(sin(t * 5)) * .5, a = 5 * sin(t * .9) + (t % 8 > 6 ? t * 9 : 0);
  m = matriks(x, 1.65 + y, 2 * cos(t), a, .5 * sin(t * 2.3)); b = matriks(x, y, 2 * cos(t), a, 0); jalan(dt, m, b); periksa(m, b); h.ayunan = max(h.ayunan, ujung());
}
m = matriks(0, 1.65, 0, 0, 0); b = matriks(0, 0, 0, 0, 0); for (let i = 0; i < 360; i++) jalan(1 / 60, m, b); h.sisa = ujung();             // berhenti: kembali tenang
m = matriks(0, 1.65, 0, 0, .5); for (let i = 0; i < 360; i++) jalan(1 / 60, m, b); h.jatuh = r.p[(RUAS * 7 - 1) * 3 + 1];                    // menunduk: tetap menggantung
m = matriks(9, 1.65, 9, 2, 0); b = matriks(9, 0, 9, 2, 0); jalan(1 / 60, m, b); h.lompat = ujung();                                        // berpindah tempat: tidak ikut terseret
const mulai = performance.now(); for (let i = 0; i < 600; i++) jalan(1 / 60, m, b); h.ms = (performance.now() - mulai) / 600 * 45 / 14;
console.log(JSON.stringify(h));

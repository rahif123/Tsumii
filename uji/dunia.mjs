// Menjalankan Laku berjam-jam dalam sekejap dan melaporkan apa yang terjadi, untuk DuniaUji.
import { BATU, GERAK, HALANGAN, KEGIATAN, Laku, PULAU } from "../web/dunia/laku.js";
let benih = Number(process.argv[2] ?? 1);
const acak = () => { benih = (benih * 1103515245 + 12345) % 2147483648; return benih / 2147483648; };
const g = new Laku(acak), h = { kegiatan: {}, dicapai: {}, menembus: 0, keluar: 0, loncat_jauh: 0, macet: 0, jarak: 0, arah: new Set(), rusak: 0 };
let diam = 0;
for (let i = 0; i < 60 * 60 * 90; i++) {
  const [x, z] = [g.x, g.z];
  g.kupu = [6 * Math.sin(i / 700), 6 * Math.cos(i / 900)];
  if (i % 15000 === 9000) g.susun(["dekati", "miring", "sentuh", "mundur", "ngambek"]);
  if (i % 25000 === 3000) g.mulai("tengok", 0, [acak() * 20 - 10, acak() * 20 - 10]);
  g.malam = i % 200000 > 100000;
  if (i % 9000 === 5000) g.bicara = true;
  if (i % 9000 === 5400) g.bicara = false;
  if (i % 20000 === 7000) g.panggil(acak() * 24 - 12, acak() * 24 - 12);
  g.langkah(1 / 60);
  const j = Math.hypot(g.x - x, g.z - z);
  h.jarak += j;
  if (j > .5 && g.pose !== "ayun" && g.pose !== "berdiri") h.loncat_jauh++;
  if (![g.x, g.z, g.y, g.arah, g.laju].every(Number.isFinite)) h.rusak++;
  if (Math.hypot(g.x, g.z) > PULAU + .01) h.keluar++;
  if (!g.loncat && !BATU.some(([a, b]) => Math.hypot(a - g.x, b - g.z) < .3)) for (const [a, b, r] of HALANGAN) if (Math.hypot(g.x - a, g.z - b) < r + .55 && g.pose !== "ayun") h.menembus++;
  h.kegiatan[g.kegiatan] = (h.kegiatan[g.kegiatan] ?? 0) + 1;
  if (g.siap.includes("mulai")) h.dicapai[g.kegiatan] = (h.dicapai[g.kegiatan] ?? 0) + 1;
  g.siap.length = 0;
  h.arah.add(Math.round(((g.arah % 6.2832) + 6.2832) % 6.2832 * 2));
  diam = g.tujuan && j < .002 && !g.bicara ? diam + 1 : 0;
  if (diam === 60 * 8) h.macet++;
}
console.log(JSON.stringify({ ...h, arah: h.arah.size, semua: Object.keys(KEGIATAN), gerak: GERAK.map((x) => new Laku(acak).mulai(x)) }));

// Dia mencari lahan, menggambar, dan memakai buatannya berjam-jam: tidak ada yang bertumpuk, tidak tersangkut, dan semuanya selesai.
import { HALANGAN, Laku, PULAU, TEMPAT } from "../web/dunia/laku.js";
let benih = Number(process.argv[2] ?? 1);
const acak = () => { benih = (benih * 1103515245 + 12345) % 2147483648; return benih / 2147483648; };
const g = new Laku(acak), h = { ditempatkan: 0, penuh: 0, bertumpuk: 0, selesai: 0, dipakai: {}, menembus: 0, keluar: 0, macet: 0, rusak: 0, loncat_jauh: 0, melayang: 0, tertahan: 0 };
const cara = ["bercermin", "duduk", "jongkok", "lihat", "duduk", "sentuh", "goyang", "dongak", "lihat", "duduk"], daftar = [];
let diam = 0, tahan = 0;
for (let i = 0; i < 60 * 60 * 90; i++) {
  if (i % (60 * 240) === 600 && daftar.length < cara.length) {
    const n = daftar.length, jari = [.9, 1.3, 2.0, 1.1, 1.5, .7, 1.8, 2.3, 1.0, 1.2][n], t = g.cariTempat(jari, [null, "kolam", "tenda", null, "pohon"][n % 5]);
    if (!t) h.penuh++;
    else {
      h.ditempatkan++;
      for (const [x, z, r] of g.halangan) if (Math.hypot(x - t.x, z - t.z) < r + jari + 1.4) h.bertumpuk++;
      for (const p of Object.values(TEMPAT)) if (Math.hypot(p.di[0] - t.x, p.di[1] - t.z) < jari + 1) h.bertumpuk++;
    }
    daftar.push({ id: n + 1, ...(t ?? { x: 99, z: 99, arah: 0 }), maju: t ? 0 : 1, nama: "x", rancangan: { jari, tinggi: 2, lama: 30, pakai: { cara: cara[n], ...(cara[n] === "duduk" ? { di: [0, .7, 0] } : {}) } } });
    g.aturBuatan(daftar.filter((b) => b.x < 50));
  }
  const [x, z, y] = [g.x, g.z, g.y];
  g.kupu = [6 * Math.sin(i / 700), 6 * Math.cos(i / 900)];
  if (i % 15000 === 9000) g.susun(["dekati", "miring", "b2", "sentuh"]);
  if (i % 7000 === 3500) g.mulai(["buku", "tidur", "b5", "ayunan", "batu"][Math.floor(acak() * 5)]);
  if (i % 9000 === 5000) g.bicara = true;
  if (i % 9000 === 5400) g.bicara = false;
  if (i % 20000 === 7000) g.panggil(acak() * 24 - 12, acak() * 24 - 12);
  if (i === 60 * 60 * 70) { daftar.splice(1, 1); g.aturBuatan(daftar.filter((b) => b.x < 50)); }       // dibongkar, mungkin selagi diduduki
  g.langkah(1 / 60);
  const j = Math.hypot(g.x - x, g.z - z);
  if (j > .5 && g.pose !== "ayun" && g.pose !== "berdiri") h.loncat_jauh++;
  if (![g.x, g.z, g.y, g.arah, g.laju].every(Number.isFinite)) h.rusak++;
  if (Math.hypot(g.x, g.z) > PULAU + .01) h.keluar++;
  if (!g.loncat && !g.alas && g.pose !== "ayun") for (const [a, b, r] of g.halangan) if (Math.hypot(g.x - a, g.z - b) < r + .5) h.menembus++;
  if (!g.loncat && g.y > .01 && !g.vy && !g.alas) h.melayang++;
  h.selesai += g.siap.filter((s) => s === "jadi").length;
  if (g.siap.includes("mulai") && g.kegiatan === "buatan") h.dipakai[g.benda.rancangan.pakai.cara] = (h.dipakai[g.benda.rancangan.pakai.cara] ?? 0) + 1;
  g.siap.length = 0;
  diam = g.tujuan && j < .002 && !g.bicara ? diam + 1 : 0; if (diam === 60 * 8) h.macet++;
  tahan = g.lanjut ? tahan + 1 : 0; if (tahan === 60 * 6) h.tertahan++;
}
console.log(JSON.stringify({ ...h, dasar: HALANGAN.length }));

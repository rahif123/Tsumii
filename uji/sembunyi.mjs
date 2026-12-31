// Barangnya disembunyikan berkali-kali di mana saja: dia harus sadar, mendatangimu, dan selalu menemukannya. Untuk SembunyiUji.
import { BARANG, BATU, HALANGAN, Laku, PULAU } from "../web/dunia/laku.js";
let benih = Number(process.argv[2] ?? 1);
const acak = () => { benih = (benih * 1103515245 + 12345) % 2147483648; return benih / 2147483648; };
const g = new Laku(acak), h = { ketemu: 0, sadar: [], cari: [], curiga: 0, kosong: 0, menembus: 0, keluar: 0, pulang: 0, langsung: 0, jujur: [], belum: 0 }, nama = Object.keys(BARANG), langkah = (n, apa) => { const a = []; for (let i = 0; i < n * 60; i++) {
  g.kupu = [6 * Math.sin(g.t / 9), 6 * Math.cos(g.t / 11)]; g.langkah(1 / 60); a.push(...g.siap); g.siap.length = 0;
  if (Math.hypot(g.x, g.z) > PULAU + .01) h.keluar++;
  if (!g.loncat && g.pose !== "ayun" && !BATU.some(([p, q]) => Math.hypot(p - g.x, q - g.z) < .3)) for (const [p, q, r] of HALANGAN) if (Math.hypot(g.x - p, g.z - q) < r + .55) h.menembus++;
  if (apa && a.includes(apa)) break; } return a; };
g.aturBuatan([1, 2, 3].map((id) => ({ id, x: [2, -3, 8][id - 1], z: [4, -1, 6][id - 1], arah: 0, maju: 1, oleh: "kamu", nama: "x", rancangan: { jari: .6, pakai: { cara: "lihat" } } })));
const hafal = [];
for (let n = 0; n < 40; n++) {
  const apa = nama[n % 3]; let x, z; do { const a = acak() * 6.28, r = Math.sqrt(acak()) * 13; x = Math.cos(a) * r; z = Math.sin(a) * r; } while (g.halangan.some((q) => Math.hypot(x - q[0], z - q[1]) < q[2] + .39) || Math.hypot(x - BARANG[apa].rumah[0], z - BARANG[apa].rumah[1]) < 2.5);
  if (n % 8 === 7) [x, z] = hafal.at(-1);
  g.aturHilang({ id: n + 1, apa, x, z, tahu: false, curiga: "" }, n % 8 === 7 ? [[x, z]] : []); let t = g.t, a = langkah(200, "hilang"); if (!a.includes("hilang")) { h.belum++; console.error("tidak sadar", n, g.kegiatan, g.pose); break; } h.sadar.push(g.t - t); t = g.t; a = [];
  if (n % 4 === 1) { a.push(...langkah(8)); g.tunjukkan("kolam"); } if (n % 4 === 2) { a.push(...langkah(6)); g.panas(n % 8 === 2); }
  a.push(...langkah(260, "ketemu")); if (!a.includes("ketemu")) { h.belum++; console.error("tidak ketemu", n, x, z, g.kegiatan, g.pose, g.hilang); break; }
  h.ketemu++; h.cari.push(g.t - t); h.curiga += a.includes("curiga"); h.kosong += a.includes("kosong"); if (n % 8 === 7) h.langsung += !a.includes("curiga"); hafal.push([x, z]);
  for (let i = 0; i < 60 * 60 && g.kantong; i++) g.langkah(1 / 60); h.pulang += !g.kantong && g.pakai(apa); g.siap.length = 0; langkah(20);
}
const r = (a) => ({ min: Math.min(...a), maks: Math.max(...a), rata: a.reduce((x, y) => x + y, 0) / a.length });
console.log(JSON.stringify({ ...h, sadar: r(h.sadar), cari: r(h.cari) }));

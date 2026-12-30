// Menemani menggambar, menghadapi benda-benda buatan penggunanya, dan ngambek, untuk GambaranUji. Penggunanya bebas menaruh apa saja di mana saja,
// jadi yang diperiksa: dia tidak pernah tersangkut selamanya, tidak terlempar keluar, dan selalu menemukan tempat berdiri di sebelah gambarnya.
import { Laku, PULAU } from "../web/dunia/laku.js";
let benih = Number(process.argv[2] ?? 1);
const acak = () => { benih = (benih * 1103515245 + 12345) % 2147483648; return benih / 2147483648; };
const g = new Laku(acak), h = { gambar: 0, benda: 0, keluar: 0, rusak: 0, macet: 0, tidak_menemani: 0, tertinggal: 0, terkurung: 0, usil: 0, usil_gagal: 0, tidak_pulih: 0, di_dalam: 0, ngambek: 0, ceria: 0 };
let diam = 0, pusat = [0, 0];
const jalan = (detik, tiap) => {
  for (let i = 0; i < detik * 60; i++) {
    g.langkah(1 / 60); tiap?.(i / 60); g.siap.length = 0;
    if (![g.x, g.z, g.y, g.arah].every(Number.isFinite)) h.rusak++;
    if (Math.hypot(g.x, g.z) > PULAU + .01) h.keluar++;
    if (!g.tujuan || Math.hypot(g.x - pusat[0], g.z - pusat[1]) > 1.5) { diam = 0; pusat = [g.x, g.z]; } else if (++diam === 60 * 45) h.macet++;        // 45 detik mau ke suatu tempat tapi tidak ke mana-mana
  }
};
const daftar = []; let nomor = 0;
const titik = () => { const a = acak() * 6.283, r = Math.sqrt(acak()) * 13; return { x: Math.cos(a) * r, z: Math.sin(a) * r, arah: acak() * 6.283 }; };
const taruh = (t, rancangan) => { daftar.push({ id: ++nomor, oleh: "kamu", nama: "x", maju: 1, ...t, rancangan: { pakai: { cara: "lihat" }, ...rancangan } }); if (daftar.length > 26) daftar.shift(); g.aturBuatan([...daftar]); h.benda++; };
for (let n = 0; n < 26; n++) {
  jalan(8 + acak() * 25); g.rajuk = n % 3 === 2 ? 2 : 0; const t = titik(), datar = n % 4 === 3;
  h.gambar++; g.antre = []; g.aturPapan({ ...t, lebar: datar ? 7.2 : 5.6, aktif: true }); g.mulai("tonton");
  jalan(45); if (g.kegiatan !== "tonton" || g.tujuan || Math.hypot(g.x - t.x, g.z - t.z) > 6.6) h.tidak_menemani++;
  taruh(t, datar ? { jari: 3, datar: true, tapak: [] } : { jari: 2.4, datar: false, tapak: [-2, -1.5, -1, 0, .5, 1, 2].slice(n % 4) }); g.aturPapan(null);
  jalan(8); if (g.kegiatan === "tonton") h.tertinggal++;
  if (n % 3 === 0) taruh(titik(), { jari: .7 + acak() * 1.4 });
  if (n % 5 === 0) { taruh({ x: g.x, z: g.z, arah: 0 }, { jari: 1.2 }); jalan(20); const b = daftar.at(-1); if (Math.hypot(g.x - b.x, g.z - b.z) < 1.2) h.di_dalam++; }        // tepat di atas kepalanya
  g.mulai("b" + daftar.at(-1).id);
}
// jahil: menghapus, mengangkat ke tempat lain, dan dipergoki di tengah-tengah
g.rajuk = 0;
for (let n = 0; n < 24; n++) {
  const b = daftar[Math.floor(acak() * daftar.length)], dulu = [b.x, b.z], pindah = n % 2 === 1; g.ke_mana = pindah ? g.cariTempat(1, ["kolam", "tenda", "meja"][n % 3]) : null; if (pindah && !g.ke_mana) continue;
  if (!g.mulai((pindah ? "p" : "h") + b.id)) { h.usil_gagal++; continue; }
  h.usil++; const ganggu = n % 6 >= 4; let jadi = false;
  for (let i = 0; i < 60 * 75 && !jadi; i++) { g.langkah(1 / 60); if (![g.x, g.z, b.x, b.z, b.maju].every(Number.isFinite)) h.rusak++; jadi = g.siap.includes("terhapus") || g.siap.includes("terpindah"); g.siap.length = 0; if (ganggu && (g.bawa || b.maju < .6)) break; }
  if (ganggu) { g.mulai("diam", 3); jalan(4); if (g.bawa || b.maju < 1 || b.x !== dulu[0] || b.z !== dulu[1]) h.tidak_pulih++; }
  else if (!jadi) h.usil_gagal++; else if (pindah && (b.x === dulu[0] || g.bawa)) h.usil_gagal++;
  jalan(6);
}
// dikurung pagar dari segala arah
g.rajuk = 0; daftar.length = 0; for (let i = 0; i < 12; i++) { const a = i / 12 * 6.283; taruh({ x: g.x * .6 + Math.sin(a) * 3, z: g.z * .6 + Math.cos(a) * 3, arah: a }, { jari: 1.9, tapak: [-1, -.5, 0, .5, 1] }); }
[g.x, g.z] = [g.x * .6, g.z * .6]; const awal = [g.x, g.z]; let bebas = false; g.mulai("tenda"); jalan(60, () => { bebas ||= Math.hypot(g.x - awal[0], g.z - awal[1]) > 4; }); if (!bebas) h.terkurung++;
g.aturBuatan([]); g.rajuk = 2; let n = 0; jalan(1200, (d) => { if (d < 120) return; n++; if (g.kegiatan === "ngambek") h.ngambek++; if (["ayunan", "musik", "kupu", "berputar", "batu", "boneka"].includes(g.kegiatan)) h.ceria++; });
h.ngambek /= n; console.log(JSON.stringify(h));

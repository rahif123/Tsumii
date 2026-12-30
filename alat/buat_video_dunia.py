"""Membuat media/dunia.mp4: Tsumii jahil di dunia 3D-nya, terhadap barang yang baru dibuat penggunanya.

Yang direkam halaman web/dunia.html sungguhan dengan logika server sungguhan (saga/server.py, data sementara). Tetikusnya digerakkan skrip ini,
dan ucapannya ditulis tangan, tidak dikarang Claude saat merekam. Waktu halamannya dibuat semu supaya tiap bingkai utuh, secepat apa pun komputernya.
Suaranya AivisSpeech 花音, gitarnya dari alat/buat_lagu.py.

    .venv\\Scripts\\python -m alat.buat_video_dunia --peramban chrome-headless-shell.exe [--pratinjau] [tujuan.mp4]
"""
import argparse
import asyncio
import base64
import io
import json
import math
import os
import subprocess
import tempfile
import time
from pathlib import Path
from unittest import mock

SEMENTARA = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
for nama in ("INGATAN", "HARIAN", "AKRAB", "DIARI", "KABAR", "BATIN", "KENANGAN", "BELAJAR", "SAHABAT", "POJOK", "BANGUNAN", "GANJALAN", "GAMBARKU"):
    os.environ["SAGA_" + nama] = f"{SEMENTARA.name}/{nama}.json"         # data pengguna tidak disentuh

import av
import miniaudio
import numpy as np
from aiohttp import ClientError, ClientSession, web
from PIL import Image

from alat.buat_lagu import R as LAJU, gitar
from saga import server
from saga.mesin import Aivis

AKAR = Path(__file__).resolve().parent.parent
L, T, FPS, PINTU = 1280, 720, 30, 8941

UCAPAN = {
    "nonton": ("penasaran", "それ、猫ですか？……まあまあ、ですね。", "Itu kucing? ...Lumayan, sih."),
    "hilang": ("jahil", "あれ、どこかに消えちゃいましたね。……知りませんけど。", "Lho, kok hilang, ya. ...Aku nggak tahu, sih."),
    "balik": ("malu", "……わ、わかりましたよ。ちゃんと返しますから。", "...I-iya, iya. Kubalikin, kok."),
    "pindah": ("bangga", "ほら、このほうが絶対かわいいです。", "Nah, di sini jauh lebih lucu."),
    "kepergok": ("panik", "べ、別に、何もしてませんけど！", "B-bukan, aku nggak ngapa-ngapain, kok!"),
    "kunci": ("cemberut", "……けち。", "...Pelit."),
}

# Dipasang sebelum halamannya dimuat: jam, acak, server, dan suaranya diganti tiruan yang dijalankan bingkai demi bingkai.
SEMU = """(() => {
  let t = 0, nomor = 0, benih = 11, rangka = []; const jam = new Map(), keluar = [], bunyi = [];
  performance.now = () => t;
  Math.random = () => { benih = benih + 0x6D2B79F5 | 0; let x = Math.imul(benih ^ benih >>> 15, 1 | benih); x = x + Math.imul(x ^ x >>> 7, 61 | x) ^ x; return ((x ^ x >>> 14) >>> 0) / 4294967296; };
  window.setTimeout = (f, ms = 0, ...a) => { jam.set(++nomor, { f, a, pada: t + ms }); return nomor; };
  window.setInterval = (f, ms = 0, ...a) => { jam.set(++nomor, { f, a, pada: t + ms, ulang: ms }); return nomor; };
  window.clearTimeout = window.clearInterval = (n) => jam.delete(n);
  window.requestAnimationFrame = (f) => { rangka.push(f); return ++nomor; };
  window.WebSocket = class { constructor() { this.readyState = 1; window.__server = this; } send(s) { keluar.push(JSON.parse(s)); } close() {} };
  let kini = null; window.__keras = [];
  window.AudioContext = class {
    constructor() { this.state = "running"; this.destination = {}; } get currentTime() { return t / 1000; } resume() { return Promise.resolve(); }
    createAnalyser() { return { connect() {}, getByteTimeDomainData(x) { const v = kini ? window.__keras[kini.n][Math.floor((t - kini.t) / 1000 * 30)] ?? 0 : 0; for (let i = 0; i < x.length; i++) x[i] = 128 + (i % 2 ? 1 : -1) * v * 127; } }; }
    decodeAudioData(b) { return Promise.resolve({ n: new Uint8Array(b)[0] }); }
    createBufferSource() { let usai; const s = { connect() {}, stop() { if (kini?.s === s) kini = null; window.clearTimeout(usai); s.onended?.(); }, start() { const n = s.buffer.n; kini = { n, t, s }; bunyi.push(n); usai = window.setTimeout(() => { kini = null; s.onended?.(); }, window.__keras[n].length / 30 * 1000); } }; return s; }
  };
  window.__detak = (ms) => {
    t += ms; for (const [n, q] of [...jam].sort((a, b) => a[1].pada - b[1].pada)) if (q.pada <= t && jam.has(n)) { if (q.ulang) q.pada = t + q.ulang; else jam.delete(n); q.f(...q.a); }
    const r = rangka; rangka = []; for (const f of r) f(t);
  };
  window.__ambil = () => JSON.stringify({ keluar: keluar.splice(0), bunyi: bunyi.splice(0), lakon: window.__dunia && [__dunia.d.kegiatan, __dunia.d.benda?.maju ?? null, !!__dunia.d.tujuan, !!__dunia.d.bawa, __dunia.d.bicara] });
})()"""
HIAS = """(() => {
  const g = document.createElement("style"); g.textContent = `#kur{position:fixed;left:0;top:0;z-index:9;pointer-events:none;filter:drop-shadow(0 1px 1px rgb(0 0 0/.35))} #kur.tekan svg{transform:scale(.8)} #kur svg{transform-origin:2px 2px;display:block}
    #tutup{position:fixed;inset:0;z-index:8;pointer-events:none;display:grid;place-content:center;gap:.4rem;text-align:center;background:#f5f4ee;opacity:0;font-family:var(--tangan)} #tutup b{font-size:64px;line-height:1.3} #tutup p{margin:0;font-size:21px} #tutup small{margin-top:1.2rem;font-size:15px;color:#625c97;line-height:1.8}`; document.head.append(g);
  const k = document.createElement("div"); k.id = "kur"; k.innerHTML = '<svg width="26" height="30" viewBox="0 0 26 30"><path d="M2 2v21l5.4-4.6 3.6 8.3 3.9-1.7-3.5-8.1 7.1-.7z" fill="#fff" stroke="#2a2430" stroke-width="2" stroke-linejoin="round"/></svg>';
  const t = document.createElement("div"); t.id = "tutup"; t.innerHTML = '<b>Tsumii</b><p>Awas, dia jahil.</p><small>Dunia, gerak, dan balonnya direkam dari aplikasinya. Dialognya ditulis untuk video ini.<br>Suara: AivisSpeech 花音</small>'; document.body.append(t, k);
})()"""


async def rekam_suara():
    """Mesin suara tersendiri di pintu lain, supaya Tsumii yang sedang menyala tidak terganggu."""
    mesin, hasil = Aivis("花音", alamat="http://127.0.0.1:10177"), {}
    if not await mesin.nyalakan():
        raise SystemExit("AivisSpeech belum terpasang")
    try:
        for nama, (raut, jepang, _) in UCAPAN.items():
            wav = await mesin.ucapkan(jepang, raut)
            hasil[nama] = np.array(miniaudio.decode(wav, output_format=miniaudio.SampleFormat.SIGNED16, nchannels=1, sample_rate=LAJU).samples, "f4") / 32768
    finally:
        await mesin.tutup()
    return hasil


class Panggung:
    def __init__(self, k, s, suara, tujuan, tiap):
        self.k, self.s, self.suara, self.tiap = k, s, suara, tiap
        self.n, self.merekam, self.kursor, self.lakon = 0, False, [700., 470.], []
        self.cuplikan, self.bunyi, self.usil, self.daftar = [], [], [], list(UCAPAN)
        self.wadah = av.open(str(tujuan), "w", options={"movflags": "faststart"}) if tiap == 1 else None
        if self.wadah:
            self.v = self.wadah.add_stream("libx264", rate=FPS)
            self.v.width, self.v.height, self.v.pix_fmt = L, T, "yuv420p"
            self.v.options = {"crf": "34", "preset": "slow", "tune": "animation"}         # arsirannya terus bergoyang, jadi berkasnya cepat membengkak
            self.a = self.wadah.add_stream("aac", rate=LAJU, layout="mono")

    async def js(self, kode):
        x = await self.k("Runtime.evaluate", expression=kode, returnByValue=True)
        if "exceptionDetails" in x:
            raise RuntimeError(x["exceptionDetails"].get("exception", {}).get("description", "") + "\n" + kode[:200])
        return x["result"].get("value")

    async def kirim(self, d):
        await self.js(f"__server.onmessage({{data:{json.dumps(json.dumps(d))}}})")

    async def bingkai(self, n=1):
        for _ in range(n):
            potret = self.merekam and self.n % self.tiap == 0
            x = json.loads(await self.js(f"__lukis={json.dumps(potret)};__detak({1000 / FPS});__ambil()"))
            self.lakon = x["lakon"]
            for b in x["bunyi"]:
                self.bunyi.append((self.n, self.daftar[b]))
            for d in x["keluar"]:
                if d["jenis"] == "olah":
                    await self.s.olah(d)
                    if d["aksi"] == "coret":
                        self.s.bangunan.namai(self.s.bangunan.d["benda"][-1]["id"], "kucing")
                        await self.s.kirim_bangunan()
                elif d["jenis"] == "usil":
                    self.usil.append(d["hasil"])
                    await self.s.usai_usil(d)
            if not self.merekam:
                continue
            if potret:
                q = await self.k("Page.captureScreenshot", format="jpeg", quality=94, optimizeForSpeed=True)
                im = Image.open(io.BytesIO(base64.b64decode(q["data"]))).convert("RGB")
                if self.wadah:
                    self.wadah.mux(self.v.encode(av.VideoFrame.from_image(im)))
                if self.n % 30 == 0:
                    self.cuplikan.append((self.n, im.resize((400, 225), Image.LANCZOS)))
            self.n += 1

    async def sampai(self, syarat, detik=25):
        for _ in range(int(detik * FPS)):
            await self.bingkai()
            if syarat():
                return
        raise RuntimeError(f"tidak terjadi di detik {self.n / FPS:.1f}: {self.lakon}")

    # --- tetikus dan papan ketik ---
    async def taruh_kursor(self, tekan=False):
        x, y = self.kursor
        await self.js(f"(()=>{{const k=document.getElementById('kur');k.style.transform='translate({x - 2:.1f}px,{y - 2:.1f}px)';k.className={json.dumps('tekan' if tekan else '')}}})()")

    async def tetikus(self, jenis, tekan):
        await self.k("Input.dispatchMouseEvent", type=jenis, x=self.kursor[0], y=self.kursor[1], button="left" if tekan or jenis != "mouseMoved" else "none", buttons=int(tekan), clickCount=int(jenis != "mouseMoved"))
        await self.taruh_kursor(tekan)

    async def ke(self, x, y, n=None, tekan=False):
        (a, b), jauh = self.kursor, math.dist(self.kursor, (x, y))
        n = n or max(6, min(26, round(jauh / 26)))
        for i in range(1, n + 1):
            u = i / n if tekan else (1 - math.cos(i / n * math.pi)) / 2
            self.kursor = [a + (x - a) * u, b + (y - b) * u - (0 if tekan else math.sin(u * math.pi) * jauh * .06)]
            await self.tetikus("mouseMoved", tekan)
            await self.bingkai()

    async def klik(self):
        await self.tetikus("mousePressed", True)
        await self.bingkai(3)
        await self.tetikus("mouseReleased", False)
        await self.bingkai(4)

    async def tombol(self, nama):
        p = await self.js(f"(()=>{{const b=[...document.querySelectorAll('#alat button,#gambar')].find(b=>(b.getAttribute('aria-label')||b.textContent)==={json.dumps(nama)});if(!b)return null;const r=b.getBoundingClientRect();return [r.x+r.width*.55,r.y+r.height*.55]}})()")
        if not p:
            raise RuntimeError(f"tombol {nama} tidak ada")
        await self.ke(*p)
        await self.klik()

    async def tanah(self, x, z, y=0.):
        return await self.js(f"(()=>{{const v=__dunia.tubuh.puncak.clone().set({x},{y},{z}).project(__dunia.kamera);return [(v.x+1)/2*innerWidth,(1-v.y)/2*innerHeight]}})()")

    async def ke_tanah(self, x, z, y=0.):
        """Kameranya masih bergeser selagi tetikusnya berjalan, jadi dibidik ulang di ujungnya."""
        await self.ke(*await self.tanah(x, z, y))
        await self.ke(*await self.tanah(x, z, y), n=4)

    async def gores(self, titik, n):
        """Satu goresan di lembarnya; titik dari 0 sampai 1, dari kiri atas."""
        layar = await self.js(f"{json.dumps(titik)}.map(([x,y])=>{{const v=__dunia.tubuh.puncak.clone().set(x-.5,.5-y,0);__dunia.admin.bidang.lembar.localToWorld(v).project(__dunia.kamera);return [(v.x+1)/2*innerWidth,(1-v.y)/2*innerHeight]}})")
        await self.ke(*layar[0], n=5)
        await self.tetikus("mousePressed", True)
        for i, p in enumerate(layar[1:], 1):
            self.kursor = p
            await self.tetikus("mouseMoved", True)
            if i * n // len(layar) != (i - 1) * n // len(layar):
                await self.bingkai()
        await self.tetikus("mouseReleased", False)
        await self.bingkai()

    async def ucap(self, nama, tunggu=True):
        raut, jepang, arti = UCAPAN[nama]
        await self.kirim({"jenis": "ucap", "kalimat": arti, "asli": jepang, "ekspresi": raut, "audio": base64.b64encode(bytes([self.daftar.index(nama)])).decode()})
        await self.kirim({"jenis": "selesai"})
        if tunggu:
            await self.bingkai(round(len(self.suara[nama]) / LAJU * FPS) + 14)

    async def ketik(self, teks):
        p = await self.js("(()=>{const r=document.getElementById('teks').getBoundingClientRect();return [r.x+r.width*.3,r.y+r.height*.6]})()")
        await self.ke(*p)
        await self.klik()
        for i in range(1, len(teks) + 1):
            await self.js(f"(()=>{{const t=document.getElementById('teks');t.focus();t.value={json.dumps(teks[:i])};if({i}===1)t.dispatchEvent(new Event('input'))}})()")
            await self.bingkai(2)
        await self.bingkai(8)
        await self.js("document.getElementById('kirim').requestSubmit();document.getElementById('teks').blur()")
        await self.s.soal_barangnya(teks)               # yang menjalankan permintaannya tetap kode aplikasinya

    def tutup(self):
        if self.wadah:
            self.wadah.mux(self.v.encode())
            f = av.AudioFrame.from_ndarray((self.campuran() * 32000).clip(-32767, 32767).astype("<i2")[None], format="s16", layout="mono")
            f.sample_rate = LAJU
            self.wadah.mux(self.a.encode(f))
            self.wadah.mux(self.a.encode())
            self.wadah.close()

    def campuran(self):
        n, acak = self.n * LAJU // FPS, np.random.default_rng(5)
        petik = gitar(("C G Am Em F C F G " * 6).split(), 4, 60 / 92, acak)[:n]
        musik = np.zeros(n)
        musik[:len(petik)] = petik / np.abs(petik).max() * .2
        redup, suara = np.ones(n), np.zeros(n)
        for pada, nama in self.bunyi:
            i, x = pada * LAJU // FPS, self.suara[nama][:max(0, n - pada * LAJU // FPS)]
            suara[i:i + len(x)] += x * .92 / np.abs(self.suara[nama]).max()
            redup[max(0, i - LAJU // 5):i + len(x) + LAJU // 4] = .42
        halus = LAJU // 5
        redup = np.convolve(np.pad(redup, halus, "edge"), np.ones(halus) / halus, "same")[halus:-halus]
        ujung = np.minimum(1, np.minimum(np.arange(n) / (LAJU * .6), (n - np.arange(n)) / (LAJU * 1.6)))
        return musik * redup * ujung + suara


def lingkar(x, y, r, n=22, mulai=0.):
    return [[x + math.cos(mulai + i / n * math.tau) * r * .75, y + math.sin(mulai + i / n * math.tau) * r] for i in range(n + 1)]


async def lakon(p):
    """Ceritanya dari awal sampai akhir."""
    s, b = p.s, p.s.bangunan
    benda = lambda nama: b.bernama(nama)
    ulah = lambda nama, apa, dekat: s.berulah(benda(nama), apa, dekat)
    await p.js("(()=>{const d=__dunia.d;d.x=-1.5;d.z=2.2;d.mulai('diam',30)})()")
    await p.bingkai(120)
    p.merekam = True
    await p.bingkai(24)

    # Menggambar kucing
    await p.tombol("Gambar & bangun")
    await p.bingkai(22)
    await p.ke_tanah(.6, 4.2)
    await p.klik()
    await p.bingkai(42)
    await p.tombol("Isi warna") if not await p.js("__dunia.admin.bidang.isi") else None
    await p.tombol("Oranye")
    await p.gores(lingkar(.5, .7, .2), 16)
    await p.gores(lingkar(.5, .38, .17), 14)
    await p.gores([[.39, .30], [.385, .25], [.39, .13], [.42, .18], [.47, .24], [.39, .30]], 7)
    await p.gores([[.61, .30], [.615, .25], [.61, .13], [.58, .18], [.53, .24], [.61, .30]], 7)
    await p.gores([[.62, .82], [.72, .79], [.8, .7], [.78, .57], [.83, .54], [.87, .68], [.81, .83], [.66, .9], [.62, .82]], 8)
    await p.ucap("nonton", False)
    await p.tombol("Hitam")
    await p.gores(lingkar(.45, .36, .022, 10), 5)
    await p.gores(lingkar(.55, .36, .022, 10), 5)
    await p.tombol("Isi warna")
    await p.gores([[.455, .425], [.462, .44], [.478, .447], [.492, .44], [.5, .425], [.508, .44], [.522, .447], [.538, .44], [.545, .425]], 7)
    await p.sampai(lambda: not p.lakon[4], 6)
    await p.tombol("Jadikan nyata")
    await p.sampai(lambda: benda("kucing"), 4)
    await p.bingkai(66)

    # Menaruh lampu dan rumah
    await p.tombol("Taruh benda")
    await p.bingkai(45)
    await p.tombol("Lampu")
    await p.ke_tanah(2.8, -.6)
    await p.klik()
    await p.tombol("Rumah")
    await p.ke_tanah(-4.2, 1.6)
    await p.klik()
    await p.bingkai(12)
    await p.tombol("Tutup")
    await p.ke(1010, 560)
    await p.bingkai(30)

    # Lampunya dihapus, lalu diminta balik
    await ulah("lampu", "hapus", "kolam")
    await p.sampai(lambda: p.usil)
    await p.bingkai(14)
    await p.ucap("hilang")
    await p.ketik("heh, lampuku mana? balikin!")
    await p.bingkai(20)
    await p.ucap("balik")
    p.usil.clear()

    # Kucingnya hampir dihapus, dan dia kepergok
    await ulah("kucing", "hapus", "kolam")
    await p.sampai(lambda: p.lakon[0] == "hapus" and p.lakon[1] is not None and p.lakon[1] < .74)
    await p.ke(*await p.js("(()=>{const v=__dunia.tubuh.puncak.clone();v.y-=.7;v.project(__dunia.kamera);return [(v.x+1)/2*innerWidth,(1-v.y)/2*innerHeight]})()"), n=16)
    await p.klik()
    await p.sampai(lambda: p.usil, 2)
    await p.bingkai(16)
    await p.ucap("kepergok")
    await p.bingkai(10)

    # Dikunci
    await p.tombol("Gambar & bangun")
    await p.tombol("Atur")
    await p.bingkai(24)
    k = benda("kucing")
    await p.ke_tanah(k["x"], k["z"], 1.)
    await p.klik()
    await p.tombol("Kunci")
    await p.bingkai(12)
    await p.tombol("Tutup")
    await p.ke(1130, 560)
    await p.bingkai(20)
    await p.ucap("kunci")
    p.usil.clear()

    # Balasannya: rumahnya digotong
    await ulah("rumah", "pindah", "kolam")
    await p.ke(1130, 520)
    await p.sampai(lambda: p.usil, 30)
    await p.bingkai(10)
    await p.ucap("pindah")
    await p.bingkai(14)
    print("usil", p.usil, "| kunci", benda("kucing").get("kunci"), "| benda", [(x["nama"], round(x["x"], 1), round(x["z"], 1), x["maju"]) for x in b.d["benda"]])
    for i in range(1, 13):
        await p.js(f"document.getElementById('tutup').style.opacity={i / 12};document.getElementById('kur').style.opacity={1 - i / 12}")
        await p.bingkai()
    await p.bingkai(78)


async def utama(a):
    suara = await rekam_suara()
    s = server.buat_app({**json.loads((AKAR / "setelan.contoh.json").read_text("utf-8")), "kabar": False, "kendali": False, "peka_laptop": False, "suara_aivis": "", "kontak_wikipedia": ""}, pantau_nyala=False)[server.KUNCI]
    s.mulai_bicara = mock.Mock(return_value=True)       # ucapannya sudah ditulis di UCAPAN
    halaman = web.Application()
    halaman.router.add_static("/", AKAR / "web")
    r = web.AppRunner(halaman)
    await r.setup()
    await web.TCPSite(r, "127.0.0.1", PINTU).start()
    peramban = subprocess.Popen([a.peramban, f"--remote-debugging-port={PINTU + 700}", "--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist", "--mute-audio", f"--window-size={L},{T}", f"--user-data-dir={SEMENTARA.name}/peramban", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    tujuan = Path(a.tujuan or AKAR / "media/dunia.mp4")
    try:
        async with ClientSession() as sesi:
            for _ in range(80):
                try:
                    tab = await (await sesi.get(f"http://127.0.0.1:{PINTU + 700}/json")).json()
                    break
                except ClientError:
                    await asyncio.sleep(.15)
            async with sesi.ws_connect(tab[0]["webSocketDebuggerUrl"], max_msg_size=0) as w:
                nomor = 0

                async def k(metode, **isi):
                    nonlocal nomor
                    nomor += 1
                    n = nomor
                    await w.send_json({"id": n, "method": metode, "params": isi})
                    while True:
                        d = json.loads((await asyncio.wait_for(w.receive(), 30)).data)
                        if d.get("method") == "Runtime.exceptionThrown":
                            print("GALAT", d["params"]["exceptionDetails"].get("exception", {}).get("description", "")[:600])
                        if d.get("id") == n:
                            if "error" in d:
                                raise RuntimeError(f"{metode}: {d['error']}")
                            return d["result"]
                p = Panggung(k, s, suara, tujuan, a.tiap)
                s.dunia.ws = type("Halaman", (), {"closed": False, "send_json": lambda _, d: p.kirim(d)})()
                await k("Runtime.enable")
                await k("Page.enable")
                await k("Emulation.setDeviceMetricsOverride", width=L, height=T, deviceScaleFactor=1, mobile=False)
                await k("Page.addScriptToEvaluateOnNewDocument", source=SEMU)
                await k("Page.navigate", url=f"http://127.0.0.1:{PINTU}/dunia.html?jam=11")
                for _ in range(150):
                    if await p.js("!!window.__dunia"):
                        break
                    await asyncio.sleep(.1)
                keras = [[round(float(np.sqrt((x[i:i + LAJU // FPS] ** 2).mean())), 4) for i in range(0, len(x), LAJU // FPS)] for x in suara.values()]
                await p.js(f"window.__keras={json.dumps(keras)};window.__lukis=true;(()=>{{const g=__dunia.gl,r=g.render.bind(g);g.render=(...a)=>{{if(__lukis)r(...a)}}}})();{HIAS};__server.onopen()")
                await p.taruh_kursor()
                mulai = time.time()
                try:
                    await lakon(p)
                finally:
                    papan = Image.new("RGB", (400 * 6, 225 * max(1, math.ceil(len(p.cuplikan) / 6))))
                    for i, (_, im) in enumerate(p.cuplikan):
                        papan.paste(im, (i % 6 * 400, i // 6 * 225))
                    papan.save(AKAR / ".cache-suara/papan.png")
                p.tutup()
                print(f"{p.n / FPS:.1f} detik, dibuat dalam {time.time() - mulai:.0f} detik", f"{tujuan.stat().st_size / 1e6:.1f} MB" if p.wadah else "(pratinjau)", [(round(n / FPS, 1), x) for n, x in p.bunyi])
    finally:
        peramban.terminate()
        await r.cleanup()


if __name__ == "__main__":
    q = argparse.ArgumentParser()
    q.add_argument("tujuan", nargs="?")
    q.add_argument("--peramban", required=True)
    q.add_argument("--pratinjau", dest="tiap", action="store_const", const=30, default=1, help="hanya cuplikan tiap detik, ke .cache-suara/papan.png")
    asyncio.run(utama(q.parse_args()))
    SEMENTARA.cleanup()

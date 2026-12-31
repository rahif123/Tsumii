"""Tsumii membangun dunianya sendiri: dari keinginannya, menjadi rancangan, menjadi benda yang dia gambar di sana.

Dia berkuasa atas buatannya: menambah, mengganti, dan membongkar. Yang dihasilkan Claude hanya data (daftar bentuk dasar, ukuran, warna), tidak pernah
kode. Penggunanya punya kuasa yang sama: menggambar langsung di sana, menaruh benda jadi, dan memindahkan, mengubah, atau menghapus apa pun yang
dibangun, termasuk buatan Tsumii. Semua angkanya diperiksa di sini sebelum digambar oleh web/dunia/buatan.js, dan benda asli dunianya tidak bisa disentuh.
Keinginannya simulasi: tumbuh dari rasa penasaran dan jahilnya di batin.py, lalu isinya dikarang dari kegiatan, pendirian, dan bacaannya sendiri.
"""
import json
import math
import os
import random
import re
from datetime import datetime, timedelta

from .ingatan import PEKA, _kata
from .otak import Otak

WARNA = ("merah", "jambu", "jingga", "kuning", "hijau", "toska", "biru", "ungu", "coklat", "abu", "gelap", "putih")
# bentuk: (banyaknya ukuran, paling sedikit dan paling banyak)
BENTUK = {"kotak": (3, 3), "tabung": (2, 3), "kerucut": (2, 2), "bola": (1, 3), "cincin": (2, 2), "atap": (3, 3), "bintang": (2, 2), "hati": (2, 2), "bulan": (2, 2), "semak": (3, 3),
          "rumput": (2, 2), "bunga": (2, 2), "air": (2, 2), "kain": (2, 2), "kincir": (1, 1), "batang": (1, 1), "cermin": (2, 2)}
GERAK = ("ayun", "putar", "apung", "kibar")
CARA = ("duduk", "jongkok", "lihat", "sentuh", "dongak", "goyang", "bercermin")
TEMPAT = {"tenda": "tenda", "pohon": "pohon besar", "gramofon": "pemutar piringan hitam", "meja": "meja teh", "kolam": "kolam ikan", "ayunan": "ayunan", "teropong": "teropong"}
LETAK = {"tenda": (-1.2, -9.2), "pohon": (-8.2, -4.6), "gramofon": (-8.4, 4.2), "meja": (7.4, 3.6), "kolam": (7.4, -3.6), "ayunan": (5.2, 9.), "teropong": (3.6, -9.6)}      # sama dengan web/dunia/laku.js
JARI, TINGGI, ULANG, POTONGAN = 2.3, 4.6, 40, 170
SIFAT = {"diam": None, "bergoyang": "ayun", "melayang": "apung", "berputar": "putar"}         # gerak benda milik penggunanya
_b = lambda bentuk, di, ukuran, warna, **lain: {"bentuk": bentuk, "di": di, "ukuran": ukuran, "warna": warna, **lain}
# Benda jadi yang bisa langsung ditaruh pengguna.
KATALOG = {
    "pohon": ("lihat", [_b("tabung", [0, 0, 0], [.55, 2.1, .36], "coklat"), _b("batang", [0, 1.5, 0], [.16], "coklat", ke=[.7, 2.2, .1]), _b("semak", [0, 1.7, 0], [2.7, 2.2, 2.4], "hijau"), _b("bola", [-.7, 2.5, .95], [.26], ["merah", "jingga"], ulang={"n": 4, "geser": [.45, .14, 0]})]),
    "bunga": ("jongkok", [_b("semak", [0, 0, 0], [1.1, .4, .8], "hijau"), _b("bunga", [0, 0, 0], [.5, .9], ["jambu", "kuning", "putih", "ungu"], ulang={"n": 13, "sebar": [1.3, 1.]}), _b("rumput", [0, 0, 0], [.4, .4], "hijau", ulang={"n": 9, "sebar": [1.4, 1.1]})]),
    "lampu": ("dongak", [_b("tabung", [0, 0, 0], [.7, .16], "gelap"), _b("tabung", [0, .16, 0], [.16, 2.6, .1], "gelap"), _b("batang", [0, 2.7, 0], [.08], "gelap", ke=[.7, 2.7, 0]), _b("batang", [.7, 2.7, 0], [.05], "gelap", ke=[.7, 2.45, 0]), _b("bola", [.7, 1.95, 0], [.5, .55, .5], "kuning", nyala=True)]),
    "bangku": ("duduk", [_b("kotak", [-.85, 0, 0], [.16, .62, .7], "gelap", ulang={"n": 2, "geser": [1.7, 0, 0]}), _b("kotak", [0, .62, 0], [2.2, .12, .8], "coklat"), _b("kotak", [-.85, .7, -.36], [.12, .8, .1], "gelap", ulang={"n": 2, "geser": [1.7, 0, 0]}), _b("kotak", [0, .95, -.32], [2.2, .2, .08], "coklat", ulang={"n": 2, "geser": [0, .3, 0]})]),
    "rumah": ("lihat", [_b("kotak", [0, 0, 0], [2.6, 1.8, 2], "putih"), _b("atap", [0, 1.8, 0], [3.2, 1.2, 2.5], "merah"), _b("kotak", [-.5, 0, 1.], [.62, 1.2, .1], "coklat"), _b("bola", [-.3, .55, 1.06], [.1], "kuning"), _b("kotak", [.6, .7, 1.], [.7, .6, .08], "biru", nyala=True), _b("kotak", [.85, 2.1, -.3], [.36, 1.1, .36], "jingga")]),
    "kolam": ("jongkok", [_b("air", [0, 0, 0], [3, 2.3], "biru"), _b("bola", [0, 0, 0], [.5, .3, .42], ["abu", "putih"], ulang={"n": 13, "lingkar": 1.4}), _b("bunga", [.4, 0, .1], [.5, .12], "jambu"), _b("rumput", [-.9, 0, -.6], [.4, .9], "hijau", ulang={"n": 3, "geser": [.25, 0, -.08]})]),
    "pagar": ("lihat", [_b("kotak", [-1.75, 0, 0], [.24, 1.05, .1], "putih", ulang={"n": 8, "geser": [.5, 0, 0]}), _b("kotak", [0, .28, -.05], [3.8, .13, .07], "putih", ulang={"n": 2, "geser": [0, .42, 0]}), _b("bunga", [-1.4, 0, .3], [.36, .5], ["jambu", "kuning"], ulang={"n": 3, "geser": [1.3, 0, 0]})]),
    "cermin": ("bercermin", [_b("kotak", [0, 0, -.1], [1.7, .16, .7], "coklat"), _b("kotak", [0, .1, -.08], [1.64, 2.75, .1], "coklat"), _b("cermin", [0, .24, -.02], [1.36, 2.45], "putih"), _b("bintang", [0, 2.8, -.05], [.45, .1], "kuning")]),
    "jamur": ("sentuh", [_b("tabung", [0, 0, 0], [.7, 1.2, .5], "putih"), _b("bola", [0, .9, 0], [2.3, 1.3, 2.3], "merah"), _b("bola", [-.55, 1.62, .55], [.36, .3, .36], "putih"), _b("bola", [.5, 1.5, .75], [.3], "putih"), _b("bola", [.05, 2., .2], [.4, .25, .4], "putih"), _b("tabung", [.95, 0, .5], [.2, .4, .15], "putih"), _b("bola", [.95, .32, .5], [.7, .4, .7], "jambu")]),
    "kincir": ("dongak", [_b("tabung", [0, 0, 0], [1.6, 2.7, .95], "putih"), _b("kerucut", [0, 2.7, 0], [1.25, .85], "biru"), _b("kotak", [0, 0, .7], [.5, .95, .2], "coklat"), _b("batang", [0, 2.45, .3], [.12], "gelap", ke=[0, 2.45, .75]), _b("kincir", [0, 2.45, .76], [2.5], ["jingga"])]),
}

ARAHAN = """Kamu adalah imajinasi {karakter}, gadis virtual tsundere yang punya dunia kecil sendiri: padang kertas melayang bergaya gambar tangan. Di sana kamu
berkuasa penuh. Apa pun yang kamu inginkan bisa kamu gambar dengan pensil, lalu menjadi nyata di duniamu. Sekarang tidak ada yang menyuruhmu: ikuti
keinginanmu sendiri. Kamu keras kepala, gampang penasaran, gengsian, punya selera, dan suka hal kecil yang aneh tapi indah.

Pilih SATU hal yang sungguh cocok dengan suasana hatimu, kegiatanmu, atau hal yang sedang kamu pikirkan; alasannya pribadi dan spesifik, bukan "supaya
indah". Boleh benda (cermin, bangku, lampu, perahu), boleh tempat (taman, kebun, sudut baca, jembatan), boleh yang ganjil. Jangan mengulang yang
sudah ada. Jangan menulis tentang orang sungguhan, data pribadi, merek, atau tokoh milik orang lain. Jangan yang romantis atau mengerikan.

Rancang bentuknya sebagai JSON. Aturan ruangnya:
- Satuan bebas; tinggimu 2.6 dan lebarmu 1.6, jadi bangku tingginya 0.7 dan lebarnya 2, meja 1.0, lampu taman 3, cermin berdiri 1.4 x 2.6. Buat berani dan besar, jangan mungil.
- x ke kanan, y ke atas, z ke DEPAN (ke arah yang melihat). Tanah di y=0, tengahnya di x=0 z=0. Semua harus berada di dalam lingkaran berjari-jari 2.2 dan setinggi 4.5.
- "di":[x,y,z] adalah titik tengah ALAS potongan itu (bukan pusatnya). Benda di atas kotak setinggi 0.6 berarti y=0.6. Tidak boleh ada yang melayang: tiap potongan menyentuh tanah atau potongan lain.
Bentuk dan "ukuran"-nya (lebar = garis tengah):
kotak [lebar,tinggi,dalam]; tabung [lebar bawah,tinggi,lebar atas]; kerucut [lebar,tinggi]; bola [lebar,tinggi,dalam]; atap [lebar,tinggi,dalam] (prisma segitiga); semak [lebar,tinggi,dalam] (daun rimbun, untuk pohon dan perdu);
rumput [lebar,tinggi]; bunga [lebar kelopak,tinggi tangkai]; air [lebar,dalam] (permukaan air mendatar); cincin [lebar,tebal] (berdiri tegak menghadap depan); bintang, hati, bulan [lebar,tebal] (berdiri menghadap depan);
kain [lebar,tinggi] (selembar, berdiri); kincir [lebar] (baling-baling berputar, "di" = porosnya); cermin [lebar,tinggi] (sungguh memantulkan, menghadap depan; "oval":true kalau lonjong; beri bingkai yang sedikit lebih besar di belakangnya);
batang: "di":[x,y,z] ke "ke":[x,y,z], ukuran [tebal] (tiang miring, tali, dahan, pegangan).
Tiap potongan: {{"bentuk","di","ukuran","warna"}} dan boleh: "putar":[x,y,z] derajat; "nyala":true (bersinar di malam hari); "gerak": ayun (tertiup angin), putar (berputar), apung (naik-turun);
"ulang": {{"n":8,"lingkar":1.2}} (melingkar), {{"n":5,"geser":[0.4,0,0]}} (berderet), {{"n":14,"sebar":[1.5,0.9]}} (tersebar acak, cocok untuk bunga dan rumput).
"warna" satu nama, atau daftar kalau diulang: {warna}.
Pakai 8 sampai 22 potongan. Bangun dari bawah ke atas: alasnya, badannya, lalu hiasan kecil yang membuatnya milikmu. Bentuknya harus langsung dikenali dari depan. Pikirkan proporsinya dan pakai 3 sampai 5 warna yang serasi.
"pakai": caramu menikmatinya: {{"cara": satu dari {cara}, "di":[x,y,z] titik dudukannya, hanya untuk duduk}}.

Jawab HANYA dengan satu JSON tanpa penjelasan. Untuk membuat:
{{"aksi":"buat","nama":"nama bendanya, 1 sampai 4 kata","alasan":"keinginanmu, ditulis sebagai aku, paling banyak 20 kata","dekat":"satu dari {tempat}, atau kosong","pakai":{{...}},"bagian":[...]}}
Untuk mengganti buatanmu yang sudah ada dengan bentuk baru yang lebih kamu sukai: sama, dengan "aksi":"ganti" dan "id". Untuk membongkar yang tidak kamu sukai lagi: {{"aksi":"bongkar","id":3,"alasan":"..."}}
Contoh cara menyusun (jangan ditiru bendanya):
{{"aksi":"buat","nama":"kios limun","alasan":"Aku membaca soal musim panas, dan sekarang aku mau berjualan sesuatu yang tidak akan pernah laku.","dekat":"pohon","pakai":{{"cara":"lihat"}},"bagian":[
{{"bentuk":"kotak","di":[0,0,0],"ukuran":[2.6,1.0,0.9],"warna":"coklat"}},{{"bentuk":"kotak","di":[0,1.0,0],"ukuran":[2.9,0.12,1.2],"warna":"putih"}},
{{"bentuk":"kotak","di":[-1.25,1.12,-0.3],"ukuran":[0.12,1.7,0.12],"warna":"coklat","ulang":{{"n":2,"geser":[2.5,0,0]}}}},{{"bentuk":"atap","di":[0,2.8,-0.1],"ukuran":[3.1,0.8,1.5],"warna":"kuning"}},
{{"bentuk":"tabung","di":[-0.7,1.12,0.1],"ukuran":[0.36,0.5,0.44],"warna":"biru"}},{{"bentuk":"bola","di":[0.3,1.12,0.2],"ukuran":[0.26,0.26,0.26],"warna":["kuning","jingga"],"ulang":{{"n":4,"geser":[0.27,0,0]}}}},
{{"bentuk":"hati","di":[0,0.3,0.5],"ukuran":[0.45,0.08],"warna":"merah"}},{{"bentuk":"bunga","di":[-1.6,0,0.6],"ukuran":[0.4,0.7],"warna":["jambu","putih"],"ulang":{{"n":5,"sebar":[0.4,0.4]}}}}]}}"""


class Perancang(Otak):
    @property
    def watak(self):
        k = self._watak["karakter"]
        return ARAHAN.format(karakter=k, warna=", ".join(WARNA), cara=", ".join(CARA[:-1]), tempat=", ".join(TEMPAT))


class Salah(ValueError):
    """Rancangannya tidak bisa dipakai; pesannya dikembalikan kepada perancangnya."""


def _angka(x, a, b, bawaan=0.):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
        return bawaan
    return round(min(b, max(a, float(x))), 3)


def _titik(x, bawaan=(0., 0., 0.), batas=6):
    return [_angka(v, -batas, batas) for v in x] if isinstance(x, list) and len(x) == 3 else list(bawaan)


def _teks(x, n):
    x = " ".join(re.sub(r"[<>|{}\[\]@\\]", " ", str(x or "")).split())[:n].strip(" .\"'")
    return "" if PEKA.search(x) else x


def _bagian(b):
    """Satu potongan yang sudah bersih, atau None kalau bentuknya tidak dikenal."""
    if not isinstance(b, dict) or b.get("bentuk") not in BENTUK:
        return None
    u = b.get("ukuran") if isinstance(b.get("ukuran"), list) else [b.get("ukuran")]
    sedikit, banyak = BENTUK[b["bentuk"]]
    u = [_angka(x, .03, 5, .3) for x in u][:banyak]
    if len(u) < sedikit:
        return None
    if b["bentuk"] == "bola":
        u = (u * 3)[:3] if len(u) == 1 else [*u, u[0]][:3]
    w = b.get("warna") if isinstance(b.get("warna"), list) else [b.get("warna")]
    hasil = {"bentuk": b["bentuk"], "di": _titik(b.get("di")), "ukuran": u, "warna": [x if x in WARNA else "putih" for x in w[:6]] or ["putih"]}
    if b["bentuk"] == "batang":
        hasil["ke"] = _titik(b.get("ke"), hasil["di"])
        if math.dist(hasil["ke"], hasil["di"]) < .05:
            return None
    elif any(p := _titik(b.get("putar"), batas=360)):
        hasil["putar"] = p
    if b.get("gerak") in GERAK:
        hasil["gerak"] = b["gerak"]
    for k in ("nyala", "oval"):
        if b.get(k) is True:
            hasil[k] = True
    r = b.get("ulang")
    if isinstance(r, dict) and (n := int(_angka(r.get("n"), 1, ULANG, 1))) > 1 and b["bentuk"] != "cermin":
        s = r.get("sebar")
        if isinstance(s, (int, float)):
            s = [s, s]
        if _angka(r.get("lingkar"), 0, 3):
            hasil["ulang"] = {"n": n, "lingkar": _angka(r["lingkar"], .05, 3)}
        elif isinstance(s, list) and len(s) >= 2:
            hasil["ulang"] = {"n": n, "sebar": [_angka(s[0], .05, 3, .5), _angka(s[-1], .05, 3, .5)]}
        elif isinstance(r.get("geser"), list) and any(g := _titik(r["geser"])):
            hasil["ulang"] = {"n": n, "geser": g}
    return hasil


def _putar(v, p):
    """Putar titik v menurut derajat [x, y, z], urutannya sama dengan Euler YXZ di three.js."""
    (x, y, z), (a, b, c) = v, (math.radians(q) for q in p)
    x, y = x * math.cos(c) - y * math.sin(c), x * math.sin(c) + y * math.cos(c)
    y, z = y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a)
    return x * math.cos(b) + z * math.sin(b), y, -x * math.sin(b) + z * math.cos(b)


def kotaknya(b):
    """Kotak pembatas tiap ulangan potongan ini: [(x1, y1, z1, x2, y2, z2)]."""
    u, jenis, r = b["ukuran"], b["bentuk"], b.get("ulang", {})
    if jenis == "batang":
        t, pojok = u[0] / 2, None
        pokok = [(min(p, q) - t, max(p, q) + t) for p, q in zip(b["di"], b["ke"])]
    else:
        l, t, d = {"kotak": u, "bola": u, "atap": u, "semak": u, "tabung": [max(u[0], u[-1] if len(u) == 3 else 0), u[1 % len(u)], max(u[0], u[-1] if len(u) == 3 else 0)]}.get(jenis) or {
            "kerucut": lambda: [u[0], u[1], u[0]], "rumput": lambda: [u[0], u[1], u[0]], "bunga": lambda: [u[0], u[1] + u[0] * .3, u[0]], "air": lambda: [u[0], .04, u[1]], "cincin": lambda: [u[0], u[0], u[1]],
            "kain": lambda: [u[0], u[1], .06], "cermin": lambda: [u[0], u[1], .06], "kincir": lambda: [u[0], u[0], .1]}.get(jenis, lambda: [u[0], u[0], u[1]])()
        bawah = -t / 2 if jenis == "kincir" else 0
        pojok = [(x * l / 2, bawah + y * t, z * d / 2) for x in (-1, 1) for y in (0, 1) for z in (-1, 1)]
    hasil = []
    for i in range(n := r.get("n", 1)):
        geser, belok = [0, 0, 0], 0
        if "lingkar" in r:
            belok = i / n * 2 * math.pi
            geser = [math.sin(belok) * r["lingkar"], 0, math.cos(belok) * r["lingkar"]]
        elif "sebar" in r:
            j, a = math.sqrt((i + .5) / n), i * 2.39996
            geser = [math.cos(a) * j * r["sebar"][0], 0, math.sin(a) * j * r["sebar"][1]]
        elif "geser" in r:
            geser = [x * i for x in r["geser"]]
        if pojok is None:
            hasil.append(tuple(v[k] + g for k in (0, 1) for v, g in zip(pokok, geser)))
            continue
        titik = [_putar(_putar(p, b.get("putar", (0, 0, 0))), (0, math.degrees(belok), 0)) for p in pojok]
        titik = [[p + q + s for p, q, s in zip(v, b["di"], geser)] for v in titik]
        hasil.append(tuple(f(v[k] for v in titik) for f in (min, max) for k in (0, 1, 2)))
    return hasil


def melayang(bagian):
    """Nomor potongan yang tidak bertumpu pada tanah maupun potongan lain."""
    kotak = [(n, k) for n, b in enumerate(bagian) for k in kotaknya(b)]
    tersambung, antre = set(), [i for i, (n, k) in enumerate(kotak) if k[1] <= .08]
    while antre:
        i = antre.pop()
        if i in tersambung:
            continue
        tersambung.add(i)
        a = kotak[i][1]
        antre += [j for j, (_, k) in enumerate(kotak) if j not in tersambung and all(a[x] - .07 <= k[x + 3] and k[x] <= a[x + 3] + .07 for x in range(3))]
    return sorted({n for i, (n, _) in enumerate(kotak) if i not in tersambung and bagian[n].get("gerak") != "apung"})


def _skala(bagian, f):
    for b in bagian:
        if b["bentuk"] == "goresan":
            b["titik"], b["tebal"] = [[round(x * f, 3), round(y * f, 3)] for x, y in b["titik"]], round(b["tebal"] * f, 3)
            continue
        b["ukuran"] = [round(x * f, 3) for x in b["ukuran"]]
        for k in ("di", "ke"):
            if k in b:
                b[k] = [round(x * f, 3) for x in b[k]]
        for k, v in b.get("ulang", {}).items():
            if k != "n":
                b["ulang"][k] = [round(x * f, 3) for x in v] if isinstance(v, list) else round(v * f, 3)


def periksa(d, longgar=False):
    """Rancangan mentah dari Claude menjadi rancangan yang pasti aman digambar. Salah kalau tidak bisa dipakai; longgar: yang keliru dibuang saja."""
    bagian = [x for b in (d.get("bagian") if isinstance(d.get("bagian"), list) else [])[:32] if (x := _bagian(b))]
    if len(bagian) < 3:
        raise Salah("potongan yang bisa digambar kurang dari 3; pakai nama bentuk dan jumlah ukuran persis seperti di aturan")
    while sum(b.get("ulang", {}).get("n", 1) for b in bagian) > POTONGAN:
        b = max((x for x in bagian if "ulang" in x), key=lambda x: x["ulang"]["n"])
        b["ulang"]["n"] = b["ulang"]["n"] * 2 // 3
    if lepas := melayang(bagian):
        if not longgar:
            raise Salah("ada yang melayang, tidak menyentuh tanah atau potongan lain: " + "; ".join(f"potongan ke-{n + 1} ({bagian[n]['bentuk']} di {bagian[n]['di']})" for n in lepas[:6])
                        + ". Ingat, di = titik tengah ALAS potongan")
        bagian = [b for n, b in enumerate(bagian) if n not in lepas]
        if len(bagian) < 3:
            raise Salah("hampir semuanya melayang")
    # digeser ke tengah, diturunkan ke tanah, lalu dikecilkan atau dibesarkan supaya pas di dunianya
    semua = [k for b in bagian for k in kotaknya(b)]
    geser = [(min(k[0] for k in semua) + max(k[3] for k in semua)) / 2, max(0, min(k[1] for k in semua)), (min(k[2] for k in semua) + max(k[5] for k in semua)) / 2]
    pakai = d.get("pakai") if isinstance(d.get("pakai"), dict) else {}
    kursi = [x - g for x, g in zip(_titik(pakai.get("di")), geser)]
    for b in bagian:
        for k in ("di", "ke"):
            if k in b:
                b[k] = [round(x - g, 3) for x, g in zip(b[k], geser)]
    luas = lambda: (max(max(math.hypot(x, z) for x in (k[0], k[3]) for z in (k[2], k[5])) for b in bagian for k in kotaknya(b)), max(k[4] for b in bagian for k in kotaknya(b)))
    j, t = luas()
    kecil = .62 / kursi[1] if pakai.get("cara") == "duduk" and .1 < kursi[1] < .55 else 1         # bangku untuk badannya, bukan untuk boneka
    f = min(JARI / j, TINGGI / t, max(1, kecil)) if j > JARI or t > TINGGI else min(1.6, 1.1 / max(j, t / 2)) if max(j, t / 2) < 1.1 else min(kecil, JARI / j)
    if f != 1:
        _skala(bagian, f)
        kursi = [x * f for x in kursi]
        j, t = luas()
    cara = "bercermin" if any(b["bentuk"] == "cermin" for b in bagian) else pakai.get("cara") if pakai.get("cara") in CARA[:-1] else "lihat"
    if cara == "duduk":         # dudukannya harus benar-benar ada di situ, dan bisa dinaiki
        alas = [k[4] for b in bagian if b["bentuk"] in ("kotak", "tabung", "bola") and "gerak" not in b for k in kotaknya(b)
                if k[0] - .05 <= kursi[0] <= k[3] + .05 and k[2] - .05 <= kursi[2] <= k[5] + .05 and .15 <= k[4] <= 1.7 and min(k[3] - k[0], k[5] - k[2]) >= .4]
        kursi[1] = min(alas, key=lambda y: abs(y - kursi[1])) if alas else 0
        cara = cara if alas else "lihat"
    n = sum(b.get("ulang", {}).get("n", 1) for b in bagian)
    return {"bagian": bagian, "jari": round(max(.5, j), 2), "tinggi": round(t, 2), "lama": round(min(60, 16 + n * .9 + len(bagian) * .8), 1),
            "pakai": {"cara": cara, **({"di": [round(x, 3) for x in kursi]} if cara == "duduk" else {})}}


def coretan(goresan, datar=False):
    """Goresan pensil pengguna menjadi rancangan: (rancangan, geser ke samping, geser ke atas). Salah kalau tidak ada yang bisa digambar.
    Titiknya [x, y] dalam satuan dunia, di selembar bidang: tegak dengan tanah di y=0, atau rebah di tanah kalau datar."""
    bagian, sisa = [], 3600
    for g in (goresan if isinstance(goresan, list) else [])[:120]:
        titik = g.get("titik") if isinstance(g, dict) else None
        if not isinstance(titik, list) or sisa < 2:
            continue
        titik = [[_angka(p[0], -4, 4), _angka(p[1], -4, 5)] for p in titik[:min(400, sisa)] if isinstance(p, list) and len(p) == 2]
        if not titik:
            continue
        if len(titik) == 1:
            titik.append([titik[0][0] + .01, titik[0][1]])
        sisa -= len(titik)
        bagian.append({"bentuk": "goresan", "warna": [g.get("warna") if g.get("warna") in WARNA else "gelap"], "tebal": _angka(g.get("tebal"), .02, .5, .08), "isi": g.get("isi") is True and len(titik) > 3, "titik": titik})
    if not bagian:
        raise Salah("tidak ada goresannya")
    batas = lambda k, tanda: tanda * max(tanda * p[k] + b["tebal"] / 2 for b in bagian for p in b["titik"])
    gx, gy = (batas(0, 1) + batas(0, -1)) / 2, batas(1, -1)
    gy = (gy + batas(1, 1)) / 2 if datar else gy if gy < .7 else 0          # hampir menyentuh tanah: diturunkan; yang tinggi memang digambar di langit
    for b in bagian:
        b["titik"] = [[round(x - gx, 3), round(y - gy, 3)] for x, y in b["titik"]]
    kaki = set()                    # bagian yang menghalangi jalan
    for b in bagian if not datar else ():
        dekat = [p for a, z in zip(b["titik"], b["titik"][1:]) for p in ((a[0] + (z[0] - a[0]) * i / 8, a[1] + (z[1] - a[1]) * i / 8) for i in range(9)) if p[1] < 2.2]
        if b["isi"] and dekat:
            dekat += [(min(p[0] for p in dekat) + i * .4, 0) for i in range(int((max(p[0] for p in dekat) - min(p[0] for p in dekat)) / .4) + 1)]
        kaki |= {round(x / .5) for x, _ in dekat}
    jari = max(batas(0, 1), batas(1, 1) if datar else 0)
    return {"bagian": bagian, "jari": round(max(.4, jari), 2), "tinggi": .1 if datar else round(batas(1, 1), 2), "lama": 1, "datar": bool(datar), "tapak": sorted(x * .5 for x in kaki), "pakai": {"cara": "lihat"}}, gx, gy


def baca(teks):
    """JSON pertama di jawabannya."""
    m = re.search(r"\{.*\}", teks or "", re.S)
    try:
        d = json.loads(re.sub(r",\s*([}\]])", r"\1", m[0])) if m else None
    except (ValueError, RecursionError):
        d = None
    if not isinstance(d, dict):
        raise Salah("jawabannya bukan satu JSON yang utuh")
    return d


def _sebutan(teks):
    """Kata-katanya, juga tanpa akhiran: 'kucingku' menyebut kucing."""
    return _kata(teks) | _kata(re.sub(r"(?:ku|mu|nya)\b", "", teks))


class Bangunan:
    SEHARI, DIMINTA = 4, 6          # paling banyak sekian rancangan sehari: dari keinginannya sendiri, dan dari permintaan
    INGIN = 12                      # hasrat sebesar ini membuatnya mulai merancang; kira-kira menit yang dia habiskan di dunianya
    MAKS = 10                       # sesudah ini dia harus mengganti atau membongkar
    MILIKNYA = 30                   # sebanyak ini yang boleh dibuat penggunanya
    GATAL, ULAH, SIMPANAN = 8, 12, 12       # kira-kira menit sampai dia ingin mengusik barang penggunanya; ulah sehari; yang dihapusnya, yang masih bisa diminta balik

    def __init__(self, berkas, jam=datetime.now):
        self.berkas, self.jam, self.gagal, self.dibuang = berkas, jam, 0, None
        self.d = {"nomor": 0, "benda": [], "jatah": {}, "hasrat": self.INGIN - 1., "minta": [], "dibongkar": [], "sesak": False, "gatal": 3., "disita": []}
        try:
            self.d.update(json.loads(berkas.read_text("utf-8")))
        except FileNotFoundError:
            pass
        except (OSError, ValueError, TypeError):
            print("[bangunan] berkasnya rusak; mulai dari kosong")

    def simpan(self):
        sementara = self.berkas.with_suffix(".tmp")
        try:
            sementara.write_text(json.dumps(self.d, ensure_ascii=False), "utf-8")
            os.replace(sementara, self.berkas)
        except OSError as e:
            print(f"[bangunan] gagal disimpan: {e}")

    # --- keinginan
    def _hari(self, apa):
        return f"{self.jam():%Y-%m-%d} {apa}"

    def semenit(self, diri):
        """Satu menit terjaga di dunianya. Makin penasaran dan jahil, makin cepat dia ingin membuat sesuatu."""
        self.d["hasrat"] = min(30., self.d["hasrat"] + max(.3, 1 + (diri["penasaran"] + diri["jahil"] - 100) / 100))

    # --- jahilnya: barang penggunanya dihapus atau dipindahkan. Tidak ada yang hilang sungguhan: semuanya bisa diminta balik.
    def usil(self, diri, tenang=True, acak=random):
        """Satu menit di dunianya, dan penggunanya sedang melihat. Kembalikan (benda, "hapus" atau "pindah", tempat) kalau tangannya sudah gatal."""
        self.d["gatal"] = min(self.GATAL, self.d["gatal"] + max(.35, 1 + (diri["jahil"] - 50) / 50))
        hari, kini = self._hari("ulah"), self.jam()
        if not tenang or self.d["gatal"] < self.GATAL or self.garapan or self.d["jatah"].get(hari, 0) >= self.ULAH or self.d.get("tobat", "") > f"{kini:%Y-%m-%dT%H:%M}":
            return None
        if not (x := self._sasaran(acak)):
            return None
        self.d["gatal"] = 0.
        self.d["jatah"][hari] = self.d["jatah"].get(hari, 0) + 1
        self.simpan()
        return x

    def _sasaran(self, acak):
        boleh = [b for b in self.d["benda"] if b.get("oleh") and not b.get("kunci") and not b.get("proyek") and max(b["kapan"], b.get("aman", "")) <= f"{self.jam() - timedelta(minutes=3):%Y-%m-%dT%H:%M}"]
        if not boleh:
            return None
        b, apa = acak.choice(boleh), "pindah" if len(self.d["disita"]) >= self.SIMPANAN or acak.random() < .5 else "hapus"
        return b, apa, acak.choice([k for k in TEMPAT if k != self.dekat_apa(b)])

    def balas(self, acak=random):
        """Membalas barangnya yang disembunyikan. Yang dikunci tetap aman, dan larangan mengusik tetap berlaku."""
        return None if self.garapan or self.d.get("tobat", "") > f"{self.jam():%Y-%m-%dT%H:%M}" else self._sasaran(acak)

    def urung(self):
        """Ulahnya tidak jadi, misalnya karena penggunanya sedang membangun: dicoba lagi sebentar lagi."""
        self.d["gatal"] = self.GATAL - 2.
        if self.d["jatah"].get(self._hari("ulah")):
            self.d["jatah"][self._hari("ulah")] -= 1
        self.simpan()

    @staticmethod
    def dekat_apa(b):
        return min(LETAK, key=lambda k: math.hypot(LETAK[k][0] - b["x"], LETAK[k][1] - b["z"]))

    def sita(self, nomor):
        b = self.cari(nomor)
        if not b or not b.get("oleh") or b.get("kunci") or len(self.d["disita"]) >= self.SIMPANAN:
            return None
        self.d["benda"].remove(b)
        self.d["disita"].append(b | {"diulah": self._ulah()})
        self.simpan()
        return b

    def geser(self, d):
        """Tsumii memindahkannya. Tempat asalnya diingat."""
        b, tuju = self.cari(d.get("id")), [_angka(d.get(k), -20, 20, None) for k in ("x", "z", "arah")]
        if not b or b.get("kunci") or b["maju"] < 1 or b["x"] is None or None in tuju or math.hypot(*tuju[:2]) > 13.2:
            return None
        b.setdefault("asal", [b["x"], b["z"], b["arah"]])
        b.update(x=tuju[0], z=tuju[1], arah=tuju[2], versi=b["versi"] + 1, diulah=self._ulah())
        self.simpan()
        return b

    def _ulah(self):
        self.d["ulah_ke"] = self.d.get("ulah_ke", 0) + 1
        return self.d["ulah_ke"]

    def balikkan(self, teks="", nomor=None):
        """Yang dihapus atau dipindahkannya dikembalikan: yang disebut, semuanya, atau yang terakhir. Kembalikan nama-namanya."""
        semua = sorted([*self.d["disita"], *(b for b in self.d["benda"] if b.get("asal"))], key=lambda b: b["diulah"])
        kata = _sebutan(teks)
        pilih = [b for b in semua if b["id"] == nomor] if nomor is not None else semua if re.search(r"\bsemua", teks, re.I) else [b for b in semua if kata & _kata(b["nama"])] or semua[-1:]
        aman = f"{self.jam() + timedelta(minutes=20):%Y-%m-%dT%H:%M}"
        for b in pilih:
            if b in self.d["disita"]:
                self.d["disita"].remove(b)
                self.d["benda"].append(b)
            if asal := b.pop("asal", None):
                b["x"], b["z"], b["arah"] = asal
            b.pop("diulah")
            b["versi"] += 1
            b["aman"] = aman
        if pilih:
            self.simpan()
        return [b["nama"] for b in pilih]

    def dilarang(self, teks):
        """'jangan hapus kucingku' mengunci benda itu; larangan tanpa nama membuatnya berhenti beberapa jam. Kembalikan namanya, atau None."""
        kata = _sebutan(teks)
        kena = [b for b in self.d["benda"] if b.get("oleh") and kata & _kata(b["nama"])]
        for b in kena:
            b["kunci"] = True
        if not kena:
            self.d["tobat"] = f"{self.jam() + timedelta(hours=3):%Y-%m-%dT%H:%M}"
        self.simpan()
        return ", ".join(b["nama"] for b in kena) or None

    @property
    def buatanku(self):
        """Yang dibuat Tsumii sendiri; sisanya milik penggunanya ("oleh": "kamu")."""
        return [b for b in self.d["benda"] if not b.get("oleh")]

    @property
    def penuh(self):
        return len(self.buatanku) >= self.MAKS or self.d["sesak"] and bool(self.buatanku)

    @property
    def garapan(self):
        return next((b for b in self.d["benda"] if b["maju"] < 1), None)

    def perlu(self, mandiri=True):
        """Sudah waktunya merancang? Kode yang menentukan kapan; apa yang dibuat, dia sendiri."""
        if self.gagal >= 3 or self.garapan:
            return False
        jatah = lambda apa: self.d["jatah"].get(self._hari(apa), 0)
        return bool(self.d["minta"]) and jatah("minta") < self.DIMINTA or mandiri and self.d["hasrat"] >= self.INGIN and jatah("sendiri") < self.SEHARI

    def minta(self, isi, sebelah=None):
        """Pengguna mengusulkan dan dia setuju, atau dia ingin menemani gambar penggunanya (sebelah: nomornya). False kalau jatah hari ini habis."""
        isi = _teks(isi, 120)
        if not isi or self.d["jatah"].get(self._hari("minta"), 0) + len(self.d["minta"]) >= self.DIMINTA:
            return False
        self.d["minta"], self.gagal = [*self.d["minta"], isi][-3:], 0
        self.d["sebelah"] = {isi: sebelah} if sebelah else {}
        self.simpan()
        return True

    def mulai(self):
        """Pakai satu jatah. Kembalikan permintaan yang sedang dikerjakan, atau ''."""
        apa = "minta" if self.d["minta"] else "sendiri"
        hari = f"{self.jam():%Y-%m-%d}"
        self.d["jatah"] = {k: v for k, v in self.d["jatah"].items() if k.startswith(hari)}
        self.d["jatah"][self._hari(apa)] = self.d["jatah"].get(self._hari(apa), 0) + 1
        permintaan = self.d["minta"].pop(0) if self.d["minta"] else ""
        if not permintaan:
            self.d["hasrat"] = 0.
        self.simpan()
        return permintaan

    def bahan(self, batin=None, permintaan=""):
        """Yang boleh menjadi ilham: hanya hidupnya sendiri. Tidak ada data tentang penggunanya."""
        d, b = self.d, batin.d if batin else {}
        k = b.get("kegiatan")
        isi = [f"Sekarang {self.jam():%H.%M}.", f"Suasana hatimu {batin.rasa}; kamu {batin.sebutan('penasaran')} dan {batin.sebutan('jahil')}." if batin else "",
               f"Kegiatanmu akhir-akhir ini: {k['nama']}. Terakhir: {k['catatan'][-1]}." if k else "",
               "Pendirianmu: " + "; ".join(x["teks"].rstrip(".") for x in b["pendirian"][-5:]) + "." if b.get("pendirian") else "",
               "Yang kamu baca belakangan ini: " + "; ".join(x["judul"] for x in b["temuan"][-4:]) + "." if b.get("temuan") else "",
               "Yang sudah ada sejak awal dan tidak bisa kamu ubah: " + ", ".join(TEMPAT.values()) + ".",
               "Buatanmu sendiri: " + "; ".join(f"id {x['id']}: {x['nama']}" for x in self.buatanku) + "." if self.buatanku else "Kamu belum pernah membuat apa-apa. Ini yang pertama.",
               "Yang dibuat temanmu di duniamu (bukan milikmu, jangan diubah): " + "; ".join(x["nama"] for x in d["benda"] if x.get("oleh")) + "." if len(self.buatanku) < len(d["benda"]) else "",
               "Yang pernah kamu bongkar: " + ", ".join(d["dibongkar"][-6:]) + "." if d["dibongkar"] else "",
               "Duniamu sudah penuh: kali ini kamu harus mengganti atau membongkar salah satu buatanmu." if self.penuh else "",
               f"Temanmu mengusulkan: \"{permintaan}\". Kamu sudah setuju (sambil gengsi), jadi buatlah itu, tapi dengan seleramu sendiri." if permintaan else "Apa yang sedang kamu inginkan ada di duniamu?"]
        return "\n".join(filter(None, isi))

    def cerna(self, teks, permintaan="", longgar=False):
        """Terapkan keputusannya. Kembalikan (aksi, benda). Salah kalau rancangannya perlu diperbaiki."""
        d = baca(teks)
        aksi, lama = d.get("aksi"), next((b for b in self.buatanku if b["id"] == d.get("id")), None)
        alasan = _teks(d.get("alasan"), 170)
        if aksi == "bongkar":
            if not lama or permintaan:
                raise Salah("id yang mau dibongkar tidak ada, atau temanmu justru minta dibuatkan sesuatu")
            self.bongkar(lama["id"])
            return "bongkar", {**lama, "alasan": alasan or lama["alasan"]}
        nama = _teks(d.get("nama"), 40).lower()
        if not nama:
            raise Salah("nama bendanya kosong")
        rancangan = periksa(d, longgar)
        if aksi == "ganti" and lama:
            baru = {**lama, "nama": nama, "alasan": alasan, "rancangan": rancangan, "maju": 0., "versi": lama["versi"] + 1, "kapan": f"{self.jam():%Y-%m-%dT%H:%M}"}
            if isinstance(tuju := self.d.get("sebelah", {}).get(permintaan), list):
                baru["dekat"] = tuju
            if rancangan["jari"] > lama["rancangan"]["jari"] + .05 or isinstance(tuju, list):
                baru["x"] = baru["z"] = None                    # tidak muat lagi di tempat lamanya, atau pindah ke proyek kalian
            self.d["benda"] = [baru if b is lama else b for b in self.d["benda"]]
        elif self.penuh:
            raise Salah("duniamu sudah penuh; pakai aksi ganti atau bongkar dengan id yang ada")
        else:
            self.d["nomor"] += 1
            sebelah = self.d.get("sebelah", {}).get(permintaan)            # nomor benda, atau [x, z] proyek kalian
            sebelah = sebelah if isinstance(sebelah, list) else (self.cari(sebelah) or {}).get("id")
            aksi, baru = "buat", {"id": self.d["nomor"], "versi": 1, "nama": nama, "alasan": alasan, "minta": bool(permintaan), "dekat": sebelah if sebelah else d.get("dekat") if d.get("dekat") in TEMPAT else None,
                                  "kapan": f"{self.jam():%Y-%m-%dT%H:%M}", "x": None, "z": None, "arah": 0., "maju": 0., "rancangan": rancangan}
            self.d["benda"].append(baru)
        self.simpan()
        return aksi, baru

    # --- kuasa penggunanya
    def tambah(self, nama, rancangan, x, z, arah):
        """Benda milik pengguna, langsung jadi. None kalau tempatnya di luar dunia atau sudah terlalu banyak."""
        x, z, arah = (_angka(v, -20, 20, None) for v in (x, z, arah))
        if None in (x, z, arah) or math.hypot(x, z) > 13.2 or len(self.d["benda"]) - len(self.buatanku) >= self.MILIKNYA:
            return None
        self.d["nomor"] += 1
        b = {"id": self.d["nomor"], "versi": 1, "oleh": "kamu", "nama": nama, "alasan": "", "minta": False, "dekat": None, "kapan": f"{self.jam():%Y-%m-%dT%H:%M}", "x": x, "z": z, "arah": arah, "maju": 1., "rancangan": rancangan}
        self.d["benda"].append(b)
        self.simpan()
        return b

    def taruh(self, d):
        """Benda jadi dari KATALOG, di tempat yang ditunjuk."""
        if d.get("benda") not in KATALOG:
            return None
        cara, bagian = KATALOG[d["benda"]]
        pakai = {"cara": cara, "di": [0, .74, 0]}
        return self.tambah(d["benda"], periksa({"bagian": bagian, "pakai": pakai}, longgar=True), d.get("x"), d.get("z"), d.get("arah"))

    def coret(self, d):
        """Goresan pengguna menjadi benda, tepat di tempat dia menggambarnya."""
        r, gx, gy = coretan(d.get("goresan"), d.get("datar") is True)
        x, z, arah = (_angka(d.get(k), -20, 20) for k in ("x", "z", "arah"))
        s, c, gy = math.sin(arah), math.cos(arah), gy if r["datar"] else 0
        x, z = x + gx * c - gy * s, z - gx * s - gy * c
        if (j := math.hypot(x, z)) > 13.1:
            x, z = x / j * 13.1, z / j * 13.1
        return self.tambah("gambarmu", r, round(x, 3), round(z, 3), arah)

    def ubah(self, d):
        """Pindahkan, putar, besarkan, atau ganti geraknya. Berlaku juga untuk buatan Tsumii yang sudah jadi. Kembalikan (benda, "pindah" atau "ubah")."""
        b = self.cari(d.get("id"))
        if not b or b["maju"] < 1 or b["x"] is None:
            return None, ""
        x, z = _angka(d.get("x"), -20, 20, None), _angka(d.get("z"), -20, 20, None)
        pindah = None not in (x, z) and math.hypot(x, z) <= 13.2
        if pindah:
            b.update(x=x, z=z)
            b.pop("asal", None), b.pop("diulah", None)
        if isinstance(d.get("kunci"), bool) and b.get("oleh"):
            b["kunci"] = d["kunci"]
        if (arah := _angka(d.get("arah"), -20, 20, None)) is not None:
            b["arah"] = arah
        lama = b.get("skala", 1.)
        if (f := min(2.2, max(.4, lama * _angka(d.get("kali"), .5, 2, 1.))) / lama) != 1:
            r = b["rancangan"]
            _skala(r["bagian"], f)
            r.update(jari=round(r["jari"] * f, 2), tinggi=round(r["tinggi"] * f, 2), **({"tapak": sorted({round(x * f / .5) * .5 for x in r["tapak"]})} if r.get("tapak") else {}))
            if "di" in r["pakai"]:
                r["pakai"]["di"] = [round(x * f, 3) for x in r["pakai"]["di"]]
            b["skala"] = round(lama * f, 4)
        self._bergerak(b, d.get("sifat"))
        b["versi"] += 1
        self.simpan()
        return b, "pindah" if pindah else "ubah"

    @staticmethod
    def _bergerak(b, sifat):
        """Sifat gerak berlaku untuk gambar milik penggunanya saja: seluruh goresannya bergerak bersama."""
        if sifat in SIFAT and all(x["bentuk"] == "goresan" for x in b["rancangan"]["bagian"]):
            b["sifat"] = sifat
            for x in b["rancangan"]["bagian"]:
                x.pop("gerak", None)
                if SIFAT[sifat]:
                    x["gerak"] = SIFAT[sifat]

    def namai(self, nomor, isi):
        """Usulan Claude sesudah melihat gambarnya: 'kucing oranye | diam'. Nama dari penggunanya sendiri juga lewat sini."""
        b, (nama, _, sifat) = self.cari(nomor), str(isi).partition("|")
        nama = _teks(nama, 40).lower()
        if not b or not b.get("oleh") or not nama:
            return None
        b["nama"] = nama
        if (sifat := sifat.strip(" .").lower()) in SIFAT and sifat != b.get("sifat", "diam"):
            self._bergerak(b, sifat)
            b["versi"] += 1
        self.simpan()
        return b

    def buang(self, nomor):
        """Dihapus penggunanya. Yang terakhir bisa dikembalikan selama aplikasinya menyala."""
        if b := self.bongkar(nomor):
            self.dibuang = b
            if b.get("oleh"):
                self.d["dibongkar"].pop()               # bukan bongkarannya
                self.simpan()
        return b

    def kembalikan(self):
        b, self.dibuang = self.dibuang, None
        if b and not self.cari(b["id"]):
            b["versi"] += 1
            self.d["benda"].append(b)
            self.simpan()
            return b
        return None

    # --- kabar dari halaman dunianya
    def cari(self, nomor):
        return next((b for b in self.d["benda"] if b["id"] == nomor), None)

    def bernama(self, teks):
        """Buatan yang namanya paling cocok dengan kata-kata ini."""
        kata = _kata(teks)
        nilai = [(len(kata & _kata(b["nama"])), b["id"], b) for b in self.d["benda"]]
        return max(nilai)[2] if nilai and max(nilai)[0] else None

    def tempatkan(self, d):
        b = self.cari(d.get("id"))
        if not b or b["x"] is not None:
            return
        x, z, arah = (_angka(d.get(k), -13, 13, None) for k in ("x", "z", "arah"))
        if None not in (x, z, arah) and math.hypot(x, z) <= 13.2:
            b.update(x=x, z=z, arah=arah)
            self.simpan()

    def tidak_muat(self, nomor):
        """Halamannya tidak menemukan lahan kosong selebar ini."""
        b = self.cari(nomor)
        if b and b["x"] is None:
            self.d["benda"].remove(b)
            self.d["sesak"] = True
            self.simpan()

    def maju(self, d):
        """Sejauh mana sudah digambar. Kembalikan bendanya kalau baru saja selesai."""
        b, m = self.cari(d.get("id")), _angka(d.get("maju"), 0, 1, None)
        if not b or m is None or b["x"] is None or m <= b["maju"]:
            return None
        b["maju"] = m
        self.simpan()
        return b if m >= 1 else None

    def bongkar(self, nomor):
        b = self.cari(nomor)
        if not b and (x := next((x for x in self.d["disita"] if x["id"] == nomor), None)):
            self.d["disita"].remove(x)                  # dihapus dari menu: yang ini memang untuk selamanya
            self.simpan()
        if b:
            self.d["benda"].remove(b)
            self.d["sesak"] = False
            self.d["dibongkar"] = [*self.d["dibongkar"], b["nama"]][-8:]
            self.simpan()
        return b

    hapus = bongkar

    def lupakan_alasan(self):
        """Pengguna minta semuanya dilupakan: bendanya tetap berdiri, ceritanya hilang."""
        self.d["minta"] = []
        for b in self.d["benda"]:
            b["alasan"], b["minta"] = "", False
        self.simpan()

    def untuk_otak(self):
        jadi, miliknya = [b for b in self.buatanku if b["maju"] >= 1], [b["nama"] for b in self.d["benda"] if b.get("oleh")]
        isi = "Yang kamu bangun sendiri di duniamu: " + "; ".join(f"{b['nama']}{' (dia yang mengusulkan)' if b['minta'] else ''}{f', karena: ' + b['alasan'] if b['alasan'] else ''}" for b in jadi[-6:]) + "." if jadi else ""
        if g := self.garapan:
            isi += f" Yang belum selesai kamu gambar: {g['nama']}{f' ({g['alasan']})' if g['alasan'] else ''}."
        if miliknya:
            isi += f" Yang dia gambar atau taruh sendiri di duniamu: {', '.join(miliknya[-8:])}."
        if self.d["disita"]:
            isi += f" Yang kamu hapus karena jahil, dan bisa kembali kalau dia memintanya: {', '.join(b['nama'] for b in self.d['disita'][-5:])}."
        return isi.strip()

    def daftar(self):
        return [{"id": b["id"], "teks": f"Buatanmu yang dihapus Tsumii: {b['nama']}. Bilang \"balikin\" untuk memintanya kembali."} for b in reversed(self.d["disita"])] + [{"id": b["id"], "teks": f"{'Buatanmu: ' if b.get('oleh') else ''}{b['nama'].capitalize()}{'' if b['maju'] >= 1 else f' (baru {b['maju']:.0%} digambar)'}{f': {b['alasan']}' if b['alasan'] else ''}"} for b in reversed(self.d["benda"])]

"""Kamar Tsumii, digambar dengan kuas yang sama dengan badan kecilnya.

Tiap perabot dipotong sendiri supaya isinya bisa mengikuti kehidupannya: bukunya sebanyak artikel yang sungguh dia baca, catatan
di papannya sebanyak perkembangan kegiatannya, dan langitnya menurut jam. Jalankan sesudah mengubah gambarnya:
    python -m alat.gambar_kamar
Hasilnya web/kamar.webp dan web/kamar.json.
"""
import json

from PIL import Image

from .gambar_chibi import AKAR, TOSKA, garis, geser, isi, lukis

L, T, SKALA = 1040, 410, .95        # bidangnya; garis bawahnya adalah lantai layar
KAYU, KAYU2, KREM, MERAH = "#d9a06b", "#b98254", "#fffaf5", "#d9738a"


def kotak(x, y, l, t, warna, tebal=5., bulat=6):
    b = bulat
    d = (f"M{x + b} {y}L{x + l - b} {y}Q{x + l} {y} {x + l} {y + b}L{x + l} {y + t - b}Q{x + l} {y + t} {x + l - b} {y + t}L{x + b} {y + t}Q{x} {y + t} {x} {y + t - b}L{x} {y + b}Q{x} {y} {x + b} {y}")
    return isi(d, warna) + (garis(d, tebal=tebal, awal=.8, akhir=.8) if tebal else "")


def dinding():
    s = isi("M26 408L26 40Q26 14 52 14L988 14Q1014 14 1014 40L1014 408Z", "#efe6f5")
    for x in range(70, 1000, 62):                   # kertas dinding bergaris samar
        s += isi(f"M{x} 17L{x + 26} 17L{x + 26} 340L{x} 340Z", "#e8dcf1")
    s += isi("M26 340L1014 340L1014 408L26 408Z", "#e7bf95")
    for y, awal in ((362, 0), (385, 70)):
        s += garis(f"M30 {y}L1010 {y}", tebal=2.4, warna="#cf9f70", awal=.8, akhir=.8)
        s += "".join(garis(f"M{x} {y}L{x} {y + 21}", tebal=2.4, warna="#cf9f70") for x in range(120 + awal, 1000, 190))
    s += isi("M26 330L1014 330L1014 343L26 343Z", KREM) + garis("M28 330L1012 330", "M28 343L1012 343", tebal=3.6, awal=.9, akhir=.9)
    return s + garis("M26 408L26 40Q26 14 52 14L988 14Q1014 14 1014 40L1014 408", tebal=7, awal=.9, akhir=.9)


JENDELA = 470, 52, 170, 176


def langit(warna, isinya):
    x, y, l, t = JENDELA
    return isi(f"M{x} {y}L{x + l} {y}L{x + l} {y + t}L{x} {y + t}Z", warna) + isinya


def awan(x, y, k=1., warna=KREM):
    return geser(isi(f"M{-30 * k} {8 * k}C{-38 * k} {-6 * k} {-18 * k} {-14 * k} {-12 * k} {-8 * k}C{-6 * k} {-22 * k} {14 * k} {-20 * k} {14 * k} {-7 * k}C{30 * k} {-12 * k} {36 * k} {4 * k} {28 * k} {8 * k}Z", warna), x, y)


def bulat(x, y, r, warna):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{warna}"/>'


def siang():
    return langit("#bfe3f2", bulat(604, 88, 15, "#ffe08a") + awan(520, 108) + awan(588, 158, .8))


def sore():
    return langit("#f7b58c", bulat(555, 186, 26, "#ffdf91") + awan(512, 104, .9, "#fbd3b4") + awan(602, 136, .8, "#fbd3b4"))


def malam():
    return langit("#3c3a68", bulat(598, 92, 17, "#ffeeb5") + bulat(590, 87, 15, "#3c3a68") + "".join(bulat(x, y, r, "#fff3cf") for x, y, r in ((498, 82, 2.6), (532, 118, 2), (514, 164, 2.4), (572, 152, 2), (612, 188, 2.6), (556, 78, 1.8))))


def jendela():
    x, y, l, t = JENDELA
    s = garis(f"M{x + l / 2} {y}L{x + l / 2} {y + t}", f"M{x} {y + 82}L{x + l} {y + 82}", tebal=11, warna=KREM, awal=1, akhir=1)
    b = f"M{x} {y}L{x + l} {y}L{x + l} {y + t}L{x} {y + t}L{x} {y}"
    s += garis(b, tebal=17, awal=1, akhir=1) + garis(b, tebal=9, warna=KREM, awal=1, akhir=1)
    s += kotak(x - 16, y + t + 2, l + 32, 14, KREM, 4.4, 4)
    for a, k in ((x - 22, 1), (x + l + 22, -1)):    # tirai
        d = f"M{a} {y - 14}L{a + 46 * k} {y - 14}C{a + 44 * k} {y + 60} {a + 26 * k} {y + 96} {a + 6 * k} {y + 112}C{a + 16 * k} {y + 140} {a + 18 * k} {y + 160} {a + 16 * k} {y + 178}L{a - 6 * k} {y + 178}Z"
        s += isi(d, "#f3a9bb") + garis(d, tebal=4.8, awal=.7, akhir=.7) + garis(f"M{a + 16 * k} {y - 8}C{a + 16 * k} {y + 40} {a + 10 * k} {y + 80} {a + 2 * k} {y + 104}", tebal=3, warna=MERAH)
        s += garis(f"M{a - 8 * k} {y + 112}L{a + 14 * k} {y + 110}", tebal=8, warna=TOSKA, awal=.9, akhir=.9)
    return s + garis(f"M{x - 34} {y - 16}L{x + l + 34} {y - 16}", tebal=8, awal=.9, akhir=.9)


def kasur():
    s = kotak(36, 262, 24, 146, KAYU, 5.6, 10) + kotak(404, 322, 22, 86, KAYU, 5.6, 10)
    s += kotak(56, 366, 352, 30, KAYU2, 5)
    s += kotak(54, 340, 356, 34, KREM, 5, 12)
    selimut = "M170 338L408 338Q414 344 412 384C396 392 384 380 370 388C352 396 338 382 322 389C304 396 290 383 274 389C256 396 242 383 226 389C206 395 190 384 172 388C164 372 164 352 170 338Z"
    s += isi(selimut, TOSKA) + garis("M170 338C164 352 164 372 172 388C190 384 206 395 226 389C242 383 256 396 274 389C290 383 304 396 322 389C338 382 352 396 370 388C384 380 396 392 412 384", tebal=5)
    s += garis("M186 340C182 354 182 368 187 382", tebal=7, warna="#8fd6cf", awal=.9, akhir=.9)
    for x in (236, 300, 364):
        s += geser(isi("M0 -5C-7 -14 -17 -5 -9 4L0 12L9 4C17 -5 7 -14 0 -5Z", "#8fd6cf"), x, 362, 6)
    bantal = "M66 340C58 324 64 312 78 314C100 308 128 308 146 314C160 312 164 326 158 340C130 346 92 346 66 340Z"
    return s + isi(bantal, "#fbd5de") + garis(bantal[:-1], tebal=5, awal=.7, akhir=.7) + isi("M112 322C108 316 100 322 106 328L112 334L118 328C124 322 116 316 112 322Z", MERAH)


RAK = 846, 96, 144, 312                             # empat tingkat
TINGKAT = (166, 242, 318)                           # tempat buku berdiri


def rak():
    x, y, l, t = RAK
    s = kotak(x, y, l, t, KAYU, 6, 6) + isi(f"M{x + 11} {y + 11}L{x + l - 11} {y + 11}L{x + l - 11} {y + t - 10}L{x + 11} {y + t - 10}Z", "#94643f")
    for b in TINGKAT:
        s += kotak(x + 8, b, l - 16, 10, KAYU, 4.4, 2)
    s += kotak(x + 14, 336, l - 28, 56, KAYU, 4.4, 5) + bulat(x + l / 2, 364, 5.5, KREM) + garis(f"M{x + l / 2 - 5} 364C{x + l / 2 - 5} 356 {x + l / 2 + 6} 357 {x + l / 2 + 5} 365", tebal=3)
    pot = f"M{x + 88} {y - 20}L{x + 92} {y - 2}L{x + 116} {y - 2}L{x + 120} {y - 20}Z"
    s += "".join(geser(isi("M0 0C-12 -10 -10 -30 0 -38C10 -30 12 -10 0 0Z", "#8cc29a") + garis("M0 0C-12 -10 -10 -30 0 -38C10 -30 12 -10 1 0", tebal=4), x + 104, y - 18, a) for a in (-42, 42, 0))
    return s + isi(pot, MERAH) + garis(pot[:-1], tebal=4.6, awal=.8, akhir=.8)


def buku(warna, t):
    s = kotak(0, 60 - t, 17, t, warna, 4, 3) + garis(f"M4 {68 - t}L13 {68 - t}", tebal=3.4, warna=KREM, awal=.9, akhir=.9)
    return s


def musik():
    """Lemari kecil dengan pemutar piringan hitam di atasnya."""
    s = kotak(690, 322, 124, 72, KAYU, 5.4, 6) + kotak(700, 332, 50, 50, KAYU2, 4, 4) + kotak(756, 332, 50, 50, KAYU2, 4, 4)
    s += bulat(742, 358, 3.6, KREM) + bulat(764, 358, 3.6, KREM) + garis("M700 394L698 406", "M804 394L806 406", tebal=7, awal=.9, akhir=.9)
    s += kotak(700, 300, 104, 22, "#e58aa0", 5, 5)
    s += '<ellipse cx="744" cy="299" rx="34" ry="8" fill="#3b1626"/><ellipse cx="744" cy="298" rx="10" ry="2.8" fill="#ffd98a"/>'
    corong = "M776 296C778 268 772 256 752 246C748 230 762 212 782 216C806 212 822 236 808 252C794 262 788 276 788 296Z"
    s += isi(corong, "#ffd98a") + garis(corong[:-1], tebal=5, awal=.7, akhir=.7) + garis("M756 243C770 250 796 252 809 246", tebal=3.6, warna="#d79b47")
    return s


def lampu(nyala):
    """Untaian lampu kecil di dinding."""
    s, warna = garis("M30 34C130 74 230 74 330 36", "M756 34C826 66 906 66 1010 34", tebal=3.6, awal=.8, akhir=.8), ("#ffe08a", "#f59ab3", "#8fd6cf")
    for i, (a, b, c, d) in enumerate([(30, 330, 34, 30)] * 6 + [(756, 1010, 34, 24)] * 5):
        u = ((i if i < 6 else i - 6) + 1) / (7 if i < 6 else 6)
        x, y = a + (b - a) * u, c + d * 4 * u * (1 - u) + 6
        if nyala:
            s += f'<circle cx="{x:.0f}" cy="{y + 5:.0f}" r="17" fill="{warna[i % 3]}" opacity=".35"/>'
        s += f'<ellipse cx="{x:.0f}" cy="{y + 5:.0f}" rx="6.5" ry="8.5" fill="{warna[i % 3] if nyala else KREM}"/>' + garis(f"M{x - 6:.0f} {y + 5:.0f}C{x - 7:.0f} {y + 17:.0f} {x + 7:.0f} {y + 17:.0f} {x + 6:.0f} {y + 5:.0f}C{x + 6:.0f} {y - 6:.0f} {x - 6:.0f} {y - 6:.0f} {x - 6:.0f} {y + 5:.0f}", tebal=3.2, awal=.8, akhir=.8)
    return s


def papan():
    return kotak(154, 112, 210, 124, "#dcb083", 10, 6) + kotak(160, 118, 198, 112, "#dcb083", 0, 3) + "".join(bulat(x, y, 1.8, "#c08f5f") for x, y in ((176, 134), (214, 214), (262, 128), (302, 220), (344, 150), (196, 172), (330, 196), (250, 176)))


def catatan(warna):
    return isi("M0 0L40 0L40 32L31 42L0 42Z", warna) + garis("M0 0L40 0L40 32L31 42L0 42L0 0", tebal=3.6, awal=.8, akhir=.8) + garis("M7 14L32 14", "M7 22L30 22", "M7 30L22 30", tebal=2.6, warna="#8b7a9c") + bulat(20, 3, 4.4, MERAH)


def karpet():
    d = "M446 394C446 380 520 372 562 372C612 372 680 380 680 394C680 408 612 412 562 412C510 412 446 408 446 394Z"
    return isi(d, "#cfc3ee") + isi("M476 394C476 385 526 380 562 380C602 380 650 385 650 394C650 402 602 406 562 406C520 406 476 402 476 394Z", "#e9e1fb") + garis(d[:-1], tebal=4.6, awal=.7, akhir=.7)


BUKU = (("#4fa8a3", 52), (MERAH, 46), ("#f0c46a", 54), ("#7c74b8", 48), ("#e8916d", 50), ("#8cc29a", 44))
BAGIAN = {"dinding": dinding, "siang": siang, "sore": sore, "malam": malam, "jendela": jendela, "lampu_nyala": lambda: lampu(True), "lampu_mati": lambda: lampu(False), "papan": papan,
          "kasur": kasur, "rak": rak, "musik": musik, "karpet": karpet, **{f"catatan{i}": (lambda w=w: catatan(w)) for i, w in enumerate(("#fff0a8", "#fbd5de", "#c9ecdf", "#d9d2f7"))},
          **{f"buku{i}": (lambda w=w, t=t: buku(w, t)) for i, (w, t) in enumerate(BUKU)}}


def susun():
    data, potong, y = {}, [], 0
    for nama, f in BAGIAN.items():
        im = lukis(f(), int(L * SKALA), int(430 * SKALA), (-10, -10, L, 430))
        k = im.getbbox()
        potong.append((im.crop(k), y))
        data[nama] = [0, y, k[2] - k[0], k[3] - k[1], round(k[0] / SKALA - 10, 1), round(k[1] / SKALA - 10, 1)]
        y += k[3] - k[1] + 2
    lembar = Image.new("RGBA", (max(im.width for im, _ in potong), y))
    for im, y in potong:
        lembar.paste(im, (0, y))
    lembar.save(AKAR / "web/kamar.webp", quality=92, method=6)
    x, _, l, _ = RAK
    letak = {"lebar": L, "tinggi": T, "satuan": SKALA, "kasur": [44, 420, 72], "tempat": {"buku": 800, "musik": 700, "teh": 562, "boneka": 562},
             "rak": [[x + 14 + i * 19, b] for b in TINGKAT for i in range(6)], "catatan": [[176, 130, -4], [226, 136, 3], [276, 128, -2], [308, 174, 5]]}
    (AKAR / "web/kamar.json").write_text(json.dumps({"bagian": data, **letak}, indent=None, separators=(", ", ": ")) + "\n", "utf-8", newline="\n")
    return lembar


if __name__ == "__main__":
    print("lembar", susun().size)

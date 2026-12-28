"""Kamar Tsumii: jendela kecil di dasar layar, tempat badan kecilnya tidur, membaca, dan mendengarkan musik.

Isinya mengikuti kehidupannya yang tercatat, bukan hiasan acak: satu buku untuk tiap artikel yang sungguh dia baca, satu catatan
di papan untuk tiap perkembangan kegiatannya, dan langit di jendelanya menurut jam laptop.
"""
import ctypes
import json
import tkinter as tk
from datetime import datetime

from PIL import Image

from .badan import AKAR, jepit

_d = json.loads((AKAR / "web/kamar.json").read_text("utf-8"))
BAGIAN, SATUAN, LEBAR, TINGGI = _d["bagian"], _d["satuan"], _d["lebar"], _d["tinggi"]
KASUR, TEMPAT, RAK, CATATAN = _d["kasur"], _d["tempat"], _d["rak"], _d["catatan"]      # dalam satuan gambar chibi, dari kiri kamar
LEMBAR = AKAR / "web/kamar.webp"


def langit(jam):
    return "siang" if 6 <= jam < 16 else "sore" if 16 <= jam < 18 else "malam"


def gambar(skala, jam, buku=0, catatan=0):
    """Rangkai kamarnya menjadi satu gambar RGBA."""
    hasil = Image.new("RGBA", (int(LEBAR * SATUAN), int(TINGGI * SATUAN)))
    with Image.open(LEMBAR) as lembar:
        lembar = lembar.convert("RGBA")

        def taruh(nama, dx=0., dy=0., putar=0.):
            x, y, l, t, px, py = BAGIAN[nama]
            im = lembar.crop((x, y, x + l, y + t))
            if putar:
                im = im.rotate(putar, Image.BICUBIC, expand=True)
            hasil.alpha_composite(im.crop((0, 0, *(min(a, b) for a, b in zip(im.size, (hasil.width, hasil.height))))), tuple(max(0, int((a + b) * SATUAN)) for a, b in ((px, dx), (py, dy))))
        waktu = langit(jam)
        for nama in ("dinding", waktu, "jendela", "lampu_mati" if waktu == "siang" else "lampu_nyala", "papan", "kasur", "rak", "musik", "karpet"):
            taruh(nama)
        for i, (x, y) in enumerate(RAK[:max(0, buku)]):
            taruh(f"buku{(i * 5 + i // 6) % 6}", x, y - 60)
        for i, (x, y, putar) in enumerate(CATATAN[:max(0, catatan)]):
            taruh(f"catatan{i}", x, y, putar)
    return hasil.resize((int(LEBAR * skala), int(TINGGI * skala)), Image.LANCZOS)


class Kamar:
    """Jendelanya sendiri, di belakang badan Tsumii. Digeser dengan mouse; klik kanan membuka menu yang sama."""

    def __init__(self, pojok, lembar, melayang):
        self.p, self.kunci, self.pegang = pojok, None, None
        self.skala = s = pojok.gerak.skala
        kiri, _, kanan, self.lantai = pojok.area
        self.ukuran = int(LEBAR * s), int(TINGGI * s)
        self.rentang = kiri, max(kiri, kanan - self.ukuran[0])
        self.x = int(jepit(kiri + (self.rentang[1] - kiri) * pojok.ingat["kamar_x"], *self.rentang))
        self.lembar = lembar(*self.ukuran)
        self.j = j = tk.Toplevel(pojok.akar)
        j.withdraw()
        j.title("Tsumii · kamar")
        j.overrideredirect(True)
        j.attributes("-topmost", True)
        j.geometry(f"{self.ukuran[0]}x{self.ukuran[1]}+{self.x}+{self.lantai - self.ukuran[1]}")
        j.configure(cursor="fleur")
        self.h = melayang(j)
        j.bind("<ButtonPress-1>", lambda e: setattr(self, "pegang", e.x_root - self.x))
        j.bind("<B1-Motion>", self.geser)
        j.bind("<ButtonRelease-1>", self.lepas)
        j.bind("<Button-3>", pojok.menu)

    def perbarui(self, isi):
        """Gambar ulang hanya kalau ada yang berubah."""
        kunci = langit(datetime.now().hour), int(isi.get("buku", 0)), int(isi.get("catatan", 0))
        if kunci != self.kunci:
            self.kunci = kunci
            im = gambar(self.skala, datetime.now().hour, *kunci[1:])
            ctypes.memmove(self.lembar.memori, im.convert("RGBa").tobytes("raw", "BGRa", 0, -1), len(self.lembar.memori))
            self.tempel()

    def tempel(self):
        self.lembar.tempel(self.h, (self.x, self.lantai - self.ukuran[1]))

    def tampil(self, ya):
        if not ya:
            return self.j.withdraw()
        self.j.deiconify()
        self.tempel()
        self.ke_belakang()

    def ke_belakang(self):
        """Tetap di atas jendela lain, tapi tepat di belakang badannya."""
        ctypes.windll.user32.SetWindowPos(ctypes.c_void_p(self.h), ctypes.c_void_p(self.p.hwnd), 0, 0, 0, 0, 0x13)

    @property
    def kasur(self):
        """Kasurnya dianggap jendela yang bisa dipijak: (pegangan, kiri, kanan, tinggi)."""
        a, b, t = KASUR
        return "kasur", self.x + a * self.skala, self.x + b * self.skala, t * self.skala

    @property
    def kotak_kasur(self):
        _, a, b, z = self.kasur
        return a, self.lantai - z, b, self.lantai

    def memuat(self, g):
        return self.x <= g.x <= self.x + self.ukuran[0] and (g.alas[0] == "kasur" if g.alas else g.z < 5)

    @property
    def tempat(self):
        return {k: self.x + x * self.skala for k, x in TEMPAT.items()}

    def geser(self, e):
        if self.pegang is not None:
            self.x = int(jepit(e.x_root - self.pegang, *self.rentang))
            self.tempel()

    def lepas(self, _):
        self.pegang = None
        a, b = self.rentang
        self.p.ingat["kamar_x"] = (self.x - a) / max(1, b - a)
        self.p.simpan()

    def tutup(self):
        self.j.destroy()
        self.lembar.tutup()

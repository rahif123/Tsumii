"""Keseharian Tsumii: kegiatan apa berikutnya, dan berapa lama. Kode biasa, tanpa Claude.

Waktunya hanya mencondongkan pilihan, bukan jadwal: yang menentukan juga energinya, suasananya, yang baru saja dia lakukan, dan
kegiatan yang tadi terpotong.
"""
import random

BEBAS = "bebas"         # tidak ada rencana; badannya berjalan-jalan atau bertengger sesukanya
WAKTU = ((5, "larut"), (10, "pagi"), (15, "siang"), (18, "sore"), (23, "malam"), (24, "larut"))
# kegiatan: (lamanya dalam menit, kecocokannya saat pagi, siang, sore, malam, larut)
KEGIATAN = {"buku": ((10, 30), (1, 3, 1, 3, 1.5)), "teh": ((4, 8), (3, 1, 2, 1, 1)), "musik": ((8, 20), (1, 1, 4, 2, .5)), "boneka": ((4, 10), (1, 1, 2, 2, .5)),
            "rebah": ((5, 15), (.5, 1, 1, 2, 3)), "panjat": ((1, 1), (.5, 1, 1, .3, 0)), "tidur": ((30, 60), (0, 0, 0, 0, 6)), BEBAS: ((3, 8), (4, 3, 3, 2, 1))}
MENETAP = {"buku", "teh", "musik", "boneka", "rebah"}      # yang dia teruskan walau ditinggal
URUTAN = ("pagi", "siang", "sore", "malam", "larut")


def waktu(jam):
    return next(nama for batas, nama in WAKTU if jam < batas)


def bobot(diri, jam, barusan=(), tertunda=()):
    """{kegiatan: kecenderungan} menurut keadaannya sekarang."""
    lelah, i = diri["energi"] < 25, URUTAN.index(waktu(jam))
    hasil = {k: b[i] for k, (_, b) in KEGIATAN.items()}
    hasil["buku"] *= .4 + diri["penasaran"] / 60
    for k in ("boneka", "panjat"):
        hasil[k] *= .4 + diri["jahil"] / 60
    for k in ("teh", "rebah"):
        hasil[k] *= 1.6 - diri["energi"] / 100
    if lelah:
        hasil["panjat"], hasil["rebah"] = 0, hasil["rebah"] + 3
    hasil["tidur"] = hasil["tidur"] if diri["energi"] < 45 else 0
    if diri["energi"] < 10:             # kehabisan tenaga di jam berapa pun
        hasil["tidur"] += 8
    for k in barusan:
        if k not in (BEBAS, "tidur") and k in hasil and k not in tertunda:
            hasil[k] *= .12
    for k in tertunda:                  # kembali ke yang tadi terpotong
        hasil[k] = hasil[k] * 3 + 3
    return hasil


def pilih(diri, jam, barusan=(), tertunda=None, acak=random):
    """(kegiatan, menit)."""
    tertunda = tertunda or {}
    b = bobot(diri, jam, barusan, tertunda)
    apa = acak.choices(list(b), list(b.values()))[0]
    return apa, tertunda.get(apa) or acak.randint(*KEGIATAN[apa][0])

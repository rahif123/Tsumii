"""Petak umpet barang: penggunanya menyembunyikan buku, boneka, atau cangkir Tsumii di dunianya, lalu dia mencarinya.

Yang dia tahu dibedakan dari yang sebenarnya terjadi. Sebelum dia sadar, otaknya tidak diberi tahu apa-apa; selagi mencari,
dia hanya tahu tempat yang sudah diperiksanya dan kata-kata temannya. Berjalannya pencarian ada di web/dunia/laku.js.
Barangnya selalu kembali: ketemu sendiri dalam beberapa menit, atau dikembalikan. Tidak pernah menjadi alasan ngambek.
"""
import json
import math
import os
import random
import re
from datetime import datetime, timedelta

from .benang import baca_ketikan
from .bangunan import LETAK, TEMPAT

# nama -> (sebutan milik Tsumii, sebutan untuk penggunanya, letaknya sehari-hari). Letaknya sama dengan BARANG di web/dunia/laku.js.
BARANG = {"buku": ("buku kesayanganmu", "buku", (-5.3, -4.6)), "boneka": ("boneka kucingmu", "boneka kucing", (-4.7, -3.5)), "cangkir": ("cangkir tehmu", "cangkir teh", (7.0, 3.2))}
_AKU = r"(?:aku|gw|gue|gua|saya)"
_UMPET = r"(?:(?:di|me|ny|meny)?(?:sembuny|umpet|embuny)\w*|ngumpet\w*)"
_AMBIL = r"(?:(?:ng|di)?ambil|(?:nyimp|simp)[ea]n|(?:mindah|pindah)|(?:na|ta)ruh)\w*"         # baru berarti kalau yang diambil memang barangnya
_BARANG = r"(?:(?:buku|boneka|kucing|cangkir)(?:nya|mu| ?kamu)?|barangmu|punyamu|itu)"
_TIDAK = r"(?:e?nggak|e?ngga|gak|ga|tidak|bukan|belum|kagak)"
_BALIK = r"(?:balikin|balikkan|kembaliin|kembalikan|pulangin)"
NGELES = re.compile(rf"\bbukan {_AKU}|\b{_AKU} {_TIDAK}(?: kok| lho| loh| deh)?\W*$|\b{_TIDAK} (?:tahu|tau|ngerti|liat|lihat|ngeliat)\b(?! (?:harus|mau|gimana|kenapa|cara|bedanya))|\b{_TIDAK} (?:{_UMPET}|{_AMBIL})|\bmana {_AKU} (?:tahu|tau)|\b(?:hilang|ilang|jalan) sendiri|\bkamu (?:kali|aja) (?:yang )?(?:lupa|naruh)|\blupa (?:naruh|taruh)|\bhilang (?:apa|apanya)", re.I)
NGAKU = re.compile(rf"\b{_AKU}\b(?: \w+){{0,3}} {_UMPET}|\b{_AKU}(?: \w+)? yang {_AMBIL}|\b{_AKU}\b(?: \w+){{0,2}} {_AMBIL} {_BARANG}|\b(?:iya|emang|memang)[ ,]*{_AKU}\W*(?:$|yang\b)|\b{_AKU} (?:yang\W*$|pelakunya|orangnya)|\b{_TIDAK} mau {_BALIK}|\bngaku\b|\bku ?(?:sembuny|umpet|ambil|simp[ea]n|taruh)\w*", re.I)
BALIK = re.compile(rf"\b(?:{_AKU}|nih|ini|nah|oke|yaudah)\b.{{0,30}}\b{_BALIK}|\bku ?{_BALIK}|\b{_BALIK}\b.{{0,12}}\b(?:buku|boneka|cangkir)\w*mu\b", re.I)
SURUH = re.compile(rf"\b(?:jangan|nggak|tidak|belum|nggak mau)\b.{{0,12}}{_BALIK}", re.I)
SUHU = re.compile(r"^\W*(?:(?:masih|makin|udah|sudah|lebih|ya|iya|wah)\s+)*(panas|hangat|anget|deket|dekat|dingin|jauh)\w*(?:\s+(?:banget|lagi|dikit|tuh|dong|sekali))*\W*$", re.I)
YA, TIDAK = re.compile(r"^\W*(?:iya|ya|yoi|yup|hehe\w*|emang|memang|betul|bener|maaf\w*|sori|sorry)\b", re.I), re.compile(rf"^\W*(?:{_TIDAK}|mana ada|ngapain|apaan|enak aja|ih|dih)\b", re.I)
SEBUT = {"tenda": r"tenda\w*", "pohon": r"pohon\w*(?! kecil)", "gramofon": r"gramofon\w*|piringan\w*|pemutar\w*", "meja": r"meja\w*", "kolam": r"kolam\w*|ikan", "ayunan": r"ayunan\w*", "teropong": r"teropong\w*|teleskop\w*"}


def _angka(x):
    return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) else None


class Sembunyi:
    RIWAYAT, MEMBALAS = 12, .6

    def __init__(self, berkas, jam=datetime.now, acak=random):
        self.berkas, self.jam, self.acak = berkas, jam, acak
        self.menyinggung = None
        self.d = {"nomor": 0, "hilang": None, "riwayat": []}
        try:
            isi = json.loads(berkas.read_text("utf-8"))
            if isinstance(isi.get("riwayat"), list) and (isi.get("hilang") is None or isi["hilang"]["apa"] in BARANG):
                self.d.update(isi)
        except FileNotFoundError:
            pass
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            print("[sembunyi] berkasnya rusak; mulai dari kosong")

    def simpan(self):
        sementara = self.berkas.with_suffix(".tmp")
        try:
            sementara.write_text(json.dumps(self.d, ensure_ascii=False, indent=1), "utf-8")
            os.replace(sementara, self.berkas)
        except OSError as e:
            print(f"[sembunyi] gagal disimpan: {e}")

    def _kini(self):
        return self.jam().isoformat(timespec="seconds")

    @property
    def hilang(self):
        return self.d["hilang"]

    @property
    def mencari(self):
        """Dia sudah sadar dan sedang mencarinya."""
        return bool(self.hilang and self.hilang["tahu"])

    @staticmethod
    def dekat(x, z):
        return TEMPAT[min(LETAK, key=lambda k: math.hypot(LETAK[k][0] - x, LETAK[k][1] - z))]

    # --- yang terjadi
    def taruh(self, d):
        """Penggunanya menyembunyikan satu barang. Satu dulu: yang kemarin harus ketemu sebelum yang berikutnya."""
        apa, x, z = d.get("apa"), _angka(d.get("x")), _angka(d.get("z"))
        if self.hilang or apa not in BARANG or x is None or z is None or math.hypot(x, z) > 13.3 or math.hypot(x - BARANG[apa][2][0], z - BARANG[apa][2][1]) < 1.8:
            return False
        self.d["nomor"] += 1
        self.d["hilang"] = {"id": self.d["nomor"], "apa": apa, "x": round(x, 2), "z": round(z, 2), "kapan": self._kini(), "tahu": False, "curiga": "", "jawab": "", "petunjuk": "", "bohong": 0}
        self.simpan()
        return True

    def sadar(self):
        if not self.hilang or self.hilang["tahu"]:
            return False
        self.hilang["tahu"] = True
        self.simpan()
        return True

    def menuduh(self):
        if not self.mencari or self.hilang["curiga"]:
            return False
        self.hilang["curiga"] = self._kini()
        self.simpan()
        return True

    def kosong(self):
        """Tempat yang ditunjuk temannya ternyata tidak ada apa-apanya. Kembalikan tempat itu."""
        if not self.mencari or not self.hilang["petunjuk"]:
            return ""
        tempat, self.hilang["petunjuk"] = self.hilang["petunjuk"], ""
        self.hilang["bohong"] += 1
        self.simpan()
        return tempat

    def selesai(self, oleh):
        """oleh: "tsumii" menemukannya, "dia" mengembalikannya. Kembalikan catatan kejadiannya."""
        h = self.hilang
        if not h:
            return None
        self.d["hilang"] = None
        r = {k: h[k] for k in ("apa", "x", "z", "kapan", "tahu", "jawab", "petunjuk", "bohong")} | {"oleh": oleh, "selesai": self._kini(), "disinggung": False}
        if h["tahu"]:                               # yang dikembalikan sebelum dia sadar tidak pernah dia ketahui
            self.d["riwayat"] = [*self.d["riwayat"], r][-self.RIWAYAT:]
        self.simpan()
        return r

    def lupakan(self):
        self.d["riwayat"], self.menyinggung = [], None
        self.simpan()

    # --- kata-kata penggunanya selagi barangnya hilang
    def ucapan(self, teks, bernama=lambda _: None):
        """Kembalikan (catatan untuk Claude, yang perlu dilakukan badannya). bernama: mencari benda buatan menurut namanya."""
        h = self.hilang
        if not h or len(teks) > 160:
            return "", None
        t, milik = baca_ketikan(teks) or teks, BARANG[h["apa"]][0]
        tempat = next((k for k, p in SEBUT.items() if re.search(rf"\b(?:{p})\b", t, re.I)), None)
        disebut = re.search(r"\b(?:" + "|".join(x.split()[0] for x in BARANG) + r")\w*", t, re.I)
        if not h["tahu"]:                          # dia belum sadar; baru tahu kalau temannya sendiri yang membocorkan
            if not (disebut and (NGAKU.search(t) or re.search(r"\b(?:hilang|ilang|ke mana|kemana)\b", t, re.I))) or NGELES.search(t) and not re.search(r"\b(?:hilang|ilang)\b", t, re.I):
                return "", None
            self.sadar()
            if not NGAKU.search(t) or NGELES.search(t):
                return f"Dari kata-katanya kamu baru sadar: {milik} tidak ada di tempatnya. Kamu langsung mulai mencarinya.", {"cari": True}
        if BALIK.search(t) and not SURUH.search(t):
            self.selesai("dia")
            return f"Dia mengembalikan {milik} ke tempatnya. Kamu lega tapi gengsi: omeli sebentar, lalu selesai.", {"kembali": True}
        catatan, aksi, pendek = [], None, len(t.split()) <= 4
        baru = h["curiga"] and not h["jawab"] and self.jam() - datetime.fromisoformat(h["curiga"]) < timedelta(minutes=4)
        if not tempat and (m := SUHU.match(t)):
            panas = m[1].lower() not in ("dingin", "jauh")
            return f"Dia memberi petunjuk seperti permainan panas-dingin: katanya {'kamu sudah dekat' if panas else 'kamu masih jauh'}. Kamu menurutinya sambil pura-pura tidak butuh bantuan.", {"panas": panas}
        if not re.search(rf"\b{_TIDAK} mau {_BALIK}", t, re.I) and (NGELES.search(t) or baru and pendek and TIDAK.search(t)):
            h["jawab"] = "mengelak"
            catatan.append(f"Dia bilang tidak tahu apa-apa soal {milik}. Kamu tidak punya bukti, tapi tidak percaya begitu saja: cuma ada kalian berdua di sini.")
        elif NGAKU.search(t) or baru and pendek and YA.search(t):
            h["jawab"] = "mengaku"
            catatan.append(f"Dia mengaku menyembunyikan {milik}. Kamu sudah menduganya. Omeli dengan bercanda" + ("." if tempat else ", dan tuntut petunjuk atau minta dikembalikan; kalau tidak, kamu cari sendiri."))
        benda = None if tempat else bernama(t)
        if (tempat or benda) and not re.search(rf"\b{_TIDAK} (?:di|ada di|ke)\b", t, re.I):
            h["petunjuk"] = TEMPAT[tempat] if tempat else benda["nama"]
            catatan.append(f"Dia menunjuk {h['petunjuk']}. Kamu lari memeriksanya sekarang, dan belum tahu dia jujur atau menipumu.")
            aksi = {"petunjuk": tempat or benda["id"]}
        self.simpan()
        return " ".join(catatan), aksi

    # --- yang dia tahu
    def untuk_otak(self):
        if not self.mencari:
            r = self.d["riwayat"][-1] if self.d["riwayat"] else None
            return self.ingatan() if r and self.jam() - datetime.fromisoformat(r["selesai"]) < timedelta(hours=2) else ""
        h, milik = self.hilang, BARANG[self.hilang["apa"]][0]
        jawab = {"mengaku": "Dia sudah mengaku menyembunyikannya, tapi kamu masih harus mencarinya.", "mengelak": "Dia bilang tidak tahu apa-apa; kamu curiga, tapi tidak punya bukti."}.get(h["jawab"], "Kamu mulai curiga dia pelakunya, karena cuma ada kalian berdua di sini." if h["curiga"] else "")
        return f"Sekarang {milik} HILANG dari tempatnya dan kamu sedang mencarinya ke mana-mana. Kamu belum tahu ada di mana; jangan mengaku sudah menemukannya. {jawab}{' Dia sudah menipumu dengan petunjuk palsu.' if h['bohong'] else ''} Ini permainan: boleh mengomel, jangan sungguh-sungguh marah atau sedih."

    def cerita(self, r):
        """Satu kejadian yang sudah selesai, dalam satu kalimat."""
        milik = BARANG[r["apa"]][0]
        akhir = f"kamu menemukannya di dekat {self.dekat(r['x'], r['z'])}" if r["oleh"] == "tsumii" else "dia mengembalikannya sendiri"
        return f"dia menyembunyikan {milik}, dan {akhir}{'; dia sempat pura-pura tidak tahu' if r['jawab'] == 'mengelak' else ''}"

    def _lalu(self, r):
        hari = (self.jam().date() - datetime.fromisoformat(r["selesai"]).date()).days
        return "tadi" if hari <= 0 else "kemarin" if hari == 1 else f"{hari} hari yang lalu"

    def ingatan(self):
        """Untuk obrolan di mana pun: kejadian terakhir saja, selama masih segar."""
        r = self.d["riwayat"][-1] if self.d["riwayat"] else None
        if not r or self.jam() - datetime.fromisoformat(r["selesai"]) > timedelta(days=7):
            return ""
        n = len(self.d["riwayat"])
        return f"Di duniamu, {self._lalu(r)} {self.cerita(r)}.{f' Belakangan ini sudah {n} kali dia melakukannya.' if n > 2 else ''} Itu bercanda dan sudah selesai; boleh kamu sindir sesekali, jangan diungkit terus."

    def singgung(self):
        """Sekali saja, di hari lain: 'Bukuku masih ada. Tumben.'"""
        r = self.d["riwayat"][-1] if self.d["riwayat"] else None
        self.menyinggung = None
        if self.hilang or not r or r["disinggung"] or not 1 <= (self.jam().date() - datetime.fromisoformat(r["selesai"]).date()).days <= 7:
            return ""
        self.menyinggung = r
        return f" Kamu ingat: {self._lalu(r)} {self.cerita(r)}. Hari ini {BARANG[r['apa']][0]} masih ada di tempatnya. Barang itu milikMU, bukan miliknya. Sambut dia dengan sindiran kecil soal itu."

    def tersinggung(self):
        """Sindirannya sungguh terucap."""
        if self.menyinggung:
            self.menyinggung["disinggung"], self.menyinggung = True, None
            self.simpan()

    def ingin_membalas(self):
        return self.acak.random() < self.MEMBALAS

    # --- untuk halamannya
    def untuk_dunia(self, **lain):
        """hafal: tempat-tempat dia pernah menemukannya, yang terbaru di depan. Itu yang diperiksanya lebih dulu."""
        h, hafal = self.hilang, []
        for r in reversed(self.d["riwayat"]):
            if r["oleh"] == "tsumii" and all(math.hypot(r["x"] - x, r["z"] - z) > 2.5 for x, z in hafal):
                hafal.append([r["x"], r["z"]])
        return {"jenis": "barang", "hilang": h and {k: h[k] for k in ("id", "apa", "x", "z", "tahu", "curiga")}, "hafal": hafal[:2], **lain}

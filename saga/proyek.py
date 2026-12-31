"""Proyek bareng: sesuatu yang dibangun Tsumii dan penggunanya berdua selama beberapa hari.

Bagiannya dibagi. Dia mengerjakan bagiannya paling banyak satu sehari, lewat jalan yang sama dengan bangunannya sendiri
(bangunan.py); bagian penggunanya selesai begitu bendanya digambar atau ditaruh di dalam lingkaran kapurnya. Tidak ada tenggat,
dan bagian yang belum dikerjakan tidak pernah ditagih lebih dari sekali sehari.
"""
import json
import math
import os
import re
from datetime import datetime, timedelta

from .bangunan import _angka, _kata, _teks
from .benang import baca_ketikan

# kunci: (nama, bagian Tsumii, bagian penggunanya). Bagian penggunanya diambil dari benda yang bisa langsung ditaruh, tapi boleh juga digambar sendiri.
CONTOH = {
    "taman": ("taman kecil", ["petak bunga berpagar rendah", "air mancur mungil"], ["pohon", "lampu"]),
    "kafe": ("kafe kucing", ["papan nama berbentuk kepala kucing", "rak kue kecil"], ["bangku", "pagar"]),
    "bintang": ("pos pengamat bintang", ["bantal besar untuk memandangi langit", "papan peta bintang"], ["lampu", "kincir"]),
}
_BARENG = r"(?:bareng\w*|berdua|sama[- ]sama|bersama|kita|kolab\w*)"
AJAK = re.compile(rf"\bproye?k\b.{{0,30}}\b{_BARENG}|\b{_BARENG}\b.{{0,40}}\bproye?k\b|\b(?:bikin|buat|bangun|garap)\w*\b.{{0,40}}\b{_BARENG}\b|\b{_BARENG}\b.{{0,14}}\b(?:bikin|buat|bangun|garap)\w*\b", re.I)
TEMA = {"taman": r"taman|kebun|bunga", "kafe": r"kafe|cafe|warung|kucing", "bintang": r"bintang|langit|observatorium"}
LANJUT = re.compile(r"\b(?:lanjut\w*|terus(?:in|kan)|kerja(?:in|kan)|selesai(?:in|kan))\b.{0,30}\b(?:proye?k\w*|bagian(?:mu| ?kamu)|taman\w*|kafe\w*)", re.I)
BATAL = re.compile(r"\b(?:batal\w*|sudahi|hentikan|berhenti|stop)\b.{0,20}\bproye?k", re.I)
YA, TIDAK = re.compile(r"^\W*(?:i?ya+h?|yoi|a?y[ou]+k*|bole+h*|oke\w*|gas\w*|mau+|setuju|sip|siap|let'?s go)\b", re.I), re.compile(r"^\W*(?:nggak|enggak|tidak|jangan|males|malas|nanti|lain kali|skip|belum)\b", re.I)


class Proyek:
    LEBAR, AJAKAN, TOLAKAN = 5.4, 4, 9          # sejauh ini benda dianggap bagiannya; hari antara ajakannya, dan sesudah ditolak

    def __init__(self, berkas, jam=datetime.now):
        self.berkas, self.jam = berkas, jam
        self.d = {"nomor": 0, "kini": None, "jadi": [], "ajakan": None, "diajak": ""}
        try:
            isi = json.loads(berkas.read_text("utf-8"))
            if isinstance(isi.get("jadi"), list) and (isi.get("kini") is None or all(b["siapa"] in ("tsumii", "kamu") for b in isi["kini"]["bagian"])):
                self.d.update(isi)
        except FileNotFoundError:
            pass
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            print("[proyek] berkasnya rusak; mulai dari kosong")

    def simpan(self):
        sementara = self.berkas.with_suffix(".tmp")
        try:
            sementara.write_text(json.dumps(self.d, ensure_ascii=False, indent=1), "utf-8")
            os.replace(sementara, self.berkas)
        except OSError as e:
            print(f"[proyek] gagal disimpan: {e}")

    def _kini(self):
        return self.jam().isoformat(timespec="seconds")

    @property
    def kini(self):
        return self.d["kini"]

    def sisa(self, siapa):
        return [b for b in self.kini["bagian"] if b["siapa"] == siapa and not b["selesai"]] if self.kini else []

    # --- sepakat
    def mulai(self, nama, bagianku, bagiannya):
        rapi = lambda daftar: list(dict.fromkeys(filter(None, (_teks(x, 60).lower().strip(" .") for x in daftar))))[:2]
        nama, bagianku, bagiannya = _teks(nama, 40).lower().strip(" ."), rapi(bagianku), rapi(bagiannya)
        if self.kini or len(nama) < 3 or not bagianku or not bagiannya:
            return False
        self.d["nomor"] += 1
        self.d["kini"] = {"id": self.d["nomor"], "nama": nama, "mulai": self._kini(), "x": None, "z": None, "dorong": "", "disebut": f"{self.jam():%Y-%m-%d}",
                          "bagian": [{"siapa": s, "apa": a, "selesai": "", "benda": None, "coba": []} for s, isi in (("tsumii", bagianku), ("kamu", bagiannya)) for a in isi]}
        self.d["ajakan"] = None
        self.simpan()
        return True

    def contoh(self, kunci):
        return kunci in CONTOH and self.mulai(*CONTOH[kunci])

    def dari_claude(self, isi):
        """'nama | bagianku ; bagianku | bagiannya ; bagiannya'"""
        nama, *b = [x.strip() for x in isi.split("|")]
        bagi = {"aku": [], "kamu": []}
        for i, x in enumerate(b[:2]):
            for y in x.split(";"):          # sering ditulisnya "aku bikin tangga ; kamu bikin atap" dalam satu bagian
                m = re.match(r"\s*(?:(aku|ku|kamu|kau)\b\s*)?(?:(?:yang )?(?:bikin|buat|gambar|taruh|bangun|pasang)\w*\s+)?(.*)", y, re.I | re.S)
                siapa = ("aku" if m[1].lower() in ("aku", "ku") else "kamu") if m[1] else ("aku", "kamu")[i]
                bagi[siapa] += re.split(r"\s+dan\s+|,", m[2]) if m[1] else [m[2]]
        return self.mulai(nama, bagi["aku"], bagi["kamu"])

    def letak(self, d):
        x, z = _angka(d.get("x"), -13, 13, None), _angka(d.get("z"), -13, 13, None)
        if not self.kini or self.kini["x"] is not None or None in (x, z) or math.hypot(x, z) > 13.2:
            return False
        self.kini.update(x=round(x, 2), z=round(z, 2))
        self.simpan()
        return True

    def batal(self):
        nama, self.d["kini"] = self.kini and self.kini["nama"], None
        self.simpan()
        return nama

    # --- mengerjakan
    def giliranku(self):
        """Bagian Tsumii yang boleh dikerjakan sekarang, atau None: satu sehari, kecuali diajak meneruskan."""
        p, hari = self.kini, f"{self.jam():%Y-%m-%d}"
        if not p or p["x"] is None or self.jam() - datetime.fromisoformat(p["mulai"]) < timedelta(seconds=40):
            return None
        if any(b["siapa"] == "tsumii" and b["benda"] and not b["selesai"] for b in p["bagian"]):
            return None                 # sedang digambarnya
        if any(b["siapa"] == "tsumii" and b["selesai"].startswith(hari) for b in p["bagian"]) and p["dorong"] != hari:
            return None
        return next((b for b in self.sisa("tsumii") if sum(x == hari for x in b["coba"]) < 2), None)

    def dicoba(self, b):
        b["coba"] = [*b["coba"], f"{self.jam():%Y-%m-%d}"][-4:]
        if self.kini["dorong"]:
            self.kini["dorong"] = "sudah " + self.kini["dorong"]
        self.simpan()
        return f"{b['apa']}, untuk {self.kini['nama']} yang kalian bangun berdua"

    def digarap(self, permintaan, benda):
        """Rancangannya jadi dan mulai digambar."""
        for b in self.sisa("tsumii"):
            if permintaan.startswith(b["apa"] + ","):
                b["benda"] = benda["id"]
                self.simpan()
                return True
        return False

    def _tuntas(self, b, benda):
        b.update(selesai=self._kini(), benda=benda["id"])
        self.simpan()
        return b

    def selesai_digambar(self, benda):
        return next((self._tuntas(b, benda) for b in self.sisa("tsumii") if b["benda"] == benda["id"]), None)

    def dari_pengguna(self, benda, digambar=False):
        """Benda baru penggunanya di dalam lingkaran: bagian yang mana? Gambar sendiri boleh mengisi bagian apa saja."""
        p = self.kini
        if not p or p["x"] is None or math.hypot(benda["x"] - p["x"], benda["z"] - p["z"]) > self.LEBAR:
            return None
        sisa = self.sisa("kamu")
        b = next((b for b in sisa if _kata(b["apa"]) & _kata(benda["nama"])), sisa[0] if sisa and digambar else None)
        return b and self._tuntas(b, benda)

    def dihapus(self, nomor):
        """Bendanya dihapus sebelum proyeknya selesai: bagiannya kembali belum selesai."""
        for b in self.kini["bagian"] if self.kini else ():
            if b["benda"] == nomor:
                b.update(selesai="", benda=None)
                self.simpan()

    def tamat(self):
        """Semua bagiannya selesai? Pindahkan ke yang sudah jadi, dan kembalikan."""
        p = self.kini
        if not p or any(not b["selesai"] for b in p["bagian"]):
            return None
        self.d["kini"] = None
        r = {"nama": p["nama"], "mulai": p["mulai"], "selesai": self._kini(), "x": p["x"], "z": p["z"], "bagian": [[b["siapa"], b["apa"]] for b in p["bagian"]]}
        self.d["jadi"] = [*self.d["jadi"], r][-12:]
        self.simpan()
        return r

    # --- kata-kata
    def _daftar(self, siapa, bagian=None):
        return ", ".join(b["apa"] + (" (sudah)" if b["selesai"] else "") for b in (bagian or self.kini["bagian"]) if b["siapa"] == siapa)

    def lama(self, r):
        n = (self.jam().date() - datetime.fromisoformat(r["mulai"]).date()).days + 1
        return "hari ini juga" if n <= 1 else f"selama {n} hari"

    def sebut_sisa(self):
        a, b = [x["apa"] for x in self.sisa("tsumii")], [x["apa"] for x in self.sisa("kamu")]
        return " ".join(filter(None, (f"Bagianmu yang belum: {', '.join(a)}." if a else "Bagianmu sudah selesai semua.", f"Bagian dia yang belum: {', '.join(b)}; terserah dia kapan, jangan menagih." if b else "Bagian dia sudah selesai semua.")))

    def untuk_otak(self):
        if p := self.kini:
            return f"Kamu dan dia sedang membangun {p['nama']} bersama di duniamu, di dalam lingkaran kapur. Bagianmu: {self._daftar('tsumii')}. Bagian dia: {self._daftar('kamu')}. Kamu mengerjakan paling banyak satu bagian sehari; jangan mengaku sudah mengerjakan yang belum."
        r = self.d["jadi"][-1] if self.d["jadi"] else None
        return f"Yang pernah kalian bangun berdua di duniamu: {', '.join(x['nama'] for x in self.d['jadi'][-3:])}." if r else ""

    def singgung(self):
        """Sekali sehari saat dia datang: sampai mana proyek kalian."""
        p, hari = self.kini, f"{self.jam():%Y-%m-%d}"
        if not p or p["disebut"] == hari or p["x"] is None:
            return ""
        return f" Proyek {p['nama']} kalian belum selesai. {self.sebut_sisa()} {'Hari ini kamu mau meneruskan bagianmu; sebut sekilas.' if self.sisa('tsumii') else 'Boleh kamu sebut sekilas tanpa menagih.'}"

    def tersinggung(self):
        if self.kini:
            self.kini["disebut"] = f"{self.jam():%Y-%m-%d}"
            self.simpan()

    def mau_mengajak(self, akrab):
        """Kunci CONTOH yang mau diajaknya, atau ''. Hanya kalau sudah cukup kenal, dan jarang."""
        if self.kini or self.d["ajakan"] or akrab < 1 or self.d["diajak"] > self._kini():
            return ""
        sudah = {r["nama"] for r in self.d["jadi"]}
        return next((k for k, (nama, *_) in CONTOH.items() if nama not in sudah), "")

    def mengajak(self, kunci):
        self.d["ajakan"] = {"apa": kunci, "kapan": self._kini()}
        self.d["diajak"] = (self.jam() + timedelta(days=self.AJAKAN)).isoformat(timespec="seconds")
        self.simpan()

    def ucapan(self, teks):
        """Kembalikan (catatan untuk Claude, True kalau proyeknya berubah)."""
        t = baca_ketikan(teks) or teks
        if len(t) > 200:
            return "", False
        if a := self.d["ajakan"]:
            segar = self.jam() - datetime.fromisoformat(a["kapan"]) < timedelta(minutes=5)
            if segar and not self.kini and len(t.split()) <= 8:
                if TIDAK.search(t):
                    self.d["ajakan"], self.d["diajak"] = None, (self.jam() + timedelta(days=self.TOLAKAN)).isoformat(timespec="seconds")
                    self.simpan()
                    return "Dia belum mau membangun bersama. Terima dengan santai dan jangan diungkit lagi.", False
                if YA.search(t) and self.contoh(a["apa"]):
                    return self.sepakat(), True
            if not segar:
                self.d["ajakan"] = None
                self.simpan()
        if self.kini:
            if BATAL.search(t):
                return f"Proyek {self.batal()} kalian dihentikan karena dia memintanya. Benda yang sudah ada tetap di tempatnya. Tidak apa-apa; jangan membuatnya merasa bersalah.", True
            if LANJUT.search(t):
                hari = f"{self.jam():%Y-%m-%d}"
                if self.sisa("tsumii") and hari not in self.kini["dorong"]:
                    self.kini["dorong"] = hari
                    self.simpan()
                    return f"Dia mengajakmu meneruskan {self.kini['nama']}. Kamu setuju mengerjakan bagianmu berikutnya sebentar lagi. {self.sebut_sisa()}", False
                return f"Dia bertanya soal {self.kini['nama']}. {self.sebut_sisa()} Bagianmu berikutnya kamu kerjakan besok." if self.sisa("tsumii") else self.sebut_sisa(), False
            return "", False
        if AJAK.search(t) and not re.search(r"\?|\b(?:pr|kp|(?:tugas|skripsi|laporan|kuliah|kampus|kode|aplikasi|web|sekolah|kantor|kerjaan)\w*)\b", t, re.I):
            tema = next((k for k, p in TEMA.items() if re.search(p, t, re.I)), None)
            if tema and re.search(r"\b(?:di )?dunia|proye?k|bareng|berdua", t, re.I) and self.contoh(tema):
                return self.sepakat(), True
            return ("Kalau maksudnya membangun sesuatu berdua di duniamu, dan kamu mau (gengsi dulu), di baris terakhir tulis: @proyek NAMA | bagianmu ; bagianmu | bagian dia ; bagian dia (contoh: @proyek jembatan kecil | papan kayu ; pagar tali | lampu ; pohon). "
                    "Satu atau dua benda sederhana untuk masing-masing. Kalau maksudnya bukan itu, abaikan catatan ini."), False
        return "", False

    def sepakat(self):
        p = self.kini
        return f"Kalian sepakat membangun {p['nama']} bersama di duniamu selama beberapa hari. Bagianmu: {self._daftar('tsumii')}. Bagian dia: {self._daftar('kamu')}, ditaruh atau digambar di dalam lingkaran kapur yang baru kamu buat di tanah. Terima dengan semangat yang ditutupi gengsi."

    def untuk_dunia(self):
        p = self.kini
        return {"jenis": "proyek", "contoh": [[k, v[0]] for k, v in CONTOH.items()], "kini": p and {**{k: p[k] for k in ("id", "nama", "x", "z")}, "bagian": [{"siapa": b["siapa"], "apa": b["apa"], "selesai": bool(b["selesai"]), "digarap": bool(b["benda"])} for b in p["bagian"]]}}

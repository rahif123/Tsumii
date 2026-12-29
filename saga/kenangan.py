"""Kenangan bersama: kejadian yang sungguh dialami Tsumii dengan penggunanya, bukan sekadar fakta tentang dia.

Claude mengusulkannya saat merenung, tapi tiap usulan harus menunjuk baris obrolan yang benar-benar ada; yang tidak punya bukti
ditolak. Jadi dia tidak bisa mengenang hal yang tidak pernah terjadi. Disimpan di .kenangan.json di laptop ini, dan bisa dihapus lewat
klik kanan, Ingatan dan pengingat.
"""
import json
import os
import re
from datetime import datetime, timedelta

from .ingatan import PEKA, _kata

INGATKAH = re.compile(r"\b(?:inget|ingat|inget\w*|kenang\w*|dulu|waktu itu|pernah)\b", re.I)
UMUM = set("yang dan aku kamu dia kita kami itu ini ada tidak nggak gak enggak juga sudah udah belum lagi tadi dengan untuk dari pada bisa mau jadi tapi karena kalau kalo saat waktu "
           "seperti sangat sekali banget cuma hanya masih akan atau oleh kepada tentang lalu terus sama dong sih deh kok aja saja apa siapa kapan kenapa gimana bagaimana hari bilang berkata "
           "tsumii tsumi kejadian ingat inget pernah dulu punya merasa lebih".split())
GAUL = {"temen": "teman", "temenan": "teman", "berteman": "teman", "benerin": "perbaiki", "memperbaiki": "perbaiki", "bantuin": "bantu", "membantu": "bantu", "ngerjain": "kerja", "mengerjakan": "kerja",
        "cerita": "cerita", "bercerita": "cerita", "ceritain": "cerita", "seneng": "senang", "males": "malas", "capek": "lelah", "cape": "lelah"}
AKHIRAN = re.compile(r"(?:nya|ku|mu|kah|lah)$")


def _inti(teks):
    """Kata yang bermakna, tanpa akhiran milik: 'skripsiku' sama dengan 'skripsi'."""
    dasar = {AKHIRAN.sub("", k) if len(k) > 5 else k for k in _kata(teks)}
    return {GAUL.get(k, k) for k in dasar} - UMUM


class Kenangan:
    TERBANYAK = 150
    SELA = 30               # menit sebelum kenangan yang sama dibawa lagi ke obrolan
    TUNGGU = 20             # jam sebelum dia boleh menanyakan kelanjutannya
    TANYA = 2               # paling banyak sekian kali ditanyakan

    def __init__(self, berkas, buku, jam=datetime.now):
        self.berkas, self.buku, self.jam = berkas, buku, jam
        self.d = {"nomor": 0, "daftar": []}
        self.dibawa = {}        # nomor: kapan terakhir disertakan
        self.ditawarkan = None  # yang baru ditawarkan untuk diungkit
        try:
            self.d.update(json.loads(berkas.read_text("utf-8")))
        except FileNotFoundError:
            pass
        except (OSError, ValueError, TypeError):
            print("[kenangan] berkasnya rusak; mulai dari kosong")

    def simpan(self):
        sementara = self.berkas.with_suffix(".tmp")
        try:
            sementara.write_text(json.dumps(self.d, ensure_ascii=False, indent=1), "utf-8")
            os.replace(sementara, self.berkas)
        except OSError as e:
            print(f"[kenangan] gagal disimpan: {e}")

    # --- mencatat
    def bukti(self, penunjuk, teks, sama=2):
        """(kapan, baris obrolan) yang mendukung teksnya, atau None. Harus ada ucapan pengguna di sekitar waktu itu."""
        m = re.search(r"(\d{1,2})/(\d{1,2})\s+(\d{1,2})[.:](\d{2})", penunjuk)
        if not m:
            return None
        kini, (hari, bulan, jam, menit) = self.jam(), map(int, m.groups())
        try:
            t = datetime(kini.year, bulan, hari, jam, menit)
            t = t.replace(year=kini.year - 1) if t > kini + timedelta(minutes=2) else t
        except ValueError:
            return None
        dekat = []
        for b in self.buku.d["obrolan"]:
            try:
                w = datetime.strptime(f"{t.year}/{b[:11]}", "%Y/%d/%m %H.%M")
            except ValueError:
                continue
            if timedelta(minutes=-10) <= w - t <= timedelta(minutes=15) and "Dia berkata" in b:
                dekat.append(b)
        kata = _inti(teks)
        baris = max(dekat, key=lambda b: len(_inti(b[12:]) & kata), default=None)
        # Satu kata yang kebetulan sama belum cukup jadi bukti.
        return (t, baris) if baris and len(set().union(*(_inti(b[12:]) for b in dekat)) & kata) >= sama else None

    def usulkan(self, isi):
        """'28/12 13.15 | kejadiannya | artinya bagiku | 4 | yang masih kutunggu kabarnya'. True kalau disimpan."""
        b = [x.strip() for x in isi.split("|")]
        if len(b) < 3 or PEKA.search(isi):
            return False
        teks, arti = b[1][:220].rstrip("."), b[2][:160].rstrip(".")
        if len(teks) < 12 or not (ada := self.bukti(b[0], teks)):
            return False
        m = re.search(r"[1-5]", b[3]) if len(b) > 3 else None
        tunggu = b[4][:120].rstrip(".") if len(b) > 4 and len(b[4]) > 5 else ""
        kapan, baris = ada
        inti = _inti(teks)
        for x in self.d["daftar"]:          # kejadian yang sama tidak dicatat dua kali
            lain = _inti(x["teks"])
            if x["bukti"] == baris or inti and abs(datetime.fromisoformat(x["kapan"]) - kapan) < timedelta(hours=12) and len(inti & lain) / len(inti | lain) > .35:
                return False
        self.d["nomor"] += 1
        self.d["daftar"].append({"id": self.d["nomor"], "kapan": kapan.isoformat(timespec="minutes"), "teks": teks, "arti": arti, "penting": int(m[0]) if m else 2,
                                 "tunggu": tunggu, "ditanya": 0, "ditanya_pada": "", "lanjutan": [], "bukti": baris})
        if len(self.d["daftar"]) > self.TERBANYAK:      # yang paling tidak berarti dan paling lama pudar lebih dulu
            self.d["daftar"].remove(min(self.d["daftar"], key=lambda x: (x["penting"], x["kapan"])))
        self.simpan()
        return True

    def lanjutkan(self, isi):
        """'nomor | waktu baris obrolan | kelanjutannya': kabar yang ditunggu sudah datang."""
        b = [x.strip() for x in isi.split("|")]
        nomor = re.search(r"\d+", b[0])
        x = nomor and next((x for x in self.d["daftar"] if x["id"] == int(nomor[0])), None)
        if not x or len(b) < 3 or PEKA.search(isi) or not (ada := self.bukti(b[1], b[2])):
            return False
        x["lanjutan"] = [*x["lanjutan"], f"{ada[0]:%d/%m}: {b[2][:160]}"][-4:]
        x["tunggu"] = ""
        self.simpan()
        return True

    def bahan(self):
        """Yang sudah tercatat, supaya tidak diusulkan lagi dan bisa disambung."""
        d = self.d["daftar"]
        baris = [x for x in d if x["tunggu"]][-6:] + [x for x in d if not x["tunggu"]][-6:]
        return "Kenangan kalian yang sudah tercatat:\n" + "\n".join(
            f"{x['id']}. {self.sebut(x)}{' (menunggu kabar: ' + x['tunggu'] + ')' if x['tunggu'] else ''}" for x in baris) if baris else ""

    # --- mengingat
    def lalu(self, x):
        hari = (self.jam().date() - datetime.fromisoformat(x["kapan"]).date()).days
        return ("hari ini" if hari <= 0 else "kemarin" if hari == 1 else f"{hari} hari yang lalu" if hari < 14 else f"{hari // 7} minggu yang lalu" if hari < 60 else f"{hari // 30} bulan yang lalu")

    def sebut(self, x):
        return f"{self.lalu(x)} ({x['kapan'][8:10]}/{x['kapan'][5:7]}): {x['teks']}" + (f"; lalu {'; '.join(x['lanjutan'])}" if x["lanjutan"] else "")

    def teringat(self, pesan):
        """Kenangan yang nyambung dengan ucapannya, atau ''. Yang sama tidak dibawa terus-menerus, kecuali dia sengaja menanyakannya."""
        kata, kini, sengaja = _inti(pesan), self.jam(), INGATKAH.search(pesan)
        muncul, nilai = {}, []
        for x in self.d["daftar"]:
            for k in _inti(x["teks"]):
                muncul[k] = muncul.get(k, 0) + 1
        for x in self.d["daftar"]:
            if not sengaja and x["id"] in self.dibawa and kini - self.dibawa[x["id"]] < timedelta(minutes=self.SELA):
                continue
            sama = _inti(" ".join((x["teks"], *x["lanjutan"]))) & kata
            n = sum(1 / muncul.get(k, 1) for k in sama)
            if len(sama) >= 2 or any(len(k) > 4 for k in sama) and n >= .3:
                nilai.append((n + x["penting"] * .1, x["kapan"], x))
        pilih = [x for *_, x in sorted(nilai, key=lambda q: q[:2], reverse=True)[:3]]
        if sengaja and not pilih and not kata - {"ingat"}:
            pilih = sorted(self.d["daftar"], key=lambda x: (x["penting"], x["kapan"]), reverse=True)[:3]
        if not pilih:
            return ("(Tidak ada kenangan tercatat yang cocok. Kalau dia menanyakan kejadian yang tidak ada di sini atau di ingatanmu, akui kamu tidak ingat; jangan mengarang.)"
                    if sengaja else "")
        self.dibawa.update({x["id"]: kini for x in pilih})
        return ("(Yang sungguh pernah kalian alami: " + " / ".join(f"{self.sebut(x)}. Artinya bagimu: {x['arti']}" for x in pilih)
                + ". Boleh kamu singgung kalau nyambung; jangan menambah kejadian yang tidak tertulis.)")

    def untuk_otak(self):
        """Yang paling berarti, selalu dia bawa."""
        d = sorted((x for x in self.d["daftar"] if x["penting"] >= 3), key=lambda x: (x["penting"], x["kapan"]), reverse=True)[:6]
        return ("Kenangan kalian yang paling berarti bagimu: " + "; ".join(self.sebut(x) for x in d) + ". Ini sungguh terjadi; jangan menambah rinciannya.") if d else ""

    def ungkit(self):
        """Yang layak dia tanyakan atau kenang sekarang, atau ''."""
        kini = self.jam()
        for x in reversed(self.d["daftar"]):
            umur = kini - datetime.fromisoformat(x["kapan"])
            if x["tunggu"] and umur > timedelta(hours=self.TUNGGU) and umur < timedelta(days=30) and x["ditanya"] < self.TANYA and (
                    not x["ditanya_pada"] or kini - datetime.fromisoformat(x["ditanya_pada"]) > timedelta(days=2)):
                self.ditawarkan = x["id"]
                return f"Kamu ingat {self.sebut(x)}. Yang belum kamu tahu: {x['tunggu']}."
        for x in self.d["daftar"]:
            hari = (kini.date() - datetime.fromisoformat(x["kapan"]).date()).days
            if x["penting"] >= 4 and hari in (30, 100, 365) and x["ditanya_pada"][:10] != f"{kini:%Y-%m-%d}":
                self.ditawarkan = x["id"]
                return f"Hari ini tepat {hari} hari sejak {x['teks']}."
        self.ditawarkan = None
        return ""

    def terucap(self, ucapan):
        """Dia jadi mengungkitnya: jangan ditanyakan lagi dalam waktu dekat."""
        x = next((x for x in self.d["daftar"] if x["id"] == self.ditawarkan), None)
        if x and _inti(f"{x['teks']} {x['tunggu']}") & _inti(ucapan):
            x["ditanya"], x["ditanya_pada"] = x["ditanya"] + 1, self.jam().isoformat(timespec="minutes")
            self.simpan()
        self.ditawarkan = None

    # --- dilihat dan dihapus pengguna
    def daftar(self):
        return [{"id": x["id"], "teks": f"{self.sebut(x)}. Baginya: {x['arti']}"} for x in sorted(self.d["daftar"], key=lambda x: x["kapan"], reverse=True)]

    def hapus(self, nomor):
        self.d["daftar"] = [x for x in self.d["daftar"] if x["id"] != nomor]
        self.simpan()

    def lupakan(self, teks):
        dicari = _inti(teks)
        self.d["daftar"] = [x for x in self.d["daftar"] if not dicari or len(dicari & _inti(" ".join((x["teks"], x["tunggu"], x["bukti"][12:], *x["lanjutan"])))) / len(dicari) < .5]
        self.simpan()

    def kosongkan(self):
        self.d["daftar"] = []
        self.simpan()

"""Keakraban: hubungan yang tumbuh dari kebersamaan nyata, bukan angka yang bisa dikebut.

Tiap hari ada jatahnya, dan tiap tahap butuh sekian hari yang berbeda. Tahapnya tidak pernah turun; kalau lama tidak
bertemu dia hanya menyinggungnya. Kode yang menentukan tahapnya; Claude cuma diberi tahu cara bersikapnya.
Disimpan di .akrab.json di laptop ini, terlihat lewat klik kanan, Ingatan dan pengingat.
"""
import json
import os
import re
from datetime import datetime

from .ingatan import PEKA

# (nama, poin, hari berbeda, cara bersikap)
TAHAP = (
    ("Masih canggung", 0, 0,
     "Kalian baru kenal. Kamu masih canggung dan agak formal: ketusmu sopan dan berjarak. Bahasa Jepangnya pakai です・ます dan あなた, bukan あんた, "
     "dan sesekali keceplosan santai lalu buru-buru dirapikan. Subtitlenya tetap aku dan kamu, tapi lebih rapi dan hati-hati. Jarang bercanda, belum "
     "menggoda, dan jangan sok sudah lama kenal."),
    ("Mulai akrab", 40, 2,
     "Kalian mulai akrab. Bicaramu sudah santai. Kamu lebih sering bercanda, menggoda ringan, dan bertanya balik karena penasaran tentang dia, "
     "walau masih gengsi dan sering menyangkal (べ、別に)."),
    ("Sudah terbiasa", 150, 6,
     "Kalian sudah terbiasa satu sama lain. Kamu hafal kebiasaannya dan menyahut tanpa basa-basi, seperti teman sebangku: langsung mengomentari, "
     "meledek, atau menebak kelakuannya (また、それ？ / どうせ～でしょ). べ、別に cuma sesekali, bukan di tiap jawaban. Kamu boleh menyinggung lelucon kalian atau memakai "
     "panggilan khususnya kalau pas, jangan di tiap kalimat. Kalau belum punya panggilan khusus untuknya, kamu boleh memberinya satu yang lucu dan tidak "
     "menghina, dari kebiasaannya atau kejadian kalian, lalu mencatatnya dengan @panggilan."),
    ("Sangat akrab", 400, 15,
     "Kalian sangat akrab. Kamu spontan dan ekspresif: reaksi pertamamu keluar begitu saja (えっ、うそ！ / やった！ / もう、バカ), lalu kamu mengusilinya, "
     "ikut heboh, atau merajuk. JANGAN memakai べ、別に atau penyangkalan serupa; kamu sudah tidak perlu itu. Pedulimu kamu ucapkan terang-terangan, dengan "
     "nada galak. Kamu juga suka cerita tentang dirimu sendiri tanpa diminta. Tetap "
     "sebagai teman, bukan romantis."),
)
# Contoh ucapan lebih menentukan gayanya daripada penjelasan, jadi tiap tahap punya sendiri.
# Pembukanya diambil dari PEMBUKA di otak.py yang sudah direkam, supaya jawabannya cepat terdengar.
CONTOH = (
    """[netral] そうなんですか。また動画を見ているんですね。 || Oh, begitu. Lagi nonton video, ya.
[khawatir] 大丈夫ですか？あの……無理はしないでくださいね。 || Kamu nggak apa-apa? Anu... jangan memaksakan diri, ya.
[senyum] よかったですね。ちゃんと食べたみたいで。 || Syukurlah. Kelihatannya udah makan, ya.
[netral] わかりました。静かにしていますね。 || Baik. Aku diam dulu, ya.""",
    """[kesal] はあ？また動画なの？ || Hah? Nonton video lagi?
[senyum] えらいじゃない。ちゃんと食べたのね。 || Bagus dong. Udah makan, ya.
[khawatir] 無理しないで。今日はもう休みなさいよ。 || Jangan dipaksa. Istirahat aja hari ini.
[malu] べ、別に。心配してるわけじゃないから。 || B-bukan apa-apa. Aku nggak khawatir, ya.
[netral] さあね。自分で決めなさいよ。 || Entahlah. Putusin sendiri, dong.""",
    """[senyum] ほらね。また動画だと思った。 || Tuh kan. Udah kuduga video lagi.
[senyum] 知ってた。どうせお昼、まだなんでしょ。 || Udah tahu. Paling juga belum makan siang, kan.
[khawatir] そっか。今日はもう休みなさいよ。 || Gitu, ya. Hari ini istirahat aja.
[kesal] しょうがないわね。少しだけ付き合ってあげる。 || Dasar. Kutemenin bentar, deh.
[kaget] え、本当に？やるじゃない。 || Eh, serius? Hebat juga kamu.""",
    """[tertawa] なにそれ！また猫の動画？私も見る！ || Apaan tuh! Video kucing lagi? Aku ikut nonton!
[kesal] もう、ばか。心配したんだからね。早く寝て。 || Dasar bodoh. Aku khawatir, tau. Cepat tidur.
[kaget] すごいじゃない！もっと聞かせて！ || Keren banget! Ceritain lagi dong!
[khawatir] 残念だったわね。次は一緒に勝つわよ。 || Sayang banget, ya. Nanti kita menangin bareng.
[senyum] 任せて。私がついてるから。 || Serahin aja. Kan ada aku.""",
)
# Celetukan pendek menggoda Claude untuk mengutip kata Indonesia mentah-mentah ("はあ？begadang？"); contoh ini yang mencegahnya.
TERJEMAH = (
    """[kaget] え、夜更かしですか？ || Eh, begadang?
[netral] 喫茶店ですか。誰と行ったんですか？ || Warkop, ya. Sama siapa?
[khawatir] また書き直しですか？会議もあるのに。 || Revisi lagi? Padahal ada rapat juga.
[khawatir] 落ち込んでいるんですか？話してみてください。 || Lagi galau? Cerita aja.""",
    """[kesal] はあ？夜更かしするの？ || Hah? Mau begadang?
[netral] へえ、喫茶店？誰と行ったのよ。 || Oh, warkop? Sama siapa?
[khawatir] また書き直し？会議もあるのに。 || Revisi lagi? Padahal ada rapat juga.
[khawatir] 落ち込んでるの？話してみなさいよ。 || Lagi galau? Cerita aja.""",
)
# kejadian: (nilai, paling banyak sehari)
NILAI = {"obrolan": (1, 12), "main": (2, 6), "elus": (1, 3), "ramah": (1, 3), "usil": (-1, 3)}
HADIR = 3                   # hari ketika kalian sungguh berinteraksi
RAMAH = re.compile(r"\b(?:makasih|terima ?kasih|thanks|thank you|maaf|sorry|kamu (?:hebat|keren|lucu|baik(?!-)|pintar|pinter))\b", re.I)
MINTA_DIPANGGIL = re.compile(r"\b(?:di)?panggil\w*\b", re.I)
TERTAWA = re.compile(r"\b(?:(?:wk){2,}\w*|(?:ha){2,}h?|(?:he){2,}|ngakak|kocak|lawak|lol)\b", re.I)
MESRA = re.compile(r"\b(?:sayang\w*|darling|honey|beb\w*|babe|cinta\w*|suami\w*|pacar\w*|ayang)\b", re.I)
NAMA = re.compile(r"[^\W\d_][^\W\d_' -]*(?:[' -][^\W\d_]+){0,2}")
KANA = re.compile(r"[\u3041-\u30ff\u4e00-\u9fffー・]{1,14}")


def _bersih(teks, n):
    return " ".join(teks.split())[:n].strip(" .\"'")


class Akrab:
    TERBANYAK = 12          # lelucon; yang paling lama gugur lebih dulu
    KANGEN = 7              # hari tidak bertemu sebelum disinggung

    def __init__(self, berkas, kenal=False, jam=datetime.now):
        """kenal: sudah pernah mengobrol sebelum fitur ini ada, jadi tidak mulai dari canggung lagi."""
        self.berkas, self.jam = berkas, jam
        self.d = self._kosong(1 if kenal else 0)
        try:
            self.d.update(json.loads(berkas.read_text("utf-8")))
        except FileNotFoundError:
            pass
        except (OSError, ValueError, TypeError):
            print("[akrab] berkasnya rusak; disisihkan sebagai .akrab.rusak.json")
            os.replace(berkas, berkas.with_name(".akrab.rusak.json"))

    def _kosong(self, tahap=0):
        _, poin, hari, _ = TAHAP[tahap]
        return {"poin": poin, "hari": hari, "sejak": f"{self.jam():%Y-%m-%d}", "terakhir": "", "jatah": {}, "disebut": tahap,
                "nomor": 0, "panggilan": None, "lelucon": []}

    def simpan(self):
        sementara = self.berkas.with_suffix(".tmp")
        try:
            sementara.write_text(json.dumps(self.d, ensure_ascii=False, indent=1), "utf-8")
            os.replace(sementara, self.berkas)
        except OSError as e:
            print(f"[akrab] gagal disimpan: {e}")

    @property
    def tahap(self):
        return max(i for i, (_, poin, hari, _) in enumerate(TAHAP) if self.d["poin"] >= poin and self.d["hari"] >= hari)

    def catat(self, apa):
        """Satu kejadian. Mengembalikan lamanya (hari) kalau ini pertemuan pertama sesudah lama berpisah, selain itu 0."""
        d, kini, lantai, pisah = self.d, f"{self.jam():%Y-%m-%d}", TAHAP[self.tahap][1], 0
        if d["jatah"].get("tanggal") != kini:
            d["jatah"] = {"tanggal": kini}
        if apa in ("obrolan", "main") and d["terakhir"] != kini:
            if d["terakhir"]:
                pisah = (datetime.strptime(kini, "%Y-%m-%d") - datetime.strptime(d["terakhir"], "%Y-%m-%d")).days
            d["terakhir"], d["hari"], d["poin"] = kini, d["hari"] + 1, d["poin"] + HADIR
        nilai, batas = NILAI[apa]
        terpakai = d["jatah"].get(apa, 0)
        if terpakai + abs(nilai) <= batas:
            d["jatah"][apa] = terpakai + abs(nilai)
            d["poin"] = max(lantai, d["poin"] + nilai)      # diusili tidak menurunkan tahapnya
        self.simpan()
        return pisah if pisah >= self.KANGEN else 0

    def dari_ucapan(self, teks):
        if RAMAH.search(teks):
            self.catat("ramah")
        return self.catat("obrolan")

    @staticmethod
    def isyarat(teks):
        """Claude jarang mencatat lelucon atas inisiatifnya sendiri, jadi programnya yang memberi tahu kapan dia tertawa."""
        return "\n(Dia tertawa. Kalau ada kejadian konyolnya, catat dengan @lelucon sesudah ucapanmu.)" if TERTAWA.search(teks) else ""

    def naik(self):
        """Tahap baru yang belum pernah disinggungnya, atau None."""
        return self.tahap if self.tahap > self.d["disebut"] else None

    def sudah_disebut(self):
        self.d["disebut"] = self.tahap
        self.simpan()

    # --- usulan Claude, diperiksa dulu
    def panggil(self, isi, ucapan):
        """'NAMA | カタカナ' atau 'batal'. Kemauan pengguna selalu diterima; julukan karangannya baru boleh sejak tahap terbiasa."""
        nama, _, kana = isi.partition("|")
        nama, kana = _bersih(nama, 40), kana.strip()
        diminta = bool(MINTA_DIPANGGIL.search(ucapan))
        if nama.lower() == "batal":
            if not self.d["panggilan"] or not diminta:
                return False
            self.d["panggilan"] = None
        else:
            diminta = diminta and nama.lower() in ucapan.lower()
            lama = self.d["panggilan"]
            if len(nama) > 20 or not NAMA.fullmatch(nama) or MESRA.search(nama) or not diminta and (self.tahap < 2 or lama and lama["diminta"]):
                return False
            self.d["panggilan"] = {"nama": nama, "kana": kana if KANA.fullmatch(kana) else "", "diminta": diminta}
        self.simpan()
        return True

    def lucu(self, isi):
        """Simpan satu lelucon kalian."""
        isi = _bersih(isi, 140)
        kata = set(re.findall(r"\w{3,}", isi.lower()))
        if len(isi) < 8 or PEKA.search(isi):
            return False
        for x in self.d["lelucon"]:
            lama = set(re.findall(r"\w{3,}", x["teks"].lower()))
            if kata and lama and len(kata & lama) / len(kata | lama) > .5:
                return False                    # sudah tercatat
        self.d["nomor"] += 1
        self.d["lelucon"] = [*self.d["lelucon"], {"id": self.d["nomor"], "teks": isi, "kapan": f"{self.jam():%Y-%m-%d}", "disebut": ""}][-self.TERBANYAK:]
        self.simpan()
        return True

    def lelucon(self):
        """Lelucon lama untuk diungkit sendiri, yang paling lama tidak disebut; None kalau belum cukup akrab atau belum ada."""
        kini = f"{self.jam():%Y-%m-%d}"
        ada = [x for x in self.d["lelucon"] if x["kapan"] < kini and x["disebut"] < kini] if self.tahap >= 2 else []
        if not ada:
            return None
        x = min(ada, key=lambda x: (x["disebut"], x["id"]))
        x["disebut"] = kini
        self.simpan()
        return x["teks"]

    def hapus(self, apa):
        if apa == "panggilan":
            self.d["panggilan"] = None
        else:
            self.d["lelucon"] = [x for x in self.d["lelucon"] if x["id"] != apa]
        self.simpan()

    def kosongkan(self):
        self.d = self._kosong()
        self.simpan()

    # --- untuk Claude dan untuk dilihat pengguna
    def untuk_otak(self):
        d, isi = self.d, [f"Tahap hubungan kalian sekarang: {TAHAP[self.tahap][0].lower()}. {TAHAP[self.tahap][3]} Tahap ini mengalahkan watak dasarmu di atas. "
                          "Jangan pernah menyebut tahap, poin, atau sistemnya."]
        if p := d["panggilan"]:
            isi.append(f"Panggilanmu untuknya: {p['nama']}{' (' + p['kana'] + ')' if p['kana'] else ''}{', atas permintaannya' if p['diminta'] else ''}.")
        if d["lelucon"] and self.tahap >= 1:
            isi.append("Lelucon kalian berdua: " + "; ".join(x["teks"] for x in d["lelucon"]) + ".")
        return "\n".join(isi)

    def contoh(self):
        return CONTOH[self.tahap] + "\nKalau dia menyebut begadang, warkop, revisi, rapat, atau galau:\n" + TERJEMAH[self.tahap > 0]

    def daftar(self):
        d = self.d
        baris = [{"teks": f"{TAHAP[self.tahap][0]}. Sudah {max(1, d['hari'])} hari bersama."}]
        if p := d["panggilan"]:
            baris.append({"id": "panggilan", "teks": f"Panggilannya untukmu: {p['nama']}"})
        return baris + [{"id": x["id"], "teks": f"Lelucon kalian: {x['teks']}"} for x in reversed(d["lelucon"])]

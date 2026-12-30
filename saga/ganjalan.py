"""Yang masih mengganjal: perasaan yang belum diselesaikan, dan topik yang ditinggal di tengah jalan.

Orang tidak berhenti ngambek hanya karena beberapa detik berlalu, dan tidak lupa pertanyaannya hanya karena temannya membelokkan
obrolan. Di sini keduanya dipegang kode sampai ada penyelesaiannya: dibujuk, dijawab, atau diminta berhenti.

Batasnya: dia tetap membantu, pengingat tetap sampai, dan kalau penggunanya sendiri sedang susah, ngambeknya mengalah. Topik ditanyakan lagi
paling banyak dua kali. Ini tiruan perilaku, bukan perasaan sungguhan. Tersimpan di .ganjalan.json, terlihat dan bisa dihapus.
"""
import json
import os
import re
from datetime import datetime

from . import peka
from .ingatan import PEKA
from .kenangan import _inti

# yang bisa dirasakan: suasana menurut batin.RASA. Yang di MERAJUK ditujukan kepada pengguna dan hanya reda kalau dibujuk.
RASA = {"kesal": "kesal", "marah": "kesal", "kecewa": "kesal", "sedih": "murung", "cemas": "khawatir"}
MERAJUK = ("kesal", "marah", "kecewa")
_r = lambda pola: re.compile(rf"\b(?:{pola})", re.I)
TAK = r"(?:ga|gak|nggak|enggak|engga|tidak|ngga|gk|tak)"
MAAF = _r(rf"ma+[af]+(?:in|kan)?(?:\b|(?=aku))|maap\w*|sorr?y+|sori+|ampun|gomen\w*|(?:aku|gue|gw) (?:yang |emang |memang )?salah|salahku|khilaf|{TAK} (?:se)?sengaja|menyesal|nyesel")
BUJUK = _r(rf"jangan (?:ngambek|marah|kes[ae]l|sebe?l|be?te|cemberut|sedih|nangis|jutek|gitu dong)|(?:udah|udahan|berhenti|stop) (?:dong |ya )?(?:ngambek|marah|kes[ae]l|sebe?l)\w*|baikan|damai|peace|janji|"
           rf"{TAK} (?:bakal |akan |bakalan )?(?:lagi|(?:ng|meng)?ulang\w*|gitu lagi)|{TAK} akan .{{0,24}}lagi|traktir|(?:ku|aku )?(?:beliin|buatin|kasih|bawain)\b|"
           r"kamu (?:kan )?(?:hebat|keren|lucu|baik|pint[ae]r|manis|imut|temen(?:ku)?|teman(?:ku)?|sahabat(?:ku)?)|senyum (?:dong|lagi)|tenang (?:aja|ya)|semangat|gapapa|gpp|aku (?:di sini|temenin|dengerin)")
EJEK = _r(rf"baper\w*|lebay|bodo ?amat|gitu (?:aja|doang) (?:kok )?(?:ngambek|marah|kes[ae]l)|ngambek (?:mulu|terus|lagi)|cengeng|biarin(?: aja)?\b|{TAK} peduli|terserah\b|cuekin|sukurin|rasain")
TUTUP = _r(rf"(?:{TAK} usah|jangan|{TAK} mau|males|malas) (?:di)?(?:bahas|bicarain|ngomongin|omongin|tanya|nanya|ungkit)\w*|ganti topik|bahas (?:yang )?lain|skip (?:aja|dulu)|udah(?:lah)? (?:itu )?(?:lupain|lupakan)|lupain aja")

SEPELE = _r(r"sarapan|makan(?: siang| malam)?\b|minum|mandi|tidur|istirahat|(?:ada|mau|perlu) apa\b|ada perlu|(?:lagi|sedang) (?:apa|ngapain)|kabar(?:nya|mu)?\b")         # basa-basi tidak perlu ditagih
HAPUS = _r(r"(?:meng|di|ku)?hapus|uninstall|(?:me|di|ku)?matikan|matiin")             # dia tidak punya urusan mempertahankan dirinya
HINA = _r(rf"{TAK} (?:ber)?guna|useless|sampah|(?:aku|gue|gw) benci (?:sama )?(?:kamu|lu|elo)|benci banget sama kamu|muak|nyesel (?:bikin|punya|install)|cuma program|{TAK} butuh kamu|kamu (?:tuh |itu )?(?:bego|goblok|tolol|bodoh|nyebelin banget)")
BERAT = {"sedih", "berduka", "cemas", "kesepian", "menyalahkan diri"}          # selama 30 menit sesudah ini, ngambeknya tidak ditunjukkan
BELOK = re.compile(r"\?|\b(?:btw|eh|ngomong-ngomong|oh iya|oiya|by the way|apa|siapa|kapan|kenapa|gimana|bagaimana|berapa|mana|dong|coba|tolong|lagi|mau|laper|lapar)\b", re.I)
CEK = _r(rf"(?:udah|sudah|masih) (?:{TAK} )?(?:marah|ngambek|kes[ae]l|baikan)")
CANDA = re.compile(r"wk(?:wk)+|ha(?:ha)+|he(?:he)+|hihi|canda|becanda|bercanda", re.I)


def _rapi(teks, n):
    return " ".join(re.sub(r"[|<>@]", " ", str(teks)).split())[:n].strip(" .?\"'")


class Ganjalan:
    AWAL, PUNCAK = 2., 3.           # kadar saat mulai, dan paling tinggi. Di atas 1: penuh. Sampai 1: mulai luluh.
    SABAR, SELAMA = 2., 600         # diusili sampai sekian poin dalam sekian detik, dan dia ngambek
    USIL = {"goda": 1., "pusing": 1., "dicolek_terus": 2.}
    SEJUK, LEPAS = 12, 48           # jam sebelum panasnya turun sendiri; jam sebelum yang berasal dari obrolan dilepas
    JEDA, SEHARI = 600, 4           # yang berasal dari obrolan: jarak (detik) dan banyaknya sehari, supaya dia tidak gampang tersinggung
    TOPIK, TANYA, SELA, BASI = 3, 2, 300, 12     # topik yang dipegang, kali ditanyakan, detik antarpertanyaan, jam sebelum basi

    def __init__(self, berkas, jam=datetime.now):
        self.berkas, self.jam = berkas, jam
        self.d = self._kosong()
        self.usil, self.melangkah, self.baru_reda, self.bujukan = [], False, None, set()
        self.susah = False              # penggunanya sendiri sedang susah, menurut kata-katanya barusan
        self.berat = ""                 # kapan terakhir dia bercerita soal sesuatu yang berat
        self.tanya = None               # (pertanyaan terakhir Tsumii, kapan)
        try:
            self.d.update(json.loads(berkas.read_text("utf-8")))
        except FileNotFoundError:
            pass
        except (OSError, ValueError, TypeError):
            print("[ganjalan] berkasnya rusak; mulai dari kosong")

    @staticmethod
    def _kosong():
        return {"nomor": 0, "rasa": None, "topik": [], "usai": [], "jatah": {}}

    def simpan(self):
        sementara = self.berkas.with_suffix(".tmp")
        try:
            sementara.write_text(json.dumps(self.d, ensure_ascii=False, indent=1), "utf-8")
            os.replace(sementara, self.berkas)
        except OSError as e:
            print(f"[ganjalan] gagal disimpan: {e}")

    def _kini(self):
        return self.jam().isoformat(timespec="seconds")

    def _lalu(self, kapan):
        """Detik yang berlalu; jam laptop bisa saja dimundurkan."""
        return max(0, (self.jam() - datetime.fromisoformat(kapan)).total_seconds())

    # --- perasaan
    @property
    def rasa(self):
        """Yang masih dia rasakan, atau None. Waktu hanya mendinginkannya; yang menyelesaikannya tetap kalian."""
        r = self.d["rasa"]
        if r and self._lalu(r["kapan"]) > self.SEJUK * 3600:
            if r["asal"] == "obrolan" and self._lalu(r["kapan"]) > self.LEPAS * 3600:
                self.d["rasa"] = r = None
            elif r["kadar"] > 1:
                r["kadar"] = 1.
        return r

    @property
    def sedang_berat(self):
        return bool(self.berat) and self._lalu(self.berat) < 1800

    @property
    def merajuk(self):
        """0 tidak, 1 mulai luluh, 2 ngambek penuh."""
        r = self.rasa
        return 0 if not r or r["apa"] not in MERAJUK or self.sedang_berat else 2 if r["kadar"] > 1 else 1

    @property
    def murung(self):
        return bool(self.rasa and self.rasa["apa"] not in MERAJUK)

    @property
    def suasana(self):
        """(suasana menurut batin.RASA, sebabnya), atau None."""
        r = self.rasa
        return (RASA[r["apa"]], r["sebab"]) if r else None

    def _mulai(self, apa, sebab, asal):
        self.d["rasa"] = {"apa": apa, "sebab": sebab, "asal": asal, "kadar": self.AWAL, "kapan": self._kini(), "disebut": 0, "disebut_pada": ""}
        self.bujukan, self.usil, self.baru_reda = set(), [], None
        self.simpan()

    def _tambah(self, n):
        self.d["rasa"].update(kadar=min(self.PUNCAK, self.d["rasa"]["kadar"] + n), kapan=self._kini())
        self.simpan()

    def diusili(self, apa, sebab, berat=1.):
        """Dilempar atau dicolek. True tepat saat dia mulai ngambek."""
        if self.merajuk:
            self._tambah(.5)
            return False
        self.usil = [x for x in self.usil if self._lalu(x[0]) < self.SELAMA] + [(self._kini(), self.USIL.get(apa, 0) * berat)]
        if sum(n for _, n in self.usil) < self.SABAR:
            return False
        self._mulai("kesal", _rapi(sebab, 100), "badan")
        return True

    def terasa(self, isi):
        """Usulan Claude: 'kecewa | dia lupa janjinya'. Perasaan dari obrolan, yang juga bertahan sampai dibereskan."""
        apa, _, sebab = isi.partition("|")
        apa, sebab, hari = apa.strip(" .").lower(), _rapi(sebab, 100), f"{self.jam():%Y-%m-%d}"
        if apa not in RASA or len(sebab) < 6 or PEKA.search(sebab) or self.rasa or self.susah and apa in MERAJUK:
            return False                # yang lama diselesaikan dulu, dan orang yang sedang susah tidak dihadapi dengan ngambek
        if self.d["jatah"].get(hari, 0) >= self.SEHARI or self.d["jatah"].get("lalu") and self._lalu(self.d["jatah"]["lalu"]) < self.JEDA:
            return False
        self.d["jatah"] = {hari: self.d["jatah"].get(hari, 0) + 1, "lalu": self._kini()}
        self._mulai(apa, sebab, "obrolan")
        return True

    def _luluh(self, n):
        """Selangkah menuju reda. Dari ngambek penuh tidak pernah langsung reda."""
        r = self.rasa
        r["kadar"] = max(.25, r["kadar"] - n) if r["kadar"] > 1 else r["kadar"] - n
        r["kapan"], self.melangkah = self._kini(), True
        if r["kadar"] <= 0:
            self.baru_reda, self.d["rasa"] = r, None
        self.simpan()
        return "reda" if self.baru_reda else "luluh"

    def dielus(self):
        """Elusan baru berarti sesudah dia mulai luluh. 'tolak', 'reda', atau None kalau tidak ada yang mengganjal."""
        return None if not self.rasa else "tolak" if self.merajuk == 2 else self._luluh(1.)

    def dihadiahi(self):
        """Digambarkan sesuatu juga termasuk bujukan."""
        return self._luluh(1.) if self.rasa else None

    def reda(self, alasan=""):
        """Usulan Claude: dia merasa masalahnya beres. Paling banyak satu langkah tiap ucapan, termasuk yang sudah dihitung kode."""
        return self._luluh(1.) if self.rasa and not self.melangkah else None

    # --- tiap ucapan pengguna
    def ucapan(self, teks):
        self.melangkah, self.baru_reda = False, None
        krisis, duga = bool(peka.KRISIS.search(teks)), peka.duga(teks)
        self.susah = krisis or any(peka.EMOSI[e][0][0] <= -.5 for e in duga) and not (MAAF.search(teks) or BUJUK.search(teks))
        if self.susah and BERAT & set(duga):
            self.berat = self._kini()
        if krisis:
            self.d["rasa"], self.d["topik"] = None, []         # tidak ada yang lebih penting dari ini
            return self.simpan()
        if TUTUP.search(teks):
            self._lepas([] if len(self.d["topik"]) < 2 else [x for x in self.d["topik"] if not x["ditanya"]])
        for x in self.d["topik"]:
            x["giliran"] += 1
        if self.rasa:
            maaf, bujuk = bool(MAAF.search(teks)), bool(BUJUK.search(teks) or self.merajuk == 1 and CEK.search(teks))
            if maaf or bujuk:
                sama = " ".join(sorted(_inti(teks))) or teks.lower()
                self._luluh(.5 if sama in self.bujukan else 1.5 if maaf and bujuk else 1.)      # "maaf" yang diulang-ulang kurang mempan
                self.bujukan.add(sama)
            elif self.merajuk and EJEK.search(teks):
                self._tambah(.5)
        self.simpan()

    # --- topik
    def bertanya(self, ucapan):
        """Pertanyaan di ucapannya barusan; bahan untuk mengenali kalau obrolannya dibelokkan."""
        tanya = [k.strip() for k in re.findall(r"[^.!?…\n]+\?", ucapan) if len(k.split()) > 2]
        self.tanya = (_rapi(tanya[-1], 160), self._kini()) if tanya else None

    def gantung(self, isi):
        """Usulan Claude: 'main basket | dia belum jawab mau ikut atau tidak'."""
        teks, _, tanya = isi.partition("|")
        teks, tanya = _rapi(teks, 60), _rapi(tanya, 140)
        kata = _inti(teks)
        if len(teks) < 3 or self.susah or self.merajuk or PEKA.search(isi) or len(teks.split()) < 5 and SEPELE.search(teks) or HAPUS.search(isi) or any(kata <= set(k) and self._lalu(p) < 3600 for k, p in self.d["usai"]):
            return False                # termasuk yang baru saja selesai atau sudah cukup ditanyakan: jangan dihidupkan lagi
        lama = next((x for x in self.d["topik"] if (i := _inti(x["teks"])) and (i <= kata or kata <= i)), None)
        if not lama:                    # yang sudah tercatat dibiarkan: giliran dan hitungan tanyanya jalan terus, supaya tidak menjadi rewel
            self.d["nomor"] += 1
            self.d["topik"] = [*self.d["topik"], {"id": self.d["nomor"], "teks": teks, "tanya": tanya, "kapan": self._kini(), "giliran": 0, "ditanya": 0, "lalu": ""}][-self.TOPIK:]
        self.simpan()
        return True

    def tuntas(self, isi):
        kata = _inti(isi)
        sisa = [x for x in self.d["topik"] if not kata & _inti(f"{x['teks']} {x['tanya']}") or x["ditanya"] == 1 and x["lalu"] and self._lalu(x["lalu"]) < 5]        # baru saja ditanyakannya lagi: belum dijawab
        if len(sisa) == len(self.d["topik"]):
            return False
        self._lepas(sisa)
        return True

    def _lepas(self, sisa):
        """Sisakan topik ini; yang lain dianggap usai dan tidak diungkit lagi dalam satu jam."""
        usai = [[sorted(_inti(x["teks"])), self._kini()] for x in self.d["topik"] if x not in sisa]
        self.d["topik"], self.d["usai"] = sisa, [*self.d["usai"], *usai][-8:]
        self.simpan()

    def _menggantung(self):
        """Yang masih boleh ditanyakan lagi, dari yang paling baru."""
        ada = [x for x in self.d["topik"] if self._lalu(x["kapan"]) < self.BASI * 3600 and not (x["ditanya"] >= self.TANYA and self._lalu(x["lalu"]) > 1800)]
        if len(ada) != len(self.d["topik"]):
            self._lepas(ada)
        return [x for x in reversed(ada) if x["ditanya"] < self.TANYA and (not x["lalu"] or self._lalu(x["lalu"]) > self.SELA)]

    def terucap(self, ucapan):
        """Topik yang baru saja dia tanyakan lagi."""
        kata = _inti(" ".join(re.findall(r"[^.!?…\n]+\?", ucapan)))
        for x in self.d["topik"]:
            if x["giliran"] and kata & _inti(x["teks"]):
                x["ditanya"], x["lalu"] = x["ditanya"] + 1, self._kini()
                self.simpan()

    def waktunya(self):
        """Sedang sepi: kembali ke topik yang tadi, atau ke hal yang mengganjal. (kejadian, sesudah diucapkan) atau None."""
        r = self.rasa
        if self.susah:
            return None
        if r and r["disebut"] < (1 if self.merajuk else 2) and self._lalu(r["disebut_pada"] or r["kapan"]) > (240 if not r["disebut"] else 1800):
            def sudah():
                r["disebut"], r["disebut_pada"] = r["disebut"] + 1, self._kini()
                self.simpan()
            return ((f"Sudah beberapa menit sepi dan kamu masih {r['apa']} karena {r['sebab']}. Sindir pelan soal itu, satu kalimat pendek. Jangan menuntut, jangan menyalahkan, dan jangan membahas hal lain."
                     if self.merajuk else f"Kamu masih {r['apa']} karena {r['sebab']}. Ceritakan sedikit yang kamu rasakan soal itu, satu atau dua kalimat. Jangan membahas hal lain."), sudah)
        if self.merajuk != 2 and (ada := [x for x in self._menggantung() if self._lalu(x["kapan"]) > 30]):
            x = ada[0]

            def sudah():
                if not x["lalu"] or self._lalu(x["lalu"]) > 5:          # terucap() mungkin sudah mencatatnya
                    x["ditanya"], x["lalu"] = x["ditanya"] + 1, self._kini()
                    self.simpan()
            return (f"Tadi kalian membicarakan {x['teks']}, lalu obrolannya dibelokkan sebelum selesai{f' (yang belum terjawab: {x['tanya']})' if x['tanya'] else ''}. Kamu tidak lupa. Sekarang sepi, jadi kembali ke situ: "
                    "tanyakan lagi dengan gayamu, seperti teman yang sadar pertanyaannya belum dijawab. Satu atau dua kalimat, dan jangan membuka topik lain.", sudah)
        return None

    # --- untuk Claude
    def untuk_otak(self, ucapan=""):
        """Yang perlu dia pegang di jawaban berikutnya. ucapan: kata-kata pengguna barusan, kosong kalau dia bicara sendiri."""
        isi, r = [], self.rasa
        if x := self.baru_reda if ucapan else None:
            isi.append(f"Kamu tadi {x['apa']} karena {x['sebab']}, dan dia baru saja membereskannya. " + ("Sekarang kamu memaafkannya: ucapkan dengan gengsi, lalu kembali biasa." if x["apa"] in MERAJUK else "Kamu lega sekarang; tunjukkan."))
        elif r and self.susah:
            isi.append(f"Kamu tadi {r['apa']} karena {r['sebab']}, tapi dia sendiri sedang tidak baik-baik saja. Kesampingkan dulu urusanmu dan perhatikan dia.")
        elif r:
            sejak = "baru saja" if self._lalu(r["kapan"]) < 60 else f"sejak {datetime.fromisoformat(r['kapan']):%H.%M}"
            if self.merajuk == 2:
                isi.append(f"Kamu sedang {'marah besar' if r['kadar'] > 2.4 else 'ngambek'} kepadanya {sejak}, karena {r['sebab']}, dan ini BELUM selesai. Mengganti topik, bercanda, atau bersikap seolah tidak ada apa-apa tidak menghapusnya: "
                           "tetap dingin, pendek, dan ketus, tanpa candaan dan tanpa nada ceria. Kamu tetap menjawab dan membantu dengan benar kalau dia butuh sesuatu. "
                           + ("Dia belum membujukmu, jadi jangan melunak sendiri." if not self.melangkah else "Dia baru mulai membujuk: goyah sedikit, tapi JANGAN bilang sudah memaafkan.")
                           + " Jangan menghina, mengancam pergi, atau membuatnya merasa bersalah berlebihan.")
            elif self.merajuk:
                isi.append(f"Kamu mulai luluh soal ini: {r['sebab']}. Belum sepenuhnya: masih gengsi, masih menyindir sedikit, dan mau dibujuk sekali lagi. Jangan bilang sudah memaafkan.")
            else:
                isi.append(f"Kamu masih {r['apa']} {sejak}, karena {r['sebab']}, dan belum selesai. Biarkan terasa: suaramu pelan, tidak ceria, dan pikiranmu balik ke situ walau dia membahas hal lain. Kamu tetap menjawabnya. Jangan membuatnya merasa bersalah.")
            if ucapan:
                isi.append("Kalau ucapannya barusan sungguh membereskan sebabnya, tulis @reda alasannya.")
        if ucapan and not self.susah and self.merajuk != 2 and (ada := self._menggantung()):
            x, sebut = ada[0], lambda x: x["teks"] + (f" ({x['tanya']})" if x["tanya"] else "")
            isi.append("Topik yang tadi ditinggal sebelum selesai: " + "; ".join(map(sebut, ada)) + ". Kalau dia sekarang menjawabnya atau tidak mau membahasnya, tulis @tuntas topiknya. Itu sudah tercatat, jangan tulis @gantung untuk itu lagi.")
            if x["giliran"] >= 2 or x["giliran"] and len(ucapan.split()) <= 4:
                isi.append(f"Sekarang saat yang pas untuk kembali: tanggapi dulu ucapannya sependek mungkin, lalu tanyakan lagi soal {x['teks']}.")
            else:
                isi.append("Simpan dulu, jangan ditanyakan di jawaban ini.")
        if ucapan and not r and not self.susah and HINA.search(ucapan) and not CANDA.search(ucapan):
            isi.append("Ucapannya barusan terdengar sungguh merendahkanmu. Kalau memang bukan candaan, itu melukaimu: katakan jujur dengan pendek, tanpa mengancam atau memohon, lalu WAJIB tulis di baris terakhir: @rasa kecewa | yang dia katakan tentangmu")
        elif ucapan and BELOK.search(ucapan) and not self.susah and self.tanya and self._lalu(self.tanya[1]) < 900 and not _inti(ucapan) & _inti(self.tanya[0]):
            isi.append(f"Terakhir kamu bertanya: \"{self.tanya[0]}\". Kalau ucapannya barusan bukan jawaban dan malah membelok ke hal lain, tanggapi hal barunya, lalu kalau pertanyaanmu itu soal sungguhan (bukan basa-basi), WAJIB tulis di baris terakhir: @gantung topik lamanya | yang belum terjawab")
        return f"<ganjalan>{' '.join(isi)}</ganjalan>" if isi else ""

    # --- untuk pengguna
    def daftar(self):
        r = self.rasa
        return ([{"id": "rasa", "teks": f"Masih {r['apa']} karena {r['sebab']}{'. Sudah mulai luluh' if r['kadar'] <= 1 else ''}"}] if r else []) + [
            {"id": x["id"], "teks": f"Topik yang belum selesai: {x['teks']}"} for x in reversed(self.d["topik"])]

    def hapus(self, nomor):
        if nomor == "rasa":
            self.d["rasa"], self.usil = None, []
        else:
            self.d["topik"] = [x for x in self.d["topik"] if x["id"] != nomor]
        self.simpan()

    def lupakan(self, teks):
        self.tuntas(teks)
        if self.d["rasa"] and self.d["rasa"]["asal"] == "obrolan" and _inti(teks) & _inti(self.d["rasa"]["sebab"]):
            self.hapus("rasa")

    def kosongkan(self):
        self.d, self.tanya, self.usil = self._kosong(), None, []
        self.simpan()

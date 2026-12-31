"""Server lokal Tsumii. Hanya mendengarkan di 127.0.0.1."""
import asyncio
import base64
import json
import os
import random
import re
import socket
import subprocess
import sys
import time
from datetime import datetime

from aiohttp import WSMsgType, web

from . import awal, diari, harian, lagu, pantau, permainan
from .akrab import RAMAH, TAHAP, Akrab
from .batin import RASA, Batin, Perenung, baca_wikipedia
from .belajar import KURIKULUM, Belajar, Pelajar
from .benang import Benang
from .bangunan import KATALOG, TEMPAT, Bangunan, Perancang, Salah
from .proyek import CONTOH, Proyek
from .sembunyi import BARANG, Sembunyi
from .dunia import BERBENDA, KEJADIAN, MASUK, SUARA, Dunia, pilih_gerak
from .ganjalan import Ganjalan
from .gambaran import CARA_CORET, Gambaran, baca_coretan
from .kenangan import Kenangan
from .sahabat import Pemikir, Sahabat
from .ingatan import HARI, MINTA_DIINGATKAN, Ingatan, tanpa_perintah, usulan
from .mesin import ikat_umur
from .niat import Niat
from .otak import AKAR, JEPANG, Otak, OtakGagal, baris_jadi, bingkai_layar, pembuka, urai
from .kabar import Kabar
from .kendali import Kendali, volume
from .laptop import Laptop
from .suara import DIAM, SERUAN, Suara, baca_env, kalimat_jadi

PORT = int(os.environ.get("SAGA_PORT", 8765))
ASAL_SAH = {f"http://127.0.0.1:{PORT}", f"http://localhost:{PORT}"}
# Tanpa batas ini numpy memesan sekitar 600 MB untuk puluhan utas yang tidak terpakai, di tiap proses.
HEMAT = {"OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "4"}
DISENTUH = {"elus": "mengelus kepalamu", "goda": "mencolek-colek kamu bertubi-tubi", "pusing": "melemparmu sampai pusing",
            "jatuh": "menggeser atau menutup jendela yang sedang kamu duduki sampai kamu jatuh",
            "tolak": "mengelus kepalamu padahal kamu masih sebal", "intip": "memergokimu sedang mengintip dari tempat sembunyi"}
KEJADIAN_LAPTOP = {"tipis": "baterai laptopnya tinggal sedikit", "kritis": "baterai laptopnya hampir habis", "cabut": "chargernya dicabut", "colok": "chargernya dipasang",
                   "putus": "internetnya putus", "sambung": "internetnya tersambung lagi", "unduhan": "ada unduhan yang selesai", "usb": "dia mencolok USB"}
BANGUN = "(baru saja membangunkanmu)"
SUASANA = {"senang": "sedang senang karena diperlakukan baik; masih gengsi, tapi lebih lunak", "sebal": "masih sebal karena terus diganggu; jawab lebih ketus, dan luluh kalau dia minta maaf"}
SEBUT_JEPANG = " Di bagian Jepangnya, kegiatan dan angkanya juga dalam bahasa Jepang, misalnya: プログラミング三時間十分."
INANG_SAH = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}


def baca_setelan():
    s = json.loads((AKAR / "setelan.contoh.json").read_text("utf-8"))
    milik = AKAR / "setelan.json"
    if milik.exists():
        s.update(json.loads(milik.read_text("utf-8-sig")))
    return s
# Barang pengguna di dunianya: memergoki, melarang, dan meminta balik.
CEGAH = re.compile(r"\b(?:jangan|stop|berhenti|he+i+|we+i+|wo+i+|o+i+|he+h+|eh+|tsumi+|lepas\w*|balikin|ngapain|ketahuan|hayo+)\b", re.I)
LARANG = re.compile(r"\bjangan\b.{0,40}\b(?:di)?(?:hapus|hilang|ilang|pindah|usil|jahil|ganggu|usik)\w*|\bberhenti\s+(?:jahil|usil)\w*", re.I)
BALIKIN = re.compile(r"\b(?:di)?(?:balik(?:in|kan)|kembali(?:in|kan)|pulih(?:in|kan)|munculin lagi)\b", re.I)


class Tsumii:
    def __init__(self, setelan):
        self.s = setelan
        self.buku = Ingatan(AKAR / os.environ.get("SAGA_INGATAN", ".ingatan.json"))
        self.harian = harian.Harian(AKAR / os.environ.get("SAGA_HARIAN", ".harian.json"))
        self.akrab = Akrab(AKAR / os.environ.get("SAGA_AKRAB", ".akrab.json"), kenal=bool(self.buku.d["obrolan"]))
        self.kenangan = Kenangan(AKAR / os.environ.get("SAGA_KENANGAN", ".kenangan.json"), self.buku)
        self.batin = Batin(AKAR / os.environ.get("SAGA_BATIN", ".batin.json"), kenangan=self.kenangan) if setelan["batin"] else None
        self.belajar = Belajar(AKAR / os.environ.get("SAGA_BELAJAR", ".belajar.json"))
        self.sahabat = Sahabat(AKAR / os.environ.get("SAGA_SAHABAT", ".sahabat.json"), self.kenangan, self.akrab)
        self.memikirkan = None  # tugas memikirkan temannya, di latar
        self.ganjalan = Ganjalan(AKAR / os.environ.get("SAGA_GANJALAN", ".ganjalan.json"))     # yang belum diselesaikan: ngambek, sedih, topik yang ditinggal
        self.gambaran = Gambaran(AKAR / os.environ.get("SAGA_GAMBARKU", ".gambarku.json"))      # gambar buatan pengguna di dunianya
        self.kata_terakhir, self.mentah_terakhir, self.salah_bahasa = "", "", False
        if self.batin:
            self.batin.sahabat, self.batin.ganjalan = self.sahabat, self.ganjalan
        self.sesi_belajar = None
        self.pagi = None        # tugas menggeliat sesudah tidur malam
        self.merenung = None    # tugas merenung di latar
        self.otak = Otak(setelan["model"], setelan["nama_pengguna"], setelan["nama_karakter"],
                         setelan["bahasa_suara"], self.buku, self.jati_diri, self.akrab.contoh)
        self.diari = diari.Diari(AKAR / os.environ.get("SAGA_DIARI", ".diari.json"), self.harian, self.buku)
        self.menulis = None     # tugas menulis buku harian
        self.fokus = None
        self.niat = Niat(self.buku)
        self.benang = Benang()  # yang baru saja dibicarakan, supaya jawaban pendek tidak dibaca lepas
        self.dinyanyikan = []   # judul, yang terbaru di depan
        self.mau_nyanyi = None  # judul yang diminta dalam obrolan yang sedang berjalan
        self.baru_nyanyi = ""
        self.suara = Suara(setelan)
        self.suara.saat_siap = self.suara_kembali
        self.tanpa_suara = self.volume_dicek = False    # ada kalimat yang tampil tanpa suara; volume laptopnya sudah diperiksa
        self.pengamat = pantau.Pengamat(setelan["jeda_komentar_detik"], inisiatif=setelan["jeda_inisiatif_detik"])
        self.pengamat.kenangan, self.pengamat.lelucon = self.diari.kenangan, self.akrab.lelucon
        if self.batin:
            self.pengamat.pikiran, self.pengamat.selang, self.pengamat.kehendak = self.batin.pikiran, self.batin.selang, self.batin.pilihan
        self.laptop = Laptop() if setelan["peka_laptop"] else None
        self.kabar = Kabar(AKAR / os.environ.get("SAGA_KABAR", ".kabar.json"), setelan["kota"]) if setelan["kabar"] else None
        self.menyegarkan, self.mau_kota = None, ""
        self.kendali = Kendali() if setelan["kendali"] else None
        self.ucapan_lalu, self.saat_ucapan = "", -1e9
        self.ucapan, self.usul = "", []     # kata-kata pengguna sendiri, dan usulan Claude untuk laptopnya
        self.tertunda = []      # (kejadian laptop, kedaluwarsanya) yang menunggu dia selesai bicara
        self.kabar_lewat = []   # yang terjadi tanpa Claude, untuk diceritakan pada obrolan berikutnya
        self.suit = self.suit_habis = None
        self.klien = set()
        self.memantau = True
        self.aktivitas = None
        self.didengar = False   # pengguna sedang bicara ke mik
        self.tugas = None
        self.nomor = 0
        self.gumam_lalu = None
        self.badan = self.job = None    # proses badan di pojok layar
        self.subtitel = None    # proses subtitle melayang
        self.telinga = self.job_telinga = None  # proses pendengar mik
        self.mode_telinga = "mati"              # mati, panggil (menunggu namanya disebut), atau bebas
        self.disela = False     # ucapan terakhirnya dipotong lewat mik
        self.sentuhan = []      # yang terjadi pada badannya sejak obrolan terakhir
        self.seruan_lalu, self.seruan_pada, self.suasana = None, -1e9, None
        self.bangunan = Bangunan(AKAR / os.environ.get("SAGA_BANGUNAN", ".bangunan.json"))      # yang dia bangun sendiri di sana
        self.merancang = None
        self.sembunyi = Sembunyi(AKAR / os.environ.get("SAGA_SEMBUNYI", ".sembunyi.json"))      # barangnya yang disembunyikan penggunanya
        self.proyek = Proyek(AKAR / os.environ.get("SAGA_PROYEK", ".proyek.json"))        # yang sedang mereka bangun berdua
        self.balas_pada, self.balas_habis, self.balas_apa, self.bercerita = None, 0., "", None
        self.ulah = None                # barang penggunanya yang sedang dia hapus atau pindahkan
        self.dunia = Dunia(bangunan=self.bangunan, gambaran=self.gambaran, sembunyi=self.sembunyi, proyek=self.proyek)    # tempat tinggal 3D-nya; selama terbuka, dia ada di sana dan bukan di desktop

    def jati_diri(self):
        """Hubungan kalian dan kehidupannya sendiri, dibaca lagi tiap sesi Claude yang baru."""
        return "\n".join(filter(None, (self.akrab.untuk_otak(), self.kenangan.untuk_otak(), self.sahabat.untuk_otak(), self.belajar.untuk_otak(), self.batin and self.batin.untuk_otak(), not self.dunia.buka and self.sembunyi.ingatan(), not self.dunia.buka and self.proyek.untuk_otak(), not self.dunia.buka and self.bangunan.untuk_otak())))

    async def siarkan(self, data):
        # Dia hanya ada di satu tempat: selama dunianya terbuka, ucapan dan gerakannya terjadi di sana.
        for ws in [self.dunia.ws] if self.dunia.buka and data["jenis"] in SUARA else list(self.klien):
            try:
                await ws.send_json(data)
            except (ConnectionError, RuntimeError):
                self.klien.discard(ws)

    async def munculkan_badan(self):
        self.badan = await asyncio.create_subprocess_exec(
            sys.executable, "-m", "saga.pojok", cwd=AKAR, env={**os.environ, **HEMAT, "SAGA_PORT": str(PORT),
                                                             "SAGA_PINTASAN": self.s["pintasan_mik"]},
            creationflags=0x08000000)
        self.job = ikat_umur(self.badan.pid)

    async def pasang_telinga(self, mode):
        """Mik hanya menyala atas permintaan pengguna, dan prosesnya benar-benar berakhir saat dimatikan."""
        hidup = self.telinga and self.telinga.returncode is None
        nyala, self.mode_telinga = mode != "mati", mode
        if nyala and hidup:
            await self.suruh_telinga(mode=mode)
            await self.siarkan({"jenis": "telinga", "keadaan": "siap", "mode": mode})
        elif nyala:
            self.telinga = await asyncio.create_subprocess_exec(
                sys.executable, "-m", "saga.telinga", self.s["model_telinga"], self.s["nama_karakter"], mode,
                *([] if self.s["bisa_disela"] else ["patuh"]), cwd=AKAR,
                stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL,
                env={**os.environ, **HEMAT, "HF_HUB_DISABLE_TELEMETRY": "1"}, creationflags=0x08000000)
            self.job_telinga = ikat_umur(self.telinga.pid)
            await self.siarkan({"jenis": "telinga", "keadaan": "menyiapkan", "mode": mode})
            self.simak = asyncio.create_task(self._simak(self.telinga))
        elif hidup:
            self.telinga.stdin.close()
            self.telinga.terminate()

    async def _simak(self, proses):
        async for baris in proses.stdout:
            try:
                d = json.loads(baris)
            except ValueError:
                continue
            if "teks" in d:
                sela, self.disela = "menyela ucapanmu, " if self.disela else "", False
                if d.get("dipanggil"):
                    await self.siarkan({"jenis": "telinga", "keadaan": "dipanggil", "mode": self.mode_telinga})
                    if d.get("cuma") and self.mode_telinga == "panggil":
                        await self.potong()
                        await self.seru("panggil")
                        continue
                await self.siarkan({"jenis": "terdengar", "teks": d["teks"]})
                await self.tanggapi(d["teks"], f"Dia berkata ({sela}lewat mik, bisa salah dengar): {d['teks'][:1000]}"
                                  + (f"\n(Tebakan lain pengenal suaranya: {' / '.join(d['lain'])[:600]})" if d.get("lain") else ""), d.get("lain") or ())
            elif "sela" in d:
                self.disela = True
                await self.potong()
            elif "senyap" in d:
                await self.siarkan({"jenis": "telinga", "keadaan": "senyap"})
            elif "bicara" in d:
                self.didengar = d["bicara"]
                if d["bicara"]:
                    self.suara.siapkan()
                await self.siarkan({"jenis": "telinga", "keadaan": "bicara" if d["bicara"] else "siap", "mode": self.mode_telinga})
            elif "siap" in d or "unduh" in d:
                await self.siarkan({"jenis": "telinga", "keadaan": "siap" if "siap" in d else "mengunduh", "mb": d.get("unduh"), "mode": self.mode_telinga})
            elif "galat" in d:
                print(f"[telinga] {d['galat']}")
                await self.siarkan({"jenis": "telinga", "keadaan": "galat"})
        self.didengar = False
        if proses is self.telinga:
            self.mode_telinga = "mati"
            await self.siarkan({"jenis": "telinga", "keadaan": "mati", "mode": "mati"})

    async def suruh_telinga(self, **perintah):
        if self.telinga and self.telinga.returncode is None:
            try:
                self.telinga.stdin.write(json.dumps(perintah).encode() + b"\n")
                await self.telinga.stdin.drain()
            except (ConnectionError, OSError, RuntimeError):
                pass                # baru saja dimatikan

    async def tanggapi(self, teks, pesan, lain=(), foto=None):
        """Ucapan atau ketikan pengguna. Suit dan bola dijalankan program; sisanya untuk Claude. foto: yang sedang dia gambar di dunianya."""
        mengganjal = self.ganjalan.merajuk, self.ganjalan.murung
        self.ganjalan.ucapan(teks)
        await self.kabari_rasa(mengganjal)
        if pisah := self.akrab.dari_ucapan(teks):
            self.kabar_lewat.append(f"(Kalian baru bertemu lagi sesudah {pisah} hari. Akui dengan gengsi bahwa kamu sadar, tanpa membuatnya merasa bersalah.)")
        self.sahabat.ada_obrolan()
        if self.batin:
            self.batin.ada_obrolan()
            self.batin.alami("diajak bicara")
            self.batin.disambut()
            if RAMAH.search(teks):
                self.batin.terasa("senang", "dia baru saja bersikap manis kepadamu")
        self.ucapan_lalu = self.ucapan if time.monotonic() - self.saat_ucapan < 90 else ""
        self.ucapan, self.saat_ucapan = teks, time.monotonic()
        if not self.dunia.buka and len(teks) < 70 and MASUK.search(teks):
            return await self.buka_dunia()
        if self.kendali:
            asyncio.create_task(asyncio.to_thread(self.kendali.muat))
            if jawab := await asyncio.to_thread(self.kendali.jawaban, teks):
                return await self.kabarkan([jawab])
            if apa := await asyncio.to_thread(lambda: self.kendali.perintah(teks) or self.kendali.dari_tebakan(teks, lain)):
                hasil = [await asyncio.to_thread(self.kendali.jalankan, *x) for x in apa]
                print(f"[kendali] {teks[:80]!r} -> {hasil}")
                return await self.kabarkan(hasil)
            pesan += self.kendali.bekal(teks)
        if self.suit and (tangan := permainan.baca_tangan(teks)):
            return await self.adu_suit(tangan)
        if (apa := permainan.ajakan(teks)) in ("suit", "bola") and await self.mulai_main(apa):
            return
        barang = await self.soal_barangnya(teks)
        if not barang and (self.dunia.buka or self.proyek.kini):
            isi, berubah = self.proyek.ucapan(teks)
            barang = f"\n({isi})" if isi else ""
            if berubah:
                await self.kirim_proyek()
        pesan += barang
        self.mulai_bicara(pesan + self.akrab.isyarat(teks), dari_pengguna=True, lihat=not foto and pantau.minta_dilihat(teks), foto=foto)

    async def kabari_rasa(self, tadi):
        """Ngambeknya mulai, melunak, atau selesai: badannya langsung tahu."""
        if tadi == (self.ganjalan.merajuk, self.ganjalan.murung):
            return
        if self.batin and any(tadi) and not self.ganjalan.rasa:
            self.batin.terasa("senang", "kalian sudah baikan" if tadi[0] else "yang mengganjal sudah beres")
        await self.siarkan(self.status())

    async def kabarkan(self, hasil):
        """Yang barusan dikerjakan pada laptopnya: disebut dengan rekaman, tanpa menunggu Claude."""
        await self.potong()
        self.buku.ditanggapi()
        self.pengamat.catat_dijawab()
        await self.suruh_telinga(obrolan=True)
        gagal = next((k for k, _ in hasil if k in ("kendali_gagal", "belum_tutup")), "")
        kunci = gagal or next((k for k, _ in hasil if k == "yakin"), "") or (hasil[0][0] if len({k for k, _ in hasil}) == 1 else "atur")
        apa = ", ".join(n for k, n in hasil if n and (k == kunci or not gagal and kunci == "atur"))
        akhir = {"kendali_gagal": "gagal menemukannya", "belum_tutup": "sudah mencoba, tapi jendelanya masih terbuka"}.get(gagal, "sudah mengerjakannya")
        self.buku.obrolan(f"Kejadian: dia menyuruhmu \"{self.ucapan[:100]}\", dan programnya {akhir}.")
        self.kabar_lewat = [*self.kabar_lewat, f"(Barusan dia menyuruhmu \"{self.ucapan[:100]}\". Programnya {akhir}.)"][-4:]
        if not gagal:
            self.ucapan = ""
        await self.seru(kunci, f"{apa}. " if apa else "")

    async def turuti_kendali(self):
        """Usulan Claude yang lolos pemeriksaan. Kalimatnya sudah diucapkan Claude, jadi yang dikabarkan hanya yang gagal atau perlu dijawab."""
        usul, self.usul, ucapan = self.usul, [], self.ucapan
        hasil = [await asyncio.to_thread(self.kendali.usul, *x, ucapan, self.ucapan_lalu) for x in usul[:4]] if self.kendali else []
        print(f"[kendali] {usul} -> {hasil}") if usul else None
        if any(h and h[0] in ("buka", "tutup") for h in hasil):
            self.ucapan = ""        # permintaannya selesai, jangan dianggap masih berlaku di kalimat berikutnya
        kata = {"kendali_gagal": "{}: nggak ketemu", "belum_tutup": "{}: masih terbuka", "yakin": "{}. Yakin? Simpan dulu kerjaanmu, lalu bilang iya"}
        kabar = [kata[h[0]].format(h[1]) for h in hasil if h and h[0] in kata]
        # Claude sudah telanjur bilang "kubukain", jadi yang ditolak harus diakui.
        if not pantau.JANGAN.search(ucapan):
            kabar += [f"{i}: belum kujalankan. Kalau mau, bilang \"{t} {i}\"" for (t, i), h in zip(usul, hasil) if h is None and t in ("buka", "tutup")]
        return ". ".join(kabar)

    async def mulai_main(self, apa):
        """True bila permainannya dimulai."""
        if apa == "bola_selesai":
            if not self.didengar and (not self.tugas or self.tugas.done()):
                await self.seru(apa)
            return True
        if apa == "tebak":
            self.akrab.catat("main")
            await self.suruh_telinga(obrolan=True)
            self.mulai_bicara("Dia berkata: Main tebak-tebakan yuk! Kamu yang kasih teka-tekinya. (Pilih satu benda, hewan, atau makanan yang belum pernah kamu pakai, "
                              "beri dua petunjuk yang masuk akal dalam dua baris, jangan sebut jawabannya. Bukan plesetan kata. Sesudah itu nilai tebakannya dengan jujur.)", dari_pengguna=True)
            return True
        if apa not in ("suit", "bola") or not (self.badan and self.badan.returncode is None):
            return False
        await self.potong()
        self.buku.ditanggapi()
        self.pengamat.catat_dijawab()
        if apa == "suit":
            await self.buka_suit()
        else:
            self.akrab.catat("main")
            self.kabar_lewat.append("(Barusan kalian main lempar bola di layar.)")
            await self.siarkan({"jenis": "main", "apa": "bola"})
        await self.suruh_telinga(obrolan=True)
        await self.seru(apa)
        return True

    async def buka_suit(self, buka=True):
        self.suit, self.suit_habis = permainan.Suit() if buka else None, time.monotonic() + permainan.Suit.SABAR
        await self.siarkan({"jenis": "suit", "buka": buka})

    async def adu_suit(self, kamu):
        if not self.suit or kamu not in permainan.TANGAN:
            return
        aku, hasil = self.suit.tangan, self.suit.adu(kamu)
        self.buku.d["suit"] = skor = permainan.catat_skor(self.buku.d.get("suit"), hasil)
        self.akrab.catat("main")
        self.buku.obrolan(f"Kejadian: kalian main suit. Dia {kamu}, kamu {aku}.")
        self.kabar_lewat = [k for k in self.kabar_lewat if "suit" not in k] + [
            f"(Barusan kalian main suit; ronde terakhir dia {kamu}, kamu {aku}. Skor sejauh ini: dia menang {skor[0]}, kamu menang {skor[1]}, seri {skor[2]}.)"]
        self.pengamat.catat_dijawab()
        if self.batin:
            self.batin.alami("bermain")
            self.batin.catat_jejak("main suit denganmu")
        await self.potong()
        await self.siarkan({"jenis": "tangan", "aku": aku, "kamu": kamu, "hasil": hasil, "skor": skor})
        await self.seru(f"suit_{hasil}", f"{aku.capitalize()} lawan {kamu}. ")
        await self.buka_suit()          # ronde berikutnya; ditutup sendiri kalau kamu tidak memilih lagi

    async def periksa_laptop(self):
        """Baterai, charger, internet, unduhan: dijawab dengan rekaman, tanpa Claude."""
        kini = time.monotonic()
        self.tertunda += [(k, kini + 45) for k in self.laptop.periksa()]
        self.tertunda = [q for q in self.tertunda if q[1] > kini]
        if not self.tertunda or self.didengar or self.suit or self.tugas and not self.tugas.done() or kini - self.seruan_pada < 6:
            return
        apa = self.tertunda.pop(0)[0]
        if apa != "kritis" and (pantau.lama_diam() > 300 or self.fokus):
            return
        self.seruan_pada = kini
        self.kabar_lewat = [*self.kabar_lewat, f"(Tadi pukul {datetime.now():%H.%M}: {KEJADIAN_LAPTOP[apa]}.)"][-4:]
        await self.seru(apa)

    async def tulis_diari(self, tanggal):
        """Proses Claude tersendiri, supaya tidak ikut masuk ke obrolan dan tidak membuatmu menunggu."""
        otak = Otak(self.s["model"], self.s["nama_pengguna"], self.s["nama_karakter"], self.s["bahasa_suara"], hubungan=self.akrab.untuk_otak, contoh=self.akrab.contoh)
        otak.disegarkan = float("inf")          # sekali pakai: jangan menyiapkan sesi berikutnya
        try:
            teks = []
            await otak.pikir(self.diari.bahan(tanggal), teks.append)
            hasil = tanpa_perintah(teks[-1]) if teks else ""
            baris = [(j, i) for _, j, i in baris_jadi(hasil, True)[0]] if self.s["bahasa_suara"] == "ja" else [("", urai(hasil)[1])]
            print(f"[diari] {tanggal}: {'ditulis' if self.diari.tulis(tanggal, baris) else 'kosong'}")
        except OtakGagal as e:
            self.diari.gagal += 1
            print(f"[diari] {e}")
        finally:
            await otak.tutup()

    async def renungkan(self):
        """Dia memikirkan hidupnya sendiri, di proses Claude tersendiri; tidak ada yang diucapkan."""
        otak = Perenung(self.s["model"], karakter=self.s["nama_karakter"])
        otak.bisa_membaca = bool(self.s["kontak_wikipedia"])
        otak.disegarkan = float("inf")
        try:
            teks = []
            await otak.pikir(self.batin.bahan(self.buku, self.harian.untuk_otak(), TAHAP[self.akrab.tahap][0]), teks.append)
            print(f"[batin] {'merenung' if self.batin.cerna(teks[-1] if teks else '') else 'renungannya tidak terbaca'}, sekarang {self.batin.rasa}")
        except OtakGagal as e:
            self.batin.gagal += 1
            print(f"[batin] {e}")
        finally:
            await otak.tutup()
        await self.jelajahi()

    async def jelajahi(self):
        """Dia penasaran akan sesuatu: bacakan artikelnya sungguhan. Kalau gagal, dia tidak pernah merasa sudah membacanya."""
        b = self.batin
        topik = b.topik(self.s["nama_pengguna"], self.s["kota"], *(c["teks"] for c in self.buku.d["catatan"]), *(x[12:] for x in self.buku.d["obrolan"] if "Dia berkata" in x))
        if not topik or not self.s["kontak_wikipedia"]:
            return
        try:
            hasil = await baca_wikipedia(topik, self.s["kontak_wikipedia"])
            print(f"[batin] {'membaca' if hasil and b.temukan(topik, *hasil) else 'tidak menemukan'}: {topik}")
        except Exception as e:          # internet putus, atau jawabannya aneh
            print(f"[batin] gagal membaca {topik}: {type(e).__name__}")

    async def pikirkan_dia(self):
        """Sesudah obrolan reda: apa yang sebenarnya sedang dia jalani, dan apa yang mau dilakukan untuknya."""
        self.sahabat.mulai()
        try:
            n = self.sahabat.cerna(await self.tanya_sekali(self.sahabat.bahan(self.buku), Pemikir))
            print(f"[sahabat] memikirkan dia: {n} catatan, rasa {self.sahabat.tahap}")
        except OtakGagal as e:
            self.sahabat.gagal += 1
            print(f"[sahabat] {e}")

    async def tanya_sekali(self, pesan, jenis=Pelajar):
        """Sesi Claude yang benar-benar baru, tanpa ingatan apa pun."""
        otak = jenis(self.s["model"], karakter=self.s["nama_karakter"])
        otak.disegarkan = float("inf")
        try:
            teks = []
            await otak.pikir(pesan, teks.append)
            return teks[-1] if teks else ""
        finally:
            await otak.tutup()

    async def belajar_sebentar(self, kunci):
        """Satu topik: baca sumbernya, susun, diuji. Di layar dia terlihat membaca."""
        nama = KURIKULUM[kunci].nama
        if self.batin and not self.batin.terlelap:
            self.batin.rencanakan("buku", 8)
        try:
            hasil = await self.belajar.pelajari(kunci, self.tanya_sekali, self.s["kontak_wikipedia"])
        except OtakGagal as e:
            self.belajar.galat += 1
            hasil = str(e)
        print(f"[belajar] {nama}: {hasil}")
        if self.batin and hasil in ("lulus", "belum paham"):
            self.batin.catat_jejak(f"belajar tentang {nama}{'' if hasil == 'lulus' else ', tapi belum paham betul'}")

    async def berkehendak(self, alasan):
        """Dia diberi tahu situasinya, lalu memutuskan sendiri: bicara, bertindak, atau diam, dan kapan memikirkannya lagi."""
        kategori = self.aktivitas.kategori if self.aktivitas else "lainnya"
        teks = await self.bicara(f"<kejadian>{alasan}{self.benang.untuk_sendiri()}</kejadian>")
        if teks is None:
            return
        ucapan = " ".join(i for _, _, i in baris_jadi(tanpa_perintah(teks), True)[0])
        apa, nanti = self.batin.putuskan(usulan(teks), ucapan, kategori)
        if not ucapan:
            self.pengamat.tak_dijawab = max(0, self.pengamat.tak_dijawab - 1)       # yang tidak diucapkan tidak bisa diabaikan
        elif self.pengamat.tak_dijawab > 1:
            self.batin.alami("tidak ditanggapi")
        self.pengamat.tunda(nanti)
        print(f"[kehendak] {'bicara' if ucapan else 'diam'}{f', {apa}' if apa else ''}, lagi {nanti // 60} menit")
        if apa == "nyanyi":
            await self.nyanyi()
        elif apa:
            await self.siarkan({"jenis": "lakukan", "apa": apa, "lama": self.batin.d["rencana"]["sisa"] * 60 if self.batin.ingin() == apa and self.batin.d["rencana"] else 0})

    async def potong(self):
        if self.tugas and not self.tugas.done():
            self.tugas.cancel()
        await self.siarkan({"jenis": "diam"})

    async def tampilkan_subtitel(self, teks):
        if self.badan and self.badan.returncode is None:
            return                  # badan di pojok punya balon ucapannya sendiri
        if self.subtitel is None or self.subtitel.returncode is not None:
            if not teks:
                return
            self.subtitel = await asyncio.create_subprocess_exec(
                sys.executable, "-m", "saga.subtitel", stdin=asyncio.subprocess.PIPE, cwd=AKAR,
                creationflags=0x08000000 if os.name == "nt" else 0)
        try:
            self.subtitel.stdin.write(json.dumps({"teks": teks}).encode() + b"\n")
            await self.subtitel.stdin.drain()
        except (ConnectionError, OSError):
            self.subtitel = None

    async def buka_dunia(self):
        buka_halaman("dunia.html", "--autoplay-policy=no-user-gesture-required", "--window-size=1200,800")

    async def di_dunia(self, ws, terbuka):
        """Halaman dunianya terlihat atau tidak. Saat tertutup, dia kembali ke desktop."""
        if terbuka and not self.dunia.buka:
            await self.siarkan({"jenis": "diam"})                   # yang sedang diucapkan di desktop dihentikan
        if not (self.dunia.masuk(ws) if terbuka else self.dunia.keluar(ws)):
            return
        await self.siarkan(self.status())
        if terbuka:
            await self.kirim_bangunan()
            if self.gambaran.d["foto"]:
                await ws.send_json(self.gambaran.untuk_dunia())
            await ws.send_json(self.sembunyi.untuk_dunia())
            await self.kirim_proyek()
            sindir, proyek = self.sembunyi.singgung(), self.proyek.singgung()
            if self.alami("masuk", tambah=sindir or proyek):            # satu hal saja sekali datang
                (self.sembunyi if sindir else self.proyek).tersinggung()
        else:
            self.gambaran.mulai(False)

    async def kirim_bangunan(self):
        if self.dunia.buka:
            await self.dunia.ws.send_json({"jenis": "bangunan", "benda": self.bangunan.d["benda"], "katalog": list(KATALOG), "kembali": (self.bangunan.dibuang or {}).get("nama"),
                                          "disita": [{"id": b["id"], "nama": b["nama"]} for b in self.bangunan.d["disita"][-3:]]})

    # --- barangnya yang disembunyikan penggunanya
    async def kirim_barang(self, **lain):
        if self.dunia.buka:
            await self.dunia.ws.send_json(self.sembunyi.untuk_dunia(**lain))

    def ceritakan(self, apa, **lain):
        """Kejadian yang sayang kalau terlewat hanya karena dia sedang bicara: ditunggu sebentar."""
        async def tunggu():
            for _ in range(30):
                if self.alami(apa, **lain):
                    return
                await asyncio.sleep(.5)
        if self.bercerita and not self.bercerita.done():
            self.bercerita.cancel()
        self.bercerita = asyncio.create_task(tunggu())

    async def soal_barangku(self, d):
        """Kabar dari halamannya: barangnya disembunyikan atau dikembalikan, atau pencariannya sampai di satu tahap."""
        s, aksi = self.sembunyi, d.get("aksi")
        if aksi == "sembunyi":
            s.taruh(d)
            return await self.kirim_barang()
        if aksi == "ketangkap" and d.get("apa") in BARANG and not s.hilang:
            return self.ceritakan("ketangkap", barang=BARANG[d["apa"]][0])
        if not s.hilang:
            return
        barang = BARANG[s.hilang["apa"]][0]
        if aksi == "kembali":
            r = s.selesai("dia")
            await self.kirim_barang(kembali=True)
            if r["tahu"]:
                self.ceritakan("dikembalikan", barang=barang)
        elif aksi == "hilang" and s.sadar():
            if self.batin:
                self.batin.catat_jejak(f"kehilangan {barang} dan mencarinya ke mana-mana")
            self.ceritakan("hilang", barang=barang)
        elif aksi == "curiga" and s.menuduh():
            if s.hilang["jawab"] != "mengaku":
                self.ceritakan("curiga", barang=barang)
        elif aksi == "kosong" and (tempat := s.kosong()):
            self.ceritakan("tertipu", barang=barang, tempat=tempat)
        elif aksi == "ketemu" and s.mencari:
            r = s.selesai("tsumii")
            await self.kirim_barang()
            tempat = s.dekat(r["x"], r["z"])
            if membalas := s.ingin_membalas() and bool(self.bangunan.balas()):
                kini = time.monotonic()
                self.balas_pada, self.balas_habis, self.balas_apa = kini + random.uniform(35, 100), kini + 900, barang
            if self.batin:
                self.batin.alami("bermain")
                self.batin.catat_jejak(f"menemukan {barang} di dekat {tempat}, sesudah dia menyembunyikannya")
            bagaimana = "Petunjuk dia kali ini benar." if r["petunjuk"] else {"mengaku": "Dia sudah mengaku pelakunya.", "mengelak": "Padahal tadi dia bilang tidak tahu apa-apa."}.get(r["jawab"], "")
            self.ceritakan("ketemu", barang=barang, tempat=tempat, bagaimana=bagaimana, balas=" Diam-diam kamu merencanakan balasan kecil; isyaratkan saja, jangan sebut apa." if membalas else "")

    # --- proyek berdua
    async def kirim_proyek(self):
        if self.dunia.buka:
            await self.dunia.ws.send_json(self.proyek.untuk_dunia())

    def _isi_proyek(self, p, bagian):
        return {"proyek": p["nama"], "milikku": ", ".join(a for s, a in bagian if s == "tsumii"), "miliknya": ", ".join(a for s, a in bagian if s == "kamu")}

    async def soal_proyek(self, d):
        """Dari halamannya: memilih proyek, menyudahinya, atau letak lingkaran kapurnya."""
        p, aksi = self.proyek, d.get("aksi")
        if aksi == "mulai" and p.contoh(d.get("apa")):
            self.ceritakan("proyek_mulai", **self._isi_proyek(p.kini, [(b["siapa"], b["apa"]) for b in p.kini["bagian"]]))
        elif aksi == "letak" and not p.letak(d) or aksi == "sudahi" and p.kini and not p.batal():
            return
        await self.kirim_proyek()

    async def maju_proyek(self, benda, bagian):
        """Satu bagian selesai. Kembalikan True kalau seluruhnya selesai (dan sudah diceritakan)."""
        benda["proyek"] = self.proyek.kini["id"]
        self.bangunan.simpan()
        jadi = self.proyek.tamat()
        await self.kirim_proyek()
        if jadi:
            if self.batin:
                self.batin.catat_jejak(f"menyelesaikan {jadi['nama']} berdua dengannya")
                self.batin.terasa("senang", f"{jadi['nama']} yang kalian bangun berdua sudah jadi")
            self.ceritakan("proyek_jadi", lama=self.proyek.lama(jadi), **self._isi_proyek(jadi, jadi["bagian"]))
        return bool(jadi)

    def mengajak(self):
        """Sesekali, alih-alih menggumam sendiri, dia mengajak membangun sesuatu berdua."""
        kunci = self.proyek.mau_mengajak(self.akrab.tahap) if self.batin and self.batin.d["mandiri"] and not (self.ganjalan.merajuk or self.ganjalan.murung or self.ganjalan.sedang_berat) else ""
        if not kunci or random.random() > .3:
            return False
        nama, a, b = CONTOH[kunci]
        if self.alami("mengajak", proyek=nama, milikku=", ".join(a), miliknya=", ".join(b)):
            self.proyek.mengajak(kunci)
            return True
        return False

    async def periksa_balas(self):
        """Waktunya membalas? Hanya kalau dia melihat, tidak sedang susah, dan kalian tidak sedang bicara."""
        if self.balas_pada is None or time.monotonic() < self.balas_pada:
            return
        g, self.balas_pada = self.ganjalan, time.monotonic() + 10
        if time.monotonic() > self.balas_habis or self.batin and not self.batin.d["mandiri"]:
            self.balas_pada = None
        elif not (self.ulah or not self.dunia.buka or self.dunia.tidur or self.didengar or self.gambaran.menggambar or self.sembunyi.hilang or g.merajuk == 2 or g.murung or g.sedang_berat or pantau.lama_diam() > 120 or self.tugas and not self.tugas.done()):
            if x := self.bangunan.balas():
                self.balas_pada = None
                await self.berulah(*x, balas=True)

    async def periksa_usil(self):
        """Tiap menit di dunianya: mungkin tangannya gatal ingin mengusik barang penggunanya. Hanya kalau pemiliknya sedang ada untuk melihat, dan tidak sedang susah."""
        if self.ulah and time.monotonic() - self.ulah["pada"] < 90:
            return
        self.ulah = None
        g = self.ganjalan
        tenang = self.batin.d["mandiri"] and pantau.lama_diam() < 120 and self.balas_pada is None and not (self.sembunyi.mencari or self.didengar or self.gambaran.menggambar or g.merajuk == 2 or g.murung or g.sedang_berat or self.tugas and not self.tugas.done())
        if x := self.bangunan.usil(self.batin.d["diri"], tenang):
            await self.berulah(*x)

    async def berulah(self, benda, apa, dekat, diminta=False, balas=False):
        self.ulah = {"id": benda["id"], "apa": apa, "dekat": dekat, "pada": time.monotonic(), "diminta": diminta, "balas": balas}
        await self.dunia.ws.send_json({"jenis": "usil", "id": benda["id"], "apa": apa, "dekat": dekat})

    async def usai_usil(self, d):
        """Kabar dari halamannya: ulahnya selesai, dipergoki, atau tidak jadi."""
        u, b = self.ulah, self.bangunan
        if not u or u["id"] != d.get("id"):
            return
        self.ulah, benda, hasil = None, b.cari(u["id"]), d.get("hasil")
        if hasil == "selesai" and benda:
            jadi = b.sita(u["id"]) if u["apa"] == "hapus" else b.geser(d)
            await self.kirim_bangunan()
            if not jadi:
                return
            if self.batin:
                self.batin.alami("bermain")
                self.batin.catat_jejak(f"{'menghapus' if u['apa'] == 'hapus' else 'memindahkan'} {benda['nama']}{'nya, karena jahil' if u['apa'] == 'hapus' else ''}")
            if u["balas"]:
                self.ceritakan("membalas", barang=self.balas_apa, ulah=f"menghapus {benda['nama']} buatannya" if u["apa"] == "hapus" else f"memindahkan {benda['nama']} miliknya ke dekat {TEMPAT[b.dekat_apa(benda)]}")
            elif not u["diminta"]:
                self.alami("menghapus" if u["apa"] == "hapus" else "memindah", benda, tujuan=TEMPAT[b.dekat_apa(benda)])        # tempat yang dituju bisa saja penuh
        elif hasil == "kepergok" and benda:
            self.alami("kepergok", benda)
        elif u["balas"]:
            self.balas_pada = time.monotonic() + 20         # belum sempat: dicoba lagi sebentar lagi
        elif not u["diminta"]:
            b.urung()

    async def soal_barangnya(self, teks):
        """'balikin!' dan 'jangan dihapus' dijalankan program, supaya janjinya sungguh terjadi. Kembalikan catatan untuk Claude."""
        b, catatan = self.bangunan, []
        if self.dunia.buka and self.sembunyi.hilang:
            tahu = self.sembunyi.mencari
            isi, aksi = self.sembunyi.ucapan(teks, b.bernama)
            if aksi or self.sembunyi.mencari != tahu:
                await self.kirim_barang(**(aksi or {}))
            if isi:
                if self.bercerita:
                    self.bercerita.cancel()         # yang tadi mau dia katakan sudah basi
                return f"\n({isi})"
        if self.ulah and self.dunia.buka and (re.search(r"\b(?:jangan|stop|berhenti|batal|jadi)\b", teks, re.I) if self.ulah["diminta"] else CEGAH.search(teks)):
            nama = (b.cari(self.ulah["id"]) or {}).get("nama")
            self.ulah = None
            await self.dunia.ws.send_json({"jenis": "usil", "batal": True})
            if nama:
                catatan.append(f"Dia memergokimu mengusik {nama} buatannya, dan kamu berhenti. Bendanya utuh. Mengelaklah.")
        if self.dunia.buka and LARANG.search(teks) and any(x.get("oleh") for x in b.d["benda"]):
            nama = b.dilarang(teks)
            catatan.append(f"Kamu terpaksa setuju: {nama + ' sekarang dikunci dan tidak bisa kamu usik' if nama else 'kamu tidak akan mengusik barangnya selama tiga jam'}. Gengsi sedikit.")
        elif not catatan and BALIKIN.search(teks) and (nama := b.balikkan(teks)):
            await self.kirim_bangunan()
            catatan.append(f"Sudah kamu kembalikan ke tempat semula karena dia memintanya: {', '.join(nama)}. Akui dengan gengsi, tanpa minta syarat.")
        return f"\n({' '.join(catatan)})" if catatan else ""

    async def olah(self, d):
        """Kuasa pengguna atas dunianya: menggambar benda, menaruh yang jadi, mengubah, menghapus, dan mengembalikan."""
        b, aksi, benda, kejadian = self.bangunan, d.get("aksi"), None, ""
        if aksi == "coret":
            try:
                benda = b.coret(d)
            except Salah:
                pass
        elif aksi == "taruh":
            benda, kejadian = b.taruh(d), "ditaruh"
            if benda and (bagian := self.proyek.dari_pengguna(benda)):
                kejadian = ""
                nama = self.proyek.kini["nama"]
                if not await self.maju_proyek(benda, bagian):
                    self.ceritakan("proyek_bagiannya", proyek=nama, bagian=bagian["apa"], sisa=self.proyek.sebut_sisa())
        elif aksi == "ubah":
            benda, apa = b.ubah(d)
            kejadian = "digeser" if apa == "pindah" and benda and not benda.get("oleh") else ""
        elif aksi == "hapus":
            benda = b.buang(d.get("id"))
            if benda and self.proyek.kini:
                self.proyek.dihapus(benda["id"])
                await self.kirim_proyek()
            kejadian = "dihapusnya" if benda and not benda.get("oleh") else ""
        elif aksi == "kembalikan":
            benda = b.kembalikan()
        elif aksi == "ambil":
            b.balikkan(nomor=d.get("id"))
        await self.kirim_bangunan()
        if not benda:
            if aksi in ("coret", "taruh"):
                self.gambaran.mulai(False)
                await self.dunia.ws.send_json({"jenis": "ditolak", "aksi": aksi, "teks": "Tidak bisa ditaruh di situ, atau duniamu sudah penuh. Hapus satu benda dulu."})
            return
        if aksi == "coret":
            self.gambaran.benda = benda["id"]
            if bagian := self.proyek.dari_pengguna(benda, digambar=True):
                nama = self.proyek.kini["nama"]
                if not await self.maju_proyek(benda, bagian):
                    d = {**d, "proyek": f" Gambar ini dia buat sebagai bagiannya ({bagian['apa']}) untuk {nama} yang kalian bangun berdua."}
            await self.lihat_gambar({**d, "selesai": True})
        elif kejadian:
            self.alami(kejadian, benda)

    def perintah_gambar(self, perintah, isi):
        """Goresannya sendiri di gambar penggunanya, dan nama untuk yang baru digambar."""
        if perintah == "coret" and self.gambaran.menggambar and self.dunia.buka and len(self.gambaran.punyaku) < self.gambaran.IKUT * 2 and (x := baca_coretan(isi)):
            self.gambaran.punyaku.append(x["bentuk"])
            asyncio.create_task(self.dunia.ws.send_json(x))
        elif perintah == "namai" and self.bangunan.namai(self.gambaran.benda, isi):
            asyncio.create_task(self.kirim_bangunan())

    def periksa_bangunan(self):
        """Dia ingin menambah sesuatu di dunianya, atau tadi diminta? Hanya selagi dia di sana, terjaga, dan tidak sedang mengobrol."""
        if not self.batin or not self.dunia.buka or self.dunia.tidur or self.sembunyi.mencari or self.didengar or self.gambaran.menggambar or self.ganjalan.merajuk == 2 or (self.tugas and not self.tugas.done()) or (self.merancang and not self.merancang.done()):
            return
        if not self.bangunan.d["minta"] and not self.bangunan.garapan and (b := self.proyek.giliranku()):
            self.bangunan.minta(self.proyek.dicoba(b), [self.proyek.kini["x"], self.proyek.kini["z"]])
        if self.bangunan.perlu(mandiri=self.batin.d["mandiri"] and pantau.lama_diam() < 300):
            self.merancang = asyncio.create_task(self.rancang())

    async def rancang(self):
        """Dari keinginannya menjadi rancangan, di proses Claude tersendiri. Rancangan yang keliru dikembalikan sekali untuk diperbaiki."""
        b = self.bangunan
        permintaan = b.mulai()
        pesan, otak = b.bahan(self.batin, permintaan), Perancang(self.s["model"], karakter=self.s["nama_karakter"])
        otak.disegarkan = float("inf")
        try:
            for percobaan in range(3):
                teks = []
                await otak.pikir(pesan, teks.append)
                try:
                    aksi, benda = b.cerna(teks[-1] if teks else "", permintaan, longgar=percobaan > 0)
                    break
                except Salah as e:
                    print(f"[bangunan] rancangannya diperbaiki: {e}")
                    pesan = f"Rancanganmu belum bisa dipakai: {e}. Kirim lagi satu JSON lengkap yang sudah diperbaiki."
            else:
                b.gagal += 1
                return
        except OtakGagal as e:
            b.gagal += 1
            print(f"[bangunan] {e}")
            return
        finally:
            await otak.tutup()
        b.gagal = 0
        print(f"[bangunan] {aksi} {benda['nama']}: {benda['alasan']}")
        self.batin.catat_jejak({"buat": f"mulai menggambar {benda['nama']} di dunianya", "ganti": f"menggambar ulang {benda['nama']} di dunianya"}.get(aksi, f"menghapus {benda['nama']} dari dunianya"))
        if self.proyek.kini and self.proyek.digarap(permintaan, benda):
            await self.kirim_proyek()
        await self.kirim_bangunan()
        self.alami({"buat": "ingin_usul" if permintaan else "ingin"}.get(aksi, aksi), benda)

    async def bangunan_maju(self, d):
        if b := self.bangunan.maju(d):
            print(f"[bangunan] {b['nama']} selesai")
            if self.batin:
                self.batin.catat_jejak(f"selesai membuat {b['nama']} di dunianya")
                self.batin.terasa("senang", f"{b['nama']} buatanmu sudah jadi")
            tambah = ""
            if self.proyek.kini and (bagian := self.proyek.selesai_digambar(b)):
                nama = self.proyek.kini["nama"]
                if await self.maju_proyek(b, bagian):
                    return
                tambah = f" Ini bagianmu ({bagian['apa']}) untuk {nama} yang kalian bangun berdua. {self.proyek.sebut_sisa()}"
            self.alami("jadi", b, tambah=tambah)

    def alami(self, apa, benda=None, tambah="", **lain):
        """Sesuatu terjadi padanya di dunianya. Badannya sudah bereaksi; di sini diputuskan apakah dia juga berkata sesuatu."""
        if (self.tugas and not self.tugas.done()) or self.didengar or not self.dunia.boleh(apa):
            return False
        if self.gambaran.menggambar and apa != "dicolek_terus" or self.ganjalan.merajuk == 2 and apa not in ("masuk", "ketahuan", "dicolek_terus", "buatan"):
            return False                # sedang asyik menonton, atau sedang tidak mau bicara
        if self.batin and not self.batin.d["mandiri"] and apa in ("iseng", "kupu", "ditunjuk"):
            return False
        def sesudah():
            self.pengamat.tak_dijawab = max(0, self.pengamat.tak_dijawab - 1)       # gumamannya di dunia bukan ajakan mengobrol
        if jadi := self.mulai_bicara(f"<kejadian>{KEJADIAN[apa][0].format(nama=benda['nama'], alasan=re.sub(r'(?<![.!?])$', '.', benda['alasan'] or 'rahasia'), **lain) if benda else KEJADIAN[apa][0].format(**lain) if lain else KEJADIAN[apa][0]}{tambah}</kejadian>", sesudah=sesudah):
            self.dunia.berkomentar()
        return jadi

    async def lihat_gambar(self, d):
        """Dia menemani penggunanya menggambar: sesekali berkomentar atau ikut menggores, dan menanggapi begitu gambarnya menjadi nyata."""
        g, selesai = self.gambaran, bool(d.get("selesai"))
        if not selesai and (not g.boleh() or self.didengar or self.tugas and not self.tugas.done() or self.batin and not self.batin.d["mandiri"]):
            return
        foto = await asyncio.to_thread(g.baca, d.get("foto"))
        hadiah = ""
        if selesai:
            g.mulai(False)
        if not foto:
            return
        if selesai:
            tadi = self.ganjalan.merajuk, self.ganjalan.murung
            hadiah = {"reda": " Gambar ini juga membereskan yang tadi mengganjal di hatimu: maafkan dia dengan gengsi.", "luluh": " Kamu tadi sedang tidak enak hati, tapi digambarkan sesuatu membuatmu goyah. Akui sedikit, belum sepenuhnya."}.get(self.ganjalan.dihadiahi(), "")
            await self.kabari_rasa(tadi)
            if self.batin:
                self.batin.alami("bermain")
                self.batin.catat_jejak("menggambar bersamamu di dunianya")
            await self.potong()
        boleh_bangun = selesai and self.ganjalan.merajuk < 2 and not self.bangunan.penuh and not self.bangunan.d["minta"]

        def sesudah():
            g.terucap(self.kata_terakhir)
            for perintah, isi in usulan(self.mentah_terakhir):
                if perintah in ("coret", "namai"):
                    self.perintah_gambar(perintah, isi)
                elif perintah == "bangun" and boleh_bangun:
                    self.bangunan.minta(isi, g.benda)
        self.mulai_bicara(f"<kejadian>{g.bahan(d.get('warna'), selesai, hadiah + (d.get('proyek') or '' if selesai else ''), boleh_bangun, self.ganjalan.merajuk == 2)}</kejadian>", foto=foto, sesudah=sesudah)

    def mendung(self):
        """Hujan di dunianya mengikuti hujan sungguhan kalau kotanya diketahui; None: dunianya punya cuaca sendiri."""
        try:
            return self.kabar.kini["cuaca"]["current"]["precipitation"] > 0 if self.kabar and self.kabar.d["kota"] else None
        except (KeyError, TypeError):
            return None

    def status(self):
        return {"jenis": "layar", "di_dunia": self.dunia.buka, "hujan": self.mendung(), "nama": self.s["nama_karakter"], "memantau": self.memantau,
                "aktivitas": self.aktivitas.untuk_layar() if self.aktivitas else None,
                "lama": int(self.pengamat.lama()), "fokus": self.fokus.sisa() if self.fokus else 0, "akrab": self.akrab.tahap,
                "ngambek": self.ganjalan.merajuk, "murung": self.ganjalan.murung, "wajah": RASA[self.batin.rasa] if self.batin else "netral", "ingin": self.batin.ingin() if self.batin else None,
                "mandiri": self.batin.d["mandiri"] if self.batin else None, "kamar": {**self.batin.isi_kamar(), "buku": len(self.batin.d["temuan"]) + len(self.belajar.dikuasai)} if self.batin else {},
                "belajar": self.belajar.d["nyala"] if self.s["kontak_wikipedia"] else None, "sahabat": self.sahabat.d["nyala"] if self.batin else None}

    def mulai_fokus(self, menit, kerja=""):
        self.fokus = pantau.Fokus(menit, kerja[:80]) if menit else None

    async def tersentuh(self, apa, suasana=None):
        """Reaksi seketika dari rekaman, tanpa Claude. Dia baru membahasnya kalau kalian mengobrol sesudahnya."""
        if apa not in DISENTUH:
            return
        tadi, seruan = (self.ganjalan.merajuk, self.ganjalan.murung), apa
        if apa in self.ganjalan.USIL and self.ganjalan.diusili(apa, f"dia {DISENTUH[apa]}", .5 if self.dunia.buka and apa == "goda" else 1.):      # di dunianya tiap colekan dilaporkan sendiri-sendiri
            seruan = "ngambek"
        elif apa in ("elus", "tolak") and (hasil := self.ganjalan.dielus()):        # mengelus baru mempan sesudah dia mulai luluh
            apa, seruan = ("tolak", "tolak") if hasil == "tolak" else ("elus", "luluh" if hasil == "reda" else "elus")
        suasana = {2: "sebal", 1: "biasa"}.get(self.ganjalan.merajuk, suasana)
        self.sentuhan, self.suasana = [*self.sentuhan, apa][-20:], suasana
        await self.kabari_rasa(tadi)
        if apa in ("elus", "goda", "pusing"):
            self.akrab.catat("elus" if apa == "elus" else "usil")
        if self.batin and apa in ("elus", "goda", "pusing"):
            self.batin.alami("disayang" if apa == "elus" else "diusili")
        if self.batin and suasana in ("senang", "sebal"):
            self.batin.terasa("senang" if suasana == "senang" else "kesal", f"dia {DISENTUH[apa]}")
        self.pengamat.hening_sejak = time.monotonic()
        if self.didengar or self.tugas and not self.tugas.done() or time.monotonic() - self.seruan_pada < 3:
            return
        self.seruan_pada = time.monotonic()
        await self.seru(seruan)

    async def sapa(self, teks):
        """Baru dibangunkan. Kalau mesin suaranya masih menyala, pakai sapaan yang sudah direkam supaya tidak menunggu."""
        try:
            await asyncio.wait_for(self.suara.diperiksa.wait(), 10)
        except asyncio.TimeoutError:
            pass
        if self.suara.utama or self.suara.aivis.siap or not self.suara.seruan.get("aivis", {}).get("bangun"):
            return self.mulai_bicara(f"Dia berkata: {teks}", dari_pengguna=True)
        if not self.tugas or self.tugas.done():
            await self.seru("bangun")

    async def alasan_sunyi(self, mp3):
        """Tambahan subtitle saat suaranya tidak akan terdengar, sekali saja, supaya dia tidak dikira rusak."""
        if mp3 == DIAM:
            if self.tanpa_suara or self.suara.aivis.siap:      # sudah diberi tahu, atau hanya kalimat ini yang tidak ada bunyinya
                return ""
            self.tanpa_suara = True
            return " (Suaraku masih disiapkan, tunggu sebentar.)"
        if not mp3 or self.volume_dicek or not self.kendali:
            return ""
        self.volume_dicek = True
        try:
            v = await asyncio.wait_for(asyncio.to_thread(volume), .5)
        except (OSError, asyncio.TimeoutError):
            return ""
        return f" (Volume laptopmu cuma {v}%, aku mungkin nggak kedengeran.)" if v < 15 else ""

    async def suara_kembali(self):
        """Mesin suaranya baru siap sesudah dia sempat bisu: beri tahu, asal tidak memotong apa pun."""
        for _ in range(40):
            if not self.tanpa_suara:
                return
            if not self.didengar and (not self.tugas or self.tugas.done()):
                self.tanpa_suara = False
                if pantau.lama_diam() < 180:
                    await self.seru("siap")
                return
            await asyncio.sleep(.5)
        self.tanpa_suara = False

    async def seru(self, apa, awalan=""):
        rekaman, tahap = self.suara.seruan.get(self.suara.sumber, {}), self.akrab.tahap
        pakai = [f"{apa}_kaku"] if tahap == 0 and f"{apa}_kaku" in SERUAN else [apa, f"{apa}_dekat"] if tahap >= 2 and f"{apa}_dekat" in SERUAN else [apa]
        ada = [x for a in pakai for x in rekaman.get(a, ())] or [(*x, None) for a in pakai for x in SERUAN[a]]
        ucapan, subtitle, ekspresi, mp3 = random.choice([x for x in ada if x[1] != self.seruan_lalu] or ada)
        self.seruan_lalu, self.nomor = subtitle, self.nomor + 1
        await self.siarkan({"jenis": "ucap", "id": self.nomor, "ekspresi": ekspresi, "kalimat": awalan + subtitle, "akhir": False,
                            "asli": ucapan if self.s["bahasa_suara"] == "ja" else None, "audio": base64.b64encode(mp3).decode() if mp3 else None})
        await self.siarkan({"jenis": "selesai", "id": self.nomor})

    async def nyanyi(self, cari=""):
        """Satu lagu, lalu malu-malu. Tanpa Claude; pengguna yang bicara langsung menghentikannya."""
        dipilih = await asyncio.to_thread(lambda: lagu.pilih(lagu.daftar(), self.dinyanyikan, cari))
        if not dipilih:
            return
        judul = dipilih["judul"]
        self.dinyanyikan = [judul, *(x for x in self.dinyanyikan if x != judul)]
        try:
            keras = lagu.LIRIH if self.telinga and self.telinga.returncode is None else lagu.KERAS
            audio, lama = await asyncio.to_thread(lagu.siapkan, dipilih, self.s["detik_lagu"], keras)
        except Exception as e:          # berkas milik pengguna bisa saja rusak
            print(f"[lagu] {type(e).__name__}: {e}")
            return
        self.nomor += 1
        await self.siarkan({"jenis": "ucap", "id": self.nomor, "ekspresi": "senyum", "kalimat": f"♪ {judul} ♪", "akhir": False, "asli": None,
                            "audio": base64.b64encode(audio).decode(), "lagu": {"kuat": lagu.KERAS / keras, "lirik": dipilih.get("lirik", []), "selesai": dipilih.get("selesai", lama)}})
        self.baru_nyanyi = judul
        if self.batin:
            self.batin.alami("bernyanyi")
            self.batin.catat_jejak(f"menyanyikan {judul}")
        self.buku.obrolan(f"Kejadian: kamu menyanyikan lagu \"{judul}\".")
        await asyncio.sleep(lama + .5)
        await self.seru("nyanyi")
        self.pengamat.catat_bicara()

    def mulai_nyanyi(self, cari="", diminta=False):
        """Mulai menyanyi bila tidak ada yang sedang bicara; permintaan pengguna boleh memotong."""
        sibuk = self.tugas and not self.tugas.done()
        if (sibuk or self.didengar) and not diminta:
            return False
        if sibuk:
            self.tugas.cancel()
        self.tugas = asyncio.create_task(self.nyanyi(cari))
        return True

    def rangkum(self, diminta=False):
        """Ceritakan kegiatan hari ini. Angkanya dihitung program; Claude hanya merangkai kalimatnya."""
        return self.mulai_bicara(
            f"<kejadian>{'Dia minta rangkuman harinya.' if diminta else 'Hari sudah malam, jadi kamu merangkum harinya tanpa diminta.'} "
            f"{self.harian.untuk_otak()} Sebut satu atau dua angka terbesarnya persis seperti di atas, bandingkan dengan kemarin kalau ada, "
            f"lalu puji atau tegur dengan gayamu. Paling banyak tiga baris.{self.s['bahasa_suara'] == 'ja' and SEBUT_JEPANG or ''}</kejadian>",
            cadangan=self.harian.untuk_otak(), sesudah=self.harian.tandai)

    def turuti(self, teks, pesan):
        """Jalankan usulan Claude yang lolos pemeriksaan; kembalikan kalimat konfirmasi untuk ditampilkan."""
        kabar, diingatkan = [], False
        for perintah, isi in usulan(teks):
            if perintah == "ingat":
                self.buku.catat(isi)
            elif perintah == "main":
                self.mau_main = isi.strip().lower()
            elif perintah == "lupa":
                berhasil = self.buku.lupakan(isi, pesan)
                if berhasil and re.search(r"\bsemua", isi, re.I):
                    self.diari.kosongkan()
                    self.akrab.kosongkan()
                    self.kenangan.kosongkan()
                    self.belajar.kosongkan()
                    self.sahabat.kosongkan()
                    self.ganjalan.kosongkan()
                    self.bangunan.lupakan_alasan()
                    self.sembunyi.lupakan()
                    self.benang.lupakan()
                    if self.batin:
                        self.batin.kosongkan()
                    self.otak.segarkan()
                elif berhasil:
                    self.kenangan.lupakan(isi)
                    self.benang.lupakan()
                    self.sahabat.lupakan(isi)
                    self.ganjalan.lupakan(isi)
                    if self.batin:
                        self.batin.lupakan(isi)
                kabar.append("Sudah kulupakan." if berhasil else
                             "Belum ada yang kuhapus. Cek lewat klik kanan, Ingatan dan pengingat.")
            elif perintah == "pengingat":
                waktu, _, hal = isi.partition("|")
                if k := self.buku.ingatkan(waktu, hal):
                    kabar.append(k)
                    diingatkan = True
            elif perintah == "fokus":
                menit = re.match(r"\d{1,3}", isi)
                if menit and 1 <= int(menit[0]) <= 240:
                    self.mulai_fokus(int(menit[0]), isi.partition("|")[2].strip())
                    kabar.append(f"Mode fokus {menit[0]} menit dimulai")
                elif re.match(r"berhenti|selesai|stop", isi, re.I) and self.fokus:
                    self.mulai_fokus(0)
                    kabar.append("Mode fokus dihentikan")
            elif perintah == "niat":
                if not diingatkan and not self.benang.sudah_beres(isi):         # yang dijadwalkan ditagih oleh pengingatnya, bukan sebelum waktunya
                    self.niat.pasang(isi)
            elif perintah in ("gantung", "tuntas", "rasa", "reda"):
                {"gantung": self.ganjalan.gantung, "tuntas": self.ganjalan.tuntas, "rasa": self.ganjalan.terasa, "reda": self.ganjalan.reda}[perintah](isi)
            elif perintah in ("buka", "tutup", "cari", "atur"):
                self.usul.append((perintah, isi))
            elif perintah == "bangun":
                if "<kejadian>" not in pesan and self.bangunan.minta(isi):         # hanya dari obrolan; keinginannya sendiri punya jalurnya sendiri
                    kabar.append(f"Dia akan membuat {isi}" + ("" if self.dunia.buka else " begitu dunianya dibuka"))
            elif perintah == "proyek":
                if "<kejadian>" not in pesan and self.dunia.buka and self.proyek.dari_claude(isi):
                    kabar.append(f"Proyek kalian: {self.proyek.kini['nama']}. Bagianmu: {', '.join(b['apa'] for b in self.proyek.sisa('kamu'))}")
                    asyncio.create_task(self.kirim_proyek())
            elif perintah in ("coret", "namai"):
                self.perintah_gambar(perintah, isi)
            elif perintah == "pindah" and self.dunia.buka and not self.ulah and not self.gambaran.menggambar:
                nama, _, tempat = isi.partition("|")
                b, tempat = self.bangunan.bernama(nama), next((k for k in TEMPAT if k in tempat.lower()), None)
                if b and tempat and b.get("kunci"):
                    kabar.append(f"{b['nama']} kamu kunci, jadi tidak dia pindahkan")
                elif b and b.get("aman", "") > f"{self.bangunan.jam():%Y-%m-%dT%H:%M}" and ("<kejadian>" in pesan or not re.search(r"pindah|geser|taruh|taro", pesan, re.I)):
                    pass                # baru saja dikembalikannya; jangan langsung diusik lagi
                elif b and b["x"] is not None and self.bangunan.dekat_apa(b) == tempat and "<kejadian>" in pesan:
                    pass                # sudah di situ: dia hanya menceritakan yang barusan dilakukannya
                elif b and tempat and b["maju"] >= 1 and b["x"] is not None:
                    asyncio.create_task(self.berulah(b, "pindah", tempat, True))
            elif perintah == "bongkar":
                if "<kejadian>" not in pesan and (b := self.bangunan.bernama(isi)):
                    self.bangunan.buang(b["id"])
                    asyncio.create_task(self.kirim_bangunan())
                    kabar.append(f"{b['nama'].capitalize()} dihapus dari dunianya")
            elif perintah == "kota":
                self.mau_kota = isi
            elif perintah == "panggilan":
                self.akrab.panggil(isi, pesan)
            elif perintah == "lelucon":
                self.akrab.lucu(isi)
            elif perintah == "nyanyi":
                self.mau_nyanyi = isi
        if MINTA_DIINGATKAN.search(pesan) and not diingatkan and "?" not in teks:
            kabar.append("Pengingatnya belum tercatat. Sebutkan jamnya, misalnya: ingetin aku makan jam 7 malam.")
        return ". ".join(kabar)

    async def bicara(self, pesan, bergumam=False, lihat=False, sesudah=None, cadangan="", foto=None, hal=""):
        """hal: isi pengingat atau niat yang sedang disampaikan, supaya jawaban "sudah" dimengerti."""
        benang = self.benang.ucapan(self.ucapan) if bergumam and self.ucapan and self.ucapan in pesan else ""
        if self.benang.beres and self.niat.isi and self.benang.sudah_beres(self.niat.isi["teks"]):
            self.niat.pasang("selesai")
        await self.siarkan({"jenis": "mikir", "pengguna": bergumam})
        pilihan = [g for g in self.suara.gumam.get(self.suara.sumber, ()) if g is not self.gumam_lalu]
        if bergumam and pilihan:
            self.gumam_lalu = random.choice(pilihan)
            ucapan, subtitle, mp3 = self.gumam_lalu
            await self.siarkan({"jenis": "gumam", "asli": ucapan, "kalimat": subtitle,
                                "audio": base64.b64encode(mp3).decode()})
        gambar = foto
        if foto and bergumam:
            pesan += f"\n(Yang sedang kalian gambar bersama di duniamu terlampir. Kalau ucapannya tentang itu, jawab dari yang benar-benar terlihat. Kalau dia mengajakmu ikut atau minta kamu menggambar sesuatu di situ, goreskan. {CARA_CORET})"
        if lihat:
            await self.siarkan({"jenis": "melihat"})
            gambar, alasan = await asyncio.to_thread(pantau.potret, self.s["aplikasi_rahasia"], self.s["kata_rahasia"])
            print(f"[lihat] {f'{len(gambar) // 1024} KB' if gambar else alasan}")
            pesan += "\n(Potret jendelanya terlampir.)" if gambar else f"\n(Tidak ada potret: {alasan}. Katakan itu.)"
        if self.sentuhan:
            hitung = ", ".join(f"{DISENTUH[x]} {self.sentuhan.count(x)} kali" for x in dict.fromkeys(self.sentuhan))
            pesan += f"\n(Sejak obrolan terakhir, dia sempat {hitung}. Singgung hanya kalau pas.)"
            if self.suasana in SUASANA and not self.ganjalan.rasa:
                pesan += f"\n(Suasana hatimu {SUASANA[self.suasana]}.)"
            self.sentuhan = []
        if self.baru_nyanyi:
            pesan += f"\n(Barusan kamu menyanyikan lagu \"{self.baru_nyanyi}\".)"
            self.baru_nyanyi = ""
        if self.kabar_lewat:
            pesan += "\n" + "\n".join(self.kabar_lewat)
            self.kabar_lewat = []
        if bergumam and (dulu := self.diari.untuk_otak(pesan)):
            pesan += f"\n{dulu}"
        if bergumam and (tahu := [x for x in (self.belajar.terapkan(self.ucapan), self.sahabat.teringat(self.ucapan), self.kenangan.teringat(self.ucapan), self.batin and self.batin.teringat(self.ucapan)) if x]):
            pesan += "\n<tahu>" + "\n".join(tahu) + "</tahu>"
        if baru := self.sahabat.kabar_baru():
            pesan += f"\n{baru}"
        if bergumam and harian.MINTA.search(pesan):
            pesan += f"\n(Catatan program: {self.harian.untuk_otak()} Pakai angkanya persis.{self.s['bahasa_suara'] == 'ja' and SEBUT_JEPANG or ''})"
        if self.batin:
            pesan = "\n".join(filter(None, (self.batin.kabar_baru(), self.batin.cermin(
                "suaramu belum siap, jadi ucapanmu hanya terbaca" if self.suara.sumber == "aivis" and not self.suara.aivis.siap else "",
                "kamu mendengarnya lewat mik" if self.telinga and self.telinga.returncode is None else ""), pesan)))
        if ganjal := self.ganjalan.untuk_otak(self.ucapan if bergumam else ""):
            pesan += f"\n{ganjal}"
        ingat_format = ""
        if self.s["bahasa_suara"] == "ja" and (ganjal or gambar or benang or self.salah_bahasa):
            ingat_format = "\n(Format tiap baris ucapan tetap: [ekspresi] kalimat Jepang || subtitle Indonesia" + (". Jawabanmu tadi lupa memakai bahasa Jepang.)" if self.salah_bahasa else ")")
        self.mau_nyanyi = self.mau_main = None
        self.usul, self.mau_kota = [], ""
        if bergumam and self.kabar:
            pesan += await self.kabar.untuk_otak(self.ucapan, self.buku.d["pengingat"])
        layar = bingkai_layar(self.aktivitas if self.memantau else None,
                              int(self.pengamat.lama() / 60), f"{datetime.now():%H:%M, tanggal %Y-%m-%d} ({HARI[datetime.now().weekday()]})")
        if self.dunia.buka:
            pesan += "\n" + self.dunia.untuk_otak(datetime.now().hour, bergumam)
        bergerak = False            # gerakannya dikirim begitu barisnya selesai, mendahului suaranya
        self.nomor += 1
        nomor, t0 = self.nomor, time.perf_counter()
        self.suara.siapkan()
        tahap = []                  # detik sampai kalimat pertama Claude; sisanya waktu membuat suara
        antre = asyncio.Queue()     # (ekspresi, ucapan, subtitle, tugas suara), None = habis
        semua, diproses = [], 0

        awalan = {}                 # suara yang dibuat sebelum subtitlenya selesai ditulis

        def buat_suara(ekspresi, ucapan):
            t = asyncio.create_task(self.suara.ucapkan(ucapan, ekspresi))
            if not semua:
                tahap.append(time.perf_counter() - t0)
            semua.append(t)
            return t

        dini = []                   # potongan pertama yang suaranya dibuat sebelum barisnya selesai

        def masukkan(ekspresi, ucapan, subtitle):
            if dini:
                awal = dini.pop()
                if ucapan.startswith(awal) and (sisa := ucapan[len(awal):].strip()):
                    antre.put_nowait((ekspresi, awal, subtitle, awalan.pop(awal)))
                    ucapan = sisa
            t = awalan.pop(ucapan, None) or buat_suara(ekspresi, ucapan)
            antre.put_nowait((ekspresi, ucapan, subtitle, t))

        def olah(teks, selesai=False):
            """Begitu satu kalimat utuh, suaranya langsung dibuat."""
            nonlocal diproses, bergerak
            if self.dunia.buka and not bergerak and (m := re.search(r"(?m)^\s*@gerak[ \t]+(.+)(\n|\Z)", teks)) and (m[2] or selesai):
                bergerak = True
                if aksi := pilih_gerak(m[1], self.bangunan):
                    asyncio.create_task(self.siarkan({"jenis": "gerak", "aksi": aksi}))
            teks = tanpa_perintah(teks)
            if self.s["bahasa_suara"] == "ja":
                jadi, terpakai = baris_jadi(teks[diproses:], selesai)
                diproses += terpakai
                for ekspresi, ucapan, subtitle in jadi:
                    masukkan(ekspresi, ucapan, subtitle)
                jepang, pisah, _ = teks[diproses:].partition("||")
                if not semua and (p := pembuka(jepang)):
                    dini.append(p[1])
                    awalan[p[1]] = buat_suara(*p)
                if pisah:
                    ekspresi, ucapan = urai(jepang)
                    if dini and ucapan.startswith(dini[0]):
                        ucapan = ucapan[len(dini[0]):].strip()
                    if ucapan and ucapan not in awalan:
                        awalan[ucapan] = buat_suara(ekspresi, ucapan)
                return
            tanda = re.match(r"\s*\[\w+\]", teks)
            if not tanda and not selesai and len(teks) < 24:
                return              # tanda ekspresinya belum lengkap
            ekspresi, _ = urai(teks)
            awal = max(diproses, tanda.end() if tanda else 0)
            jadi, sisa = kalimat_jadi(teks[awal:], selesai, awal=not semua)
            diproses = len(teks) - len(sisa)
            for k in jadi:
                k = urai(k)[1]
                if k:
                    masukkan(ekspresi, k, k)

        async def kirim():
            pertama = True
            while (isi := await antre.get()) is not None:
                ekspresi, ucapan, k, t = isi
                if pertama:             # teks dan raut muka tidak perlu menunggu suara
                    await self.siarkan({"jenis": "tulis", "ekspresi": ekspresi, "kalimat": k})
                mp3 = await t
                if pertama:
                    jeda = time.perf_counter() - t0
                    print(f"[jeda] {datetime.now():%H:%M:%S} mulai bicara setelah {jeda:.1f} dtk (Claude {tahap[0]:.1f}, suara {jeda - tahap[0]:.1f})")
                k += await self.alasan_sunyi(mp3)
                await self.siarkan({"jenis": "ucap" if pertama else "lanjut", "id": nomor,
                                    "ekspresi": ekspresi, "kalimat": k, "akhir": False,
                                    "asli": ucapan if ucapan != k else None,
                                    "audio": base64.b64encode(mp3).decode() if mp3 else None, "bisu": mp3 == DIAM})
                pertama = False
            await self.siarkan({"jenis": "selesai", "id": nomor})

        pengirim = asyncio.create_task(kirim())
        try:
            mentah = []
            await self.otak.pikir(f"{layar}\n{pesan}" + (f"\n{benang}" if benang else "") + ingat_format, lambda t: (mentah.append(t), olah(t)),
                                  **({"gambar": gambar} if gambar else {}))
            if mentah:
                olah(mentah[-1], selesai=True)
                bersih = tanpa_perintah(mentah[-1])
                self.mentah_terakhir = mentah[-1]
                self.kata_terakhir = "\n".join(i for _, _, i in baris_jadi(bersih, True)[0]) if self.s["bahasa_suara"] == "ja" else urai(bersih)[1]
                self.salah_bahasa = self.s["bahasa_suara"] == "ja" and any(not JEPANG.search(u) for _, u, _ in baris_jadi(bersih, True)[0])
                self.benang.terucap(self.kata_terakhir, hal)
                self.ganjalan.terucap(self.kata_terakhir)
                self.ganjalan.bertanya(self.kata_terakhir)
                mengganjal = self.ganjalan.merajuk, self.ganjalan.murung
                # Potret layar bisa memuat tulisan siapa pun, jadi jawabannya tidak boleh mengubah ingatan.
                kabar = self.turuti(mentah[-1], pesan) if bergumam and not lihat else ""
                await self.kabari_rasa(mengganjal)
                kota = await self.kabar.pasang(self.mau_kota) if self.kabar and self.mau_kota else ""
                kabar = ". ".join(filter(None, (kabar, await self.turuti_kendali(), kota)))
                if kabar:
                    antre.put_nowait((urai(mentah[-1])[0], kabar, kabar, asyncio.sleep(0)))
                    await self.siarkan(self.status())
            antre.put_nowait(None)
            await pengirim
            self.pengamat.catat_bicara()
            if sesudah:
                sesudah()
            jawaban = mentah[-1] if mentah else None
            if self.mau_nyanyi is not None:
                await self.nyanyi(self.mau_nyanyi)
            elif self.mau_main in ("suit", "bola"):
                asyncio.get_running_loop().call_later(.3, lambda a=self.mau_main: asyncio.ensure_future(self.mulai_main(a)))
            return jawaban
        except OtakGagal as e:
            if cadangan:            # pengingat tetap harus sampai walau Claude sedang tidak bisa dihubungi
                print(f"[otak] {e}")
                await self.siarkan({"jenis": "ucap", "id": nomor, "ekspresi": "kesal", "kalimat": cadangan, "asli": None, "audio": None})
                await self.siarkan({"jenis": "selesai", "id": nomor})
                sesudah()
                return
            await self.siarkan({"jenis": "galat", "teks": str(e)})
        finally:
            for t in (pengirim, *semua):
                t.cancel()

    def mulai_bicara(self, pesan, dari_pengguna=False, lihat=False, **lain):
        """Pertanyaan pengguna memotong ucapan yang berjalan; celetukan mengalah (hasilnya False)."""
        if dari_pengguna:
            self.pengamat.catat_dijawab()
            self.buku.ditanggapi()
        if self.tugas and not self.tugas.done():
            if not dari_pengguna:
                return False
            self.tugas.cancel()
        elif self.didengar and not dari_pengguna:
            return False
        self.tugas = asyncio.create_task(self.bicara(pesan, bergumam=dari_pengguna, lihat=lihat, **lain))
        return True

    def periksa_waktu(self):
        """Tiap detik: pengingat lebih dulu, lalu mode fokus."""
        p = self.buku.jatuh_tempo()
        if p and not (p["kali"] and pantau.lama_diam() > 300):      # mengomel ke kursi kosong tidak ada gunanya
            self.mulai_bicara(f"<kejadian>{self.buku.kalimat_pengingat(p)}</kejadian>",
                              sesudah=lambda: self.buku.sudah_disebut(p["id"]), cadangan=f"Waktunya: {p['teks']}!", hal=p["teks"])
            return
        f = self.fokus
        hasil = f and f.amati(self.aktivitas.kategori if self.memantau and self.aktivitas else "")
        kerja = f" ({f.kerja})" if f and f.kerja else ""
        if hasil == "selesai" and self.mulai_bicara(
                f"<kejadian>Sesi fokus {f.menit} menit{kerja} selesai. Dia sempat kabur ke hiburan {f.kabur} kali. "
                "Akui usahanya dengan gayamu, lalu suruh istirahat sebentar.</kejadian>", cadangan="Waktu fokusnya habis. Istirahat dulu!",
                sesudah=lambda: None):
            self.fokus = None
        elif hasil == "tegur" and self.mulai_bicara(
                f"<kejadian>Dia sedang dalam mode fokus{kerja}, sisa {f.sisa()} menit, tapi malah {self.aktivitas.kategori} di "
                f"{self.aktivitas.program}. Tegur singkat supaya dia kembali.</kejadian>"):
            f.sudah_ditegur()
        mandiri = not self.batin or self.batin.d["mandiri"]         # dijeda: pengingat, fokus, dan kabar penting tetap sampai
        if mandiri and self.memantau and self.aktivitas and not f and not self.didengar and (
                a := self.niat.amati(self.aktivitas.kategori, pantau.lama_diam())):
            self.mulai_bicara(f"<kejadian>{a}</kejadian>", sesudah=self.niat.ditagih, hal=self.niat.isi["teks"])
            return
        if self.kabar and not f and not self.didengar and pantau.lama_diam() < 60 and not (self.aktivitas and self.aktivitas.kategori == "main game") and (
                x := self.kabar.penting(self.buku.d["pengingat"])):
            self.mulai_bicara(f"<kejadian>{x[1]}</kejadian>", sesudah=lambda: self.kabar.sudah(x[0]))
            return
        if not mandiri:
            return
        if not f and not self.gambaran.menggambar and pantau.lama_diam() < 60 and self.pengamat.jam() - self.pengamat.hening_sejak > 35 and not (
                self.aktivitas and self.aktivitas.kategori == "main game") and (x := self.ganjalan.waktunya()):
            self.mulai_bicara(f"<kejadian>{x[0]}</kejadian>", sesudah=x[1])
            return
        if not f and self.harian.waktunya(self.s["jam_rangkuman"]) and pantau.lama_diam() < 60 and not (
                self.aktivitas and self.aktivitas.kategori == "main game"):
            self.rangkum()
            return
        if not f and (n := self.akrab.naik()) and pantau.lama_diam() < 60 and self.pengamat.jam() - self.pengamat.hening_sejak > 20:
            self.mulai_bicara(f"<kejadian>Kamu baru sadar kalian makin akrab. {TAHAP[n][3]} Ucapkan satu atau dua kalimat yang menunjukkan perubahan itu secara halus, "
                              "misalnya hal kecil yang kini terasa biasa. Jangan mengumumkannya, jangan menyebut tahap, dan jangan memberi julukan baru sekarang.</kejadian>", sesudah=self.makin_akrab)
            return
        if not f and (x := self.sahabat.naik()) and pantau.lama_diam() < 60 and self.pengamat.jam() - self.pengamat.hening_sejak > 60 and not (
                self.aktivitas and self.aktivitas.kategori == "main game"):
            self.mulai_bicara(f"<kejadian>{x}</kejadian>", sesudah=self.sahabat.sudah_disebut)
            return
        if self.batin and (not self.memikirkan or self.memikirkan.done()) and not self.didengar and (not self.tugas or self.tugas.done()) and (
                self.pengamat.jam() - self.pengamat.hening_sejak > 45) and self.sahabat.perlu():
            self.memikirkan = asyncio.create_task(self.pikirkan_dia())
            return
        if (not self.menulis or self.menulis.done()) and pantau.lama_diam() > 15 and (t := self.diari.perlu_ditulis(self.s["jam_rangkuman"])):
            self.menulis = asyncio.create_task(self.tulis_diari(t))
            return
        if self.batin and not (self.menulis and not self.menulis.done()) and (not self.merenung or self.merenung.done()) and not self.didengar and (
                not self.tugas or self.tugas.done()) and pantau.lama_diam() < 300 and self.pengamat.jam() - self.pengamat.hening_sejak > 20 and not (
                self.aktivitas and self.aktivitas.kategori == "main game") and self.batin.perlu():
            self.merenung = asyncio.create_task(self.renungkan())
            return
        if self.s["kontak_wikipedia"] and (not self.sesi_belajar or self.sesi_belajar.done()) and (not self.merenung or self.merenung.done()) and not self.didengar and (
                not self.tugas or self.tugas.done()) and pantau.lama_diam() < 300 and self.pengamat.jam() - self.pengamat.hening_sejak > 60 and not (
                self.aktivitas and self.aktivitas.kategori == "main game") and (kunci := self.belajar.perlu()):
            self.sesi_belajar = asyncio.create_task(self.belajar_sebentar(kunci))

    async def jalani_hari(self):
        """Kesehariannya berjalan tanpa Claude: kegiatan berikutnya, meneruskan yang terpotong, tidur, dan bangun."""
        if not self.batin.d["mandiri"]:
            self.batin.d["rencana"] = None
        elif self.klien and not self.didengar and (not self.tugas or self.tugas.done()):
            if perlu := self.batin.jalani():
                await self.siarkan({"jenis": "lakukan", "apa": perlu[0], "lama": perlu[1]})
        await self.siarkan(self.status())

    async def bangun_pagi(self):
        await asyncio.sleep(12)         # sesudah menyapa
        await self.siarkan({"jenis": "lakukan", "apa": "bangun"})
        self.batin.catat_jejak("bangun, menguap, lalu mengucek mata")

    def makin_akrab(self):
        self.akrab.sudah_disebut()
        self.otak.segarkan()

    async def jaga_waktu(self):
        n = 0
        while True:
            await asyncio.sleep(1)
            n += 1
            if self.suit and time.monotonic() > self.suit_habis:
                await self.buka_suit(False)
            if self.batin and n % 60 == 30:
                self.batin.semenit(larut=datetime.now().hour >= 23 or datetime.now().hour < 5)
                await self.jalani_hari()
                if self.dunia.buka and not self.dunia.tidur:
                    self.bangunan.semenit(self.batin.d["diri"])
                    await self.periksa_usil()
            if n % 60 == 0 and time.monotonic() - self.suara.aivis.terakhir > 30:
                self.suara.aivis.ringankan()
            if self.kabar and n % 30 == 5 and (not self.menyegarkan or self.menyegarkan.done()):
                self.menyegarkan = asyncio.create_task(self.kabar.segarkan())
            if self.laptop and self.klien and n % 3 == 0:
                try:
                    await self.periksa_laptop()
                except Exception as e:
                    print(f"[laptop] {type(e).__name__}: {e}")
            if self.klien:
                try:
                    if self.dunia.iseng(pantau.lama_diam()) and not self.gambaran.menggambar and not self.sembunyi.mencari and not self.mengajak() and not self.alami("iseng"):
                        self.dunia.tunda()
                    self.periksa_waktu()
                    self.periksa_bangunan()
                    await self.periksa_balas()
                except Exception as e:
                    print(f"[waktu] {type(e).__name__}: {e}")

    def lihat(self):
        """Satu kedipan: perbarui aktivitas, kembalikan alasan berkomentar bila ada."""
        mentah = pantau.jendela_aktif()
        # Jendela Tsumii sendiri tidak dihitung, supaya kegiatan sebelumnya tetap teringat.
        if mentah and not mentah[1].startswith("Tsumii ·"):
            self.aktivitas = pantau.saring(*mentah, self.s["aplikasi_rahasia"], self.s["kata_rahasia"])
        if not self.aktivitas:
            return None
        return self.pengamat.amati(self.aktivitas, pantau.lama_diam(), datetime.now().hour)

    async def pantau_terus(self):
        lalu = time.monotonic()
        while True:
            await asyncio.sleep(1)
            lama, lalu = time.monotonic() - lalu, time.monotonic()
            if not (self.memantau and self.klien):
                continue
            if self.didengar or (self.tugas and not self.tugas.done()):
                self.pengamat.hening_sejak = time.monotonic()       # sedang mengobrol, bukan hening
            try:
                alasan = self.lihat()
            except Exception as e:  # satu jendela aneh tidak boleh mematikan pemantau
                print(f"[pantau] {type(e).__name__}: {e}")
                continue
            if self.aktivitas:
                self.harian.catat(self.aktivitas.kategori, pantau.lama_diam(), lama)
            await self.siarkan(self.status())
            if self.batin and not self.batin.d["mandiri"]:
                continue                # inisiatifnya dijeda; pengingat dan jawaban tetap jalan
            if self.batin and self.batin.terlelap or self.dunia.buka:
                continue                # sedang tidur (dia bangun kalau diajak bicara), atau sedang di dunianya dan punya kesibukan sendiri
            if self.ganjalan.merajuk == 2:
                continue                # sedang ngambek: dia tidak membuka obrolan. Pengingat dan jawaban tetap sampai
            if alasan == pantau.NYANYI and not self.fokus:
                self.mulai_nyanyi()
            elif alasan and not self.fokus:
                if not self.batin:
                    self.mulai_bicara(f"<kejadian>{alasan}</kejadian>")
                elif (not self.tugas or self.tugas.done()) and not self.didengar:
                    self.tugas = asyncio.create_task(self.berkehendak(alasan))


def _keluar():
    raise web.GracefulExit()


def buka_halaman(akhiran="", *lain):
    """Edge dengan profil sendiri: Firefox tidak punya pengenal suara, dan profil biasa bisa memakai jendela lama."""
    subprocess.Popen(["cmd", "/c", "start", "", "msedge", f"--user-data-dir={AKAR / '.profil-edge'}", "--no-first-run",
                      "--no-default-browser-check", *lain, f"--app=http://127.0.0.1:{PORT}/{akhiran}"], creationflags=0x08000000)


KUNCI = web.AppKey("saga", Tsumii)


async def ws_masuk(req):
    # Tanpa pemeriksaan ini, situs mana pun yang kamu buka bisa membaca aktivitasmu.
    if req.headers.get("Origin") not in ASAL_SAH:
        raise web.HTTPForbidden(text="asal tidak dikenal")
    saga = req.app[KUNCI]
    ws = web.WebSocketResponse(heartbeat=25, max_msg_size=512 * 1024)
    await ws.prepare(req)
    saga.klien.add(ws)
    await ws.send_json(saga.status())
    try:
        async for m in ws:
            if m.type != WSMsgType.TEXT:
                continue
            try:
                d = json.loads(m.data)
                jenis = d.get("jenis")
            except (ValueError, AttributeError):
                continue
            if jenis == "tanya" and str(d.get("teks", "")).strip():
                teks = str(d["teks"]).strip()[:1000]
                if teks == BANGUN:
                    saga.sapaan = asyncio.create_task(saga.sapa(teks))
                    continue
                foto = await asyncio.to_thread(saga.gambaran.baca, d.get("foto")) if ws is saga.dunia.ws and saga.gambaran.menggambar else None
                await saga.tanggapi(teks, f"Dia berkata: {teks}", foto=foto)
            elif jenis == "subtitel":
                await saga.tampilkan_subtitel(" ".join(str(d.get("teks", "")).split())[:300])
            elif jenis == "fokus":
                menit = d.get("menit")
                saga.mulai_fokus(menit if isinstance(menit, int) and 0 < menit <= 240 else 0)
                await saga.siarkan(saga.status())
                saga.mulai_bicara(f"<kejadian>Dia baru {f'menyalakan mode fokus {menit} menit. Semangati' if saga.fokus else 'menghentikan mode fokus. Tanggapi'}"
                                  " sangat singkat.</kejadian>")
            elif jenis in ("ingatan", "hapus"):
                if jenis == "hapus":
                    if d.get("apa") in ("harian", "diari", "akrab", "kenangan", "belajar", "sahabat", "bangunan", "ganjalan", "gambaran") or d.get("apa") == "batin" and saga.batin:
                        getattr(saga, d["apa"]).hapus(d.get("id"))
                        if d["apa"] == "bangunan":
                            await saga.kirim_bangunan()
                        elif d["apa"] == "ganjalan":
                            await saga.siarkan(saga.status())
                        elif d["apa"] == "gambaran" and saga.dunia.buka:
                            await saga.dunia.ws.send_json(saga.gambaran.untuk_dunia())
                    else:
                        saga.buku.hapus(d.get("apa"), d.get("id"))
                elif d.get("hanya") == "diari" and saga.diari.d["halaman"]:
                    asyncio.create_task(saga.seru("diari"))
                await ws.send_json({"jenis": "ingatan", "hanya": d.get("hanya"), "diari": saga.diari.daftar(), "catatan": saga.buku.d["catatan"], "pengingat": saga.buku.d["pengingat"],
                                    "harian": saga.harian.daftar(), "akrab": saga.akrab.daftar(), "kenangan": saga.kenangan.daftar(), "belajar": saga.belajar.daftar(), "sahabat": saga.sahabat.daftar(), "bangunan": saga.bangunan.daftar(), "ganjalan": saga.ganjalan.daftar(), "gambaran": saga.gambaran.daftar(), "batin": saga.batin.daftar() if saga.batin else []})
            elif jenis == "dunia":
                await saga.di_dunia(ws, bool(d.get("buka")))
            elif jenis == "buka_dunia":
                await saga.buka_dunia()
            elif jenis == "kertas" and ws is saga.dunia.ws:
                saga.gambaran.mulai(d.get("buka"))
            elif jenis == "usil" and ws is saga.dunia.ws:
                await saga.usai_usil(d)
            elif jenis == "proyek" and ws is saga.dunia.ws:
                await saga.soal_proyek(d)
            elif jenis == "barang" and ws is saga.dunia.ws:
                await saga.soal_barangku(d)
            elif jenis == "olah" and ws is saga.dunia.ws:
                await saga.olah(d)
            elif jenis == "gambarku" and ws is saga.dunia.ws:
                await saga.lihat_gambar(d)
            elif jenis == "alami" and ws is saga.dunia.ws:
                if d.get("apa") == "dicolek_terus":
                    tadi = saga.ganjalan.merajuk, saga.ganjalan.murung
                    saga.ganjalan.diusili("dicolek_terus", f"dia {DISENTUH['goda']}")
                    await saga.kabari_rasa(tadi)
                benda = saga.bangunan.cari(d.get("id"))
                if d.get("apa") in ("buatan",) and benda or d.get("apa") not in BERBENDA:
                    saga.alami("buatannya" if benda and benda.get("oleh") else d.get("apa"), benda)
            elif jenis == "tempatkan" and ws is saga.dunia.ws:
                saga.bangunan.tempatkan(d)
            elif jenis == "maju" and ws is saga.dunia.ws:
                await saga.bangunan_maju(d)
            elif jenis == "penuh" and ws is saga.dunia.ws:
                saga.bangunan.tidak_muat(d.get("id"))
            elif jenis == "badan_dunia" and ws is saga.dunia.ws:
                saga.dunia.lapor(d)
                if saga.batin:
                    saga.batin.lapor_badan(saga.dunia.badan(), bentuk="dunia", tidur=saga.dunia.tidur)
            elif jenis == "badan" and saga.batin and not saga.dunia.buka:
                saga.batin.lapor_badan(str(d.get("keadaan")), d.get("kegiatan"), d.get("di_jendela"), d.get("bentuk"), bool(d.get("tidur")), d.get("di_kamar"))
                if not saga.pagi and saga.batin.bangun_pagi():
                    saga.pagi = asyncio.create_task(saga.bangun_pagi())
            elif jenis == "mandiri" and saga.batin:
                saga.batin.d["mandiri"] = bool(d.get("nyala"))
                saga.batin.simpan()
                await saga.siarkan(saga.status())
            elif jenis == "belajar":
                saga.belajar.d["nyala"], saga.belajar.galat = bool(d.get("nyala")), 0
                saga.belajar.simpan()
                await saga.siarkan(saga.status())
            elif jenis == "sahabat":
                saga.sahabat.d["nyala"], saga.sahabat.gagal = bool(d.get("nyala")), 0
                saga.sahabat.simpan()
                await saga.siarkan(saga.status())
            elif jenis == "sentuh":
                await saga.tersentuh(d.get("apa"), d.get("suasana"))
            elif jenis == "rangkuman":
                saga.rangkum(diminta=True)
            elif jenis == "kabar" and saga.kabar:
                await saga.tanggapi("Kabar penting hari ini apa aja?", "Dia berkata: Kabar penting hari ini apa aja? Cuacanya gimana?")
            elif jenis == "nyanyi":
                saga.mulai_nyanyi(diminta=True)
            elif jenis == "potong":
                await saga.potong()
            elif jenis == "telinga":
                mode = d.get("mode")
                await saga.pasang_telinga(mode if mode in ("mati", "panggil", "bebas") else "bebas" if d.get("nyala") else "mati")
            elif jenis == "main":
                await saga.mulai_main(d.get("apa"))
            elif jenis == "tangan":
                await saga.adu_suit(d.get("tangan"))
            elif jenis == "bunyi":
                await saga.suruh_telinga(bisu=bool(d.get("nyala")))
            elif jenis == "panel":
                buka_halaman("?panel")
            elif jenis == "tidur":
                asyncio.get_running_loop().call_later(.2, _keluar)
            elif jenis == "dengar":
                saga.didengar = bool(d.get("nyala"))
            elif jenis == "pantau":
                saga.memantau = bool(d.get("nyala"))
                if not saga.memantau:
                    saga.aktivitas = None
                await saga.siarkan(saga.status())
    finally:
        saga.klien.discard(ws)
        await saga.di_dunia(ws, False)
        saga.didengar = False
        await saga.tampilkan_subtitel("")
    return ws


@web.middleware
async def jaga_inang(request, handler):  # nama parameter ditentukan aiohttp
    if request.headers.get("Host") not in INANG_SAH:
        raise web.HTTPForbidden(text="inang tidak dikenal")
    r = await handler(request)
    if not r.prepared:
        r.headers["Cache-Control"] = "no-cache"
    return r


def buat_app(setelan=None, pantau_nyala=True):
    app = web.Application(middlewares=[jaga_inang])
    saga = app[KUNCI] = Tsumii(setelan or baca_setelan())

    async def hidup(_):
        t = asyncio.create_task(saga.pantau_terus()) if pantau_nyala else None
        waktu = asyncio.create_task(saga.jaga_waktu()) if pantau_nyala else None

        async def pemanasan():
            try:
                await saga.otak.hangatkan()
            except OtakGagal as e:
                print(f"[otak] {e}")

        async def siapkan_suara():
            if saga.s["bahasa_suara"] == "ja":
                await saga.suara.mulai()
            saga.suara.diperiksa.set()
        if pantau_nyala and saga.kendali:
            asyncio.create_task(asyncio.to_thread(saga.kendali.muat))
        panas = asyncio.create_task(pemanasan()) if pantau_nyala else None
        suara = asyncio.create_task(siapkan_suara()) if pantau_nyala else None
        if pantau_nyala and saga.s["tampilan"] == "pojok":
            await saga.munculkan_badan()
        elif pantau_nyala:
            asyncio.get_running_loop().call_later(1, buka_halaman)
        yield
        for x in (t, waktu, panas, suara):
            if x:
                x.cancel()
        if saga.otak.penyegar:
            saga.otak.penyegar.cancel()
        if saga.harian.belum:
            saga.harian.simpan()
        await saga.pasang_telinga("mati")
        for x in (saga.menulis, saga.merenung, saga.memikirkan):
            if x:
                x.cancel()
        await saga.otak.tutup()
        await saga.suara.tutup()
        if saga.badan and saga.badan.returncode is None:
            saga.badan.terminate()
        if saga.subtitel and saga.subtitel.returncode is None:
            saga.subtitel.stdin.close()

    async def beranda(_):
        return web.FileResponse(AKAR / "web" / "index.html")

    async def pamit(_):
        for ws in list(saga.klien):         # sambungan yang masih terbuka menahan server sampai satu menit
            await ws.close()

    app.cleanup_ctx.append(hidup)
    app.on_shutdown.append(pamit)
    app.router.add_get("/", beranda)
    app.router.add_get("/ws", ws_masuk)
    app.router.add_static("/", AKAR / "web")
    return app


def main():
    with socket.socket() as s:
        if s.connect_ex(("127.0.0.1", PORT)) == 0:
            return                              # sudah bangun; cukup satu Tsumii
    if sys.stdout is None:                      # dijalankan tanpa jendela konsol
        try:
            (AKAR / "tsumii.log").replace(AKAR / "tsumii-lalu.log")     # sesi sebelumnya, untuk mencari sebab kalau ada yang aneh
        except OSError:
            pass
        sys.stdout = sys.stderr = open(AKAR / "tsumii.log", "w", encoding="utf-8", buffering=1)
    baca_env(AKAR / ".env")
    if awal.dari_awal():
        awal.tunggu_jaringan()
    print(f"Tsumii bangun di http://127.0.0.1:{PORT}  (Ctrl+C untuk menidurkannya)")
    web.run_app(buat_app(), host="127.0.0.1", port=PORT, print=None, shutdown_timeout=3)


if __name__ == "__main__":
    main()

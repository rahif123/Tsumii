"""Mulut Tsumii: teks menjadi audio.

Urutannya: ElevenLabs selama jatahnya ada, lalu AivisSpeech di laptop sendiri (tanpa jatah),
lalu suara stok Microsoft Edge bila keduanya tidak terpasang. Sekali Kanon ada, kalimat yang
tidak bisa dia ucapkan tampil sebagai subtitle saja, tidak pernah dibacakan orang lain.
"""
import asyncio
import hashlib
import json
import os
import re
import time
from pathlib import Path

import aiohttp
import edge_tts

from .badan import RUMPUN
from .mesin import Aivis
from .otak import AKAR, JEPANG, PEMBUKA, SERU, SOPAN

ALAMAT = "https://api.elevenlabs.io"
MENIPIS = 400           # sisa kredit saat mesin cadangan mulai disiapkan
LIBUR = 3600            # jatah habis: periksa ElevenLabs lagi tiap sekian detik
CUKUP = 120             # sisa kredit di bawah ini tidak cukup untuk satu jawaban utuh, jadi suaranya diganti sebelum mulai bicara
TUNGGU = 1              # detik, paling lama menunggu mesin Kanon menyala (bisa dua menit kalau RAM penuh). Lewat dari itu kalimatnya tampil tanpa suara
DIAM = b""              # sengaja tanpa suara: cukup subtitlenya
# Arahan akting untuk tiap ekspresi, dibaca model suara dan tidak diucapkan.
ARAHAN = {"kesal": "[annoyed]", "malu": "[flustered]", "senyum": "[playfully]", "tertawa": "[laughs]", "kaget": "[surprised]",
          "khawatir": "[gently]", "ngantuk": "[sleepily]"}

CELETUKAN = AKAR / ".cache-suara" / "celetukan.json"

# Gumaman pendek selagi berpikir. Direkam sekali, lalu diputar dari laptop tanpa menunggu jaringan.
GUMAM = [("んー……。", "Hmm..."), ("えっとね……。", "Gini, ya..."), ("そうねえ……。", "Gimana, ya..."),
         ("あのね……。", "Jadi gini..."), ("ん？そうね……。", "Hm? Iya, ya...")]

# Reaksi seketika saat disentuh: (ucapan, subtitle, ekspresi). Direkam sekali juga, jadi tidak menunggu Claude.
SERUAN = {
    "bangun": [("ん……もう朝？　……べ、別に、待ってたわけじゃないから。", "Hm... udah pagi? ...B-bukannya aku nungguin kamu, ya.", "ngantuk"),
               ("あ、来たのね。……遅いじゃない。", "Oh, kamu datang. ...Lama banget.", "malu"),
               ("ふわぁ……急に起こさないでよ、もう。", "Hoaam... jangan bangunin aku mendadak, dong.", "ngantuk")],
    "siap": [("あ、あー。……よし、声、出るようになったわ。", "Ah, aa. ...Oke, suaraku udah keluar.", "senyum")],
    "elus": [("ちょっ……な、なに撫でてるのよ。", "H-hei... ngapain ngelus-ngelus!", "malu"),
             ("べ、別に嬉しくなんかないから。", "B-bukannya aku senang, ya.", "malu"),
             ("も、もうちょっとだけなら……。", "K-kalau sebentar lagi sih... boleh.", "malu")],
    "goda": [("もう、しつこい！", "Iih, usil banget!", "kesal"), ("つつかないでってば！", "Dibilang jangan dicolek-colek!", "kesal"),
             ("ふん、もう知らない！", "Hmph, terserah deh!", "kesal")],
    "pusing": [("目が、回る……。", "Kepalaku... muter-muter...", "khawatir"), ("投げないでよ、ばか！", "Jangan dilempar, dong!", "kesal")],
    "nyanyi": [("な、なによ、聴いてたの？", "A-apa? Kamu dengerin?!", "malu"), ("べ、別に練習してたわけじゃないから。", "B-bukannya aku latihan, ya.", "malu"),
               ("ふふん、うまいでしょ。", "Hehe. Bagus, kan?", "senyum")],
    "tolak": [("今さら撫でても、許さないんだから。", "Baru sekarang ngelus? Belum kumaafin.", "kesal"), ("さわらないで。まだ怒ってるの。", "Jangan pegang. Aku masih marah.", "kesal")],
    "ngambek": [("もういい。話しかけないで。", "Udah, cukup. Jangan ajak aku ngomong.", "cemberut"), ("本気で怒ってるんだからね。", "Aku beneran marah, tau.", "kesal"), ("謝るまで、許さないから。", "Nggak kumaafin sebelum kamu minta maaf.", "cemberut")],
    "luluh": [("……しょうがないわね。今回だけよ。", "...Ya udah deh. Kali ini aja, ya.", "malu"), ("もう怒ってない。……次はないからね。", "Aku udah nggak marah. ...Tapi jangan diulangi.", "malu")],
    "intip": [("ひゃっ、見つかった！", "Hyaa, ketahuan!", "kaget"), ("み、見てないわよ！", "A-aku nggak ngintip, kok!", "malu")],
    "panggil": [("なに？", "Apa?", "netral"), ("ん、呼んだ？", "Hm, manggil aku?", "kaget"), ("なによ、聞いてるわよ。", "Apa sih, aku dengerin kok.", "senyum"),
                ("べ、別に、待ってたわけじゃないから。なに？", "B-bukannya aku nungguin dipanggil. Apa?", "malu")],
    "tipis": [("ちょっと、電池へってるわよ。", "Hei, baterainya udah tipis.", "khawatir"), ("ねえ、充電したら？お腹すいてきたの。", "Eh, dicas dong. Aku mulai lapar nih.", "khawatir")],
    "kritis": [("ま、待って、電池なくなる！早く充電して！", "T-tunggu, baterainya mau habis! Cepetan cas!", "kaget"),
               ("消えちゃうってば！充電器、早く！", "Nanti aku mati, tau! Charger-nya, cepet!", "kaget")],
    "cabut": [("あ、抜いたわね。", "Ah, dicabut.", "netral"), ("ちょっと、私のごはん！", "Hei, itu makananku!", "kesal")],
    "colok": [("ふぅ……生き返った。", "Fiuh... hidup lagi.", "senyum"), ("ありがと。……べ、別に感謝してないけど。", "Makasih. ...B-bukannya aku berterima kasih, ya.", "malu")],
    "putus": [("あれ？ネット、切れてない？", "Lho? Internetnya putus, ya?", "kaget"), ("ちょっと、ネットどこ行ったのよ。", "Hei, internetnya ke mana?", "khawatir")],
    "sambung": [("あ、ネット戻ってきた。", "Ah, internetnya balik.", "senyum"), ("やっと繋がった。遅いのよ、もう。", "Akhirnya nyambung. Lama banget sih.", "kesal")],
    "unduhan": [("ダウンロード、終わったわよ。", "Unduhannya udah selesai, tuh.", "netral"), ("はい、届いたわよ。感謝しなさい。", "Nih, udah sampai. Bilang makasih.", "senyum")],
    "usb": [("ん？何か挿した？", "Hm? Kamu nyolok sesuatu?", "kaget"), ("変なもの挿さないでよね。", "Jangan nyolok yang aneh-aneh, ya.", "kesal")],
    "buka": [("はい、開けたわよ。", "Nih, udah kubuka.", "senyum"), ("それくらい自分で開けなさいよ。……ほら。", "Segitu aja buka sendiri dong. ...Nih.", "kesal")],
    "buka_kaku": [("はい、開けました。", "Ini, sudah kubuka.", "netral")],
    "buka_dekat": [("言うと思った。はい、どうぞ。", "Udah kuduga. Nih, silakan.", "senyum")],
    "tutup": [("はい、閉めたわよ。", "Nih, udah kututup.", "netral"), ("片付けといたわよ。感謝しなさい。", "Udah kuberesin. Bilang makasih.", "senyum")],
    "atur": [("はい、これでいい？", "Nih, udah pas?", "netral"), ("はいはい、やっといたわよ。", "Iya, iya, udah kukerjain.", "senyum")],
    "belum_tutup": [("まだ開いてるわよ。自分で見てみて。", "Masih kebuka, tuh. Coba kamu lihat sendiri.", "khawatir")],
    "kendali_gagal": [("そんなの、見つからないわよ。", "Nggak ketemu, tuh.", "khawatir"), ("え、どこにもないんだけど。", "Eh, nggak ada di mana-mana.", "kaget")],
    "yakin": [("本当にいいの？ちゃんと保存した？", "Yakin? Udah disimpan semua? Bilang iya dulu.", "khawatir")],
    "daya": [("三十秒後よ。やめるなら今のうち。", "30 detik lagi, ya. Kalau batal, bilang sekarang.", "khawatir")],
    "daya_batal": [("ふぅ、びっくりさせないでよ。", "Fiuh, jangan bikin kaget dong.", "senyum")],
    "diari": [("ちょっ、み、見ないでよ！", "H-hei, jangan dibaca!", "malu"), ("そ、それは私の日記！返して！", "I-itu buku harianku! Balikin!", "kaget")],
    "suit": [("最初はグー！じゃんけん……。", "Awalnya batu! Jan-ken...", "senyum"), ("いいわよ、負けないから。じゃんけん……。", "Boleh, aku nggak bakal kalah. Jan-ken...", "senyum")],
    "suit_menang": [("ふふん、私の勝ち！", "Hehe, aku menang!", "tertawa"), ("弱いわね。もう一回やる？", "Lemah. Mau sekali lagi?", "senyum")],
    "suit_kalah": [("うそ、負けた！？もう一回！", "Bohong, aku kalah?! Sekali lagi!", "kaget"), ("い、今のは練習だから！", "Y-yang barusan cuma latihan!", "malu")],
    "suit_seri": [("あいこね。もう一回！", "Seri. Sekali lagi!", "senyum"), ("ま、真似しないでよ。", "J-jangan ikut-ikutan, dong.", "malu")],
    "suit_batal": [("なに、やらないの？", "Apa, nggak jadi?", "kesal")],
    "bola": [("ボール！？……べ、別に遊びたいわけじゃないけど。", "Bola?! ...B-bukannya aku pengen main, ya.", "senyum"), ("ほら、投げて投げて！", "Ayo, lempar, lempar!", "tertawa")],
    "bola_selesai": [("はぁ、疲れた……。ちょっとだけ楽しかった。", "Hah, capek... Lumayan seru sih.", "malu"), ("もう走れない……休憩！", "Udah nggak kuat lari... istirahat!", "ngantuk")],
    # Menurut keakraban: "_kaku" menggantikan yang biasa selagi canggung, "_dekat" menambahnya sejak kalian terbiasa.
    "bangun_kaku": [("あ……こんにちは。今日も、来たんですね。", "Ah... halo. Hari ini datang juga, ya.", "malu"), ("お、おはようございます。……えっと、よろしく。", "S-selamat datang. ...Anu, mohon bantuannya.", "malu")],
    "panggil_kaku": [("は、はい。何か用ですか？", "I-iya. Ada perlu apa?", "kaget"), ("えっと……私、ですか？", "Anu... aku, ya?", "malu")],
    "elus_kaku": [("えっ……あの、急に触らないでください。", "Eh... anu, jangan pegang tiba-tiba, ya.", "malu"), ("な、何ですか、いきなり。", "A-ada apa ini, tiba-tiba.", "kaget")],
    "goda_kaku": [("や、やめてください。", "T-tolong jangan begitu.", "khawatir"), ("あの……怒りますよ？", "Anu... aku bisa marah, lho?", "kesal")],
    "bangun_dekat": [("おかえり。……今の、聞かなかったことにして。", "Selamat datang kembali. ...Yang barusan, anggap nggak dengar.", "malu"),
                     ("やっと来た！話したいこと、いっぱいあるんだから。", "Akhirnya datang! Banyak yang mau kuceritain, tau.", "tertawa")],
    "panggil_dekat": [("はいはい、今度は何？", "Iya, iya. Sekarang apa lagi?", "senyum"), ("ちょうど、呼ばれる気がしてた。", "Pas banget, aku udah ngerasa bakal dipanggil.", "senyum")],
    "elus_dekat": [("……もう、好きにすれば？", "...Ya udah, terserah kamu deh.", "malu"), ("そこ、もうちょっと右。", "Situ, agak ke kanan dikit.", "senyum")],
    "goda_dekat": [("またそれ？ほんと、飽きないわね。", "Itu lagi? Nggak ada bosennya ya kamu.", "kesal"), ("はいはい、構ってほしいのね。", "Iya, iya, lagi minta ditemenin, ya.", "senyum")],
    "jatuh": [("きゃっ！", "Kyaa!", "kaget"), ("ちょっと、動かさないで！", "Hei, jendelanya jangan digeser!", "kesal")],
}


def baca_env(berkas):
    """Muat .env sederhana tanpa menimpa yang sudah ada di lingkungan."""
    berkas = Path(berkas)
    if not berkas.exists():
        return
    for baris in berkas.read_text("utf-8-sig").splitlines():
        kunci, ada, nilai = baris.partition("=")
        if ada and not kunci.lstrip().startswith("#"):
            os.environ.setdefault(kunci.strip(), nilai.strip().strip("\"'"))


def kalimat_jadi(teks, selesai=False, minimal=22, awal=True):
    """Ambil kalimat yang sudah utuh dari teks yang masih mengalir: (daftar, sisa).

    Kalimat pertama boleh pendek supaya Tsumii cepat mulai bicara; berikutnya
    digabung bila terlalu pendek agar nadanya tidak terpotong-potong.
    """
    hasil, mulai = [], 0
    for m in re.finditer(r"[.!?\u2026]+[\"')]*(?=\s)", teks):
        batas = 4 if awal and not hasil else minimal
        if len(teks[mulai:m.end()].strip()) >= batas:
            hasil.append(teks[mulai:m.end()].strip())
            mulai = m.end()
    sisa = teks[mulai:]
    if selesai and sisa.strip():
        hasil.append(sisa.strip())
        sisa = ""
    return hasil, sisa


def _polos(teks):
    return re.sub(r"\s+", "", teks).replace("!", "！").replace("?", "？")


# Seruan berhuruf Latin yang kalau dibaca apa adanya jadi dieja ("Hmph" = "eichi emu pi eichi").
LATIN = ((re.compile(r"(?i)(?<![a-z])hmph(?![a-z])"), "ふん"), (re.compile(r"(?i)(?<![a-z])h+m+(?![a-z])"), "んー"), (re.compile(r"(?i)(?<![a-z])(?:ok|oke|okay)(?![a-z])"), "オーケー"))


def bacaan(teks):
    """Yang bisa dibaca Kanon. Kosong bila tidak ada bunyinya, atau kalimatnya terlanjur bahasa Indonesia: bacaannya jadi kacau."""
    for pola, ganti in LATIN:
        teks = pola.sub(ganti, teks)
    if JEPANG.search(teks):
        return teks
    kata = re.findall(r"[^\W_]+", teks)
    return teks if 1 <= len(kata) <= 2 else ""


class Suara:
    def __init__(self, setelan, alamat=ALAMAT):
        self.s, self.alamat = setelan, alamat
        self.kunci = os.environ.get("ELEVENLABS_API_KEY", "")
        self.id = setelan.get("suara_elevenlabs", "")
        self.sesi = None
        self.pemanas = None
        self.jatah = asyncio.Semaphore(2)   # paket gratis: paling banyak 2 suara sekaligus
        self.libur_sampai = 0   # jatah habis atau kunci ditolak: jangan mencoba dulu
        self.habis = False      # jatahnya habis, dan belum terbukti terisi lagi
        self.pemeriksa = self.pembangun = None
        self.diperiksa = asyncio.Event()        # sumber suaranya sudah ditentukan
        self.sisa = None        # kredit ElevenLabs, None bila tidak diketahui
        self.aivis = Aivis(setelan.get("suara_aivis", ""), setelan.get("aivis_exe", ""))
        self.saat_siap = None   # dipanggil begitu mesin cadangannya bisa bersuara
        self.cadangan = None    # tugas penyalaan mesin cadangan
        self.gumam = {}         # sumber suara: [(ucapan, subtitle, audio)]
        self.pendek = {}        # kalimat pendek -> audio Kanon: pembuka yang direkam, ditambah yang sempat terucap
        self.seruan = {}        # sumber suara: {kejadian: [(ucapan, subtitle, ekspresi, audio)]}

    @property
    def utama(self):
        return bool(self.kunci and self.id and not self.habis and time.monotonic() >= self.libur_sampai)

    @property
    def kanon(self):
        """Kanon ada di laptop ini, walau mungkin sedang mati. Kalau ada, suara orang lain tidak pernah menggantikannya."""
        return bool(self.aivis.siap or self.gumam.get("aivis"))

    @property
    def sumber(self):
        menyala = self.cadangan is not None and not self.cadangan.done()       # sebentar lagi siap, dan rekamannya sudah ada
        return "elevenlabs" if self.utama else "aivis" if self.aivis.siap or menyala and self.gumam.get("aivis") else "edge"

    async def mulai(self):
        """Saat server menyala: periksa jatah, lalu siapkan gumaman dan (bila perlu) mesin cadangan."""
        await self.rekam_semua("aivis", hanya_cache=True)
        if self.utama:
            await self.periksa_jatah()
        if self.sisa is None or self.sisa < MENIPIS:
            self.siapkan_cadangan()
        self.diperiksa.set()
        if self.utama:
            await self.rekam_semua("elevenlabs")

    async def periksa_jatah(self):
        try:
            async with self._sesi().get(f"{self.alamat}/v1/user/subscription", headers={"xi-api-key": self.kunci},
                                        timeout=aiohttp.ClientTimeout(total=8)) as r:
                r.raise_for_status()
                d = await r.json()
                self.sisa = d["character_limit"] - d["character_count"]
                self.habis = self.sisa < CUKUP
                print(f"[suara] sisa jatah ElevenLabs: {self.sisa} kredit")
        except (aiohttp.ClientError, asyncio.TimeoutError, KeyError) as e:
            print(f"[suara] sisa jatah tidak terbaca ({type(e).__name__}), mesin cadangan disiapkan")
        if self.habis:
            self.libur_sampai = time.monotonic() + LIBUR

    async def _tunggu_cadangan(self):
        """Mesin cadangan sedang menyala: lebih baik telat sedikit daripada suaranya berganti orang."""
        batas = time.monotonic() + TUNGGU
        while not self.aivis.siap and self.cadangan and not self.cadangan.done() and time.monotonic() < batas:
            await asyncio.sleep(.1)
        return self.aivis.siap

    def siapkan_cadangan(self):
        if not self.aivis.siap and (self.cadangan is None or self.cadangan.done()):
            self.cadangan = asyncio.create_task(self._nyalakan_cadangan())

    async def _nyalakan_cadangan(self):
        try:
            if await self.aivis.nyalakan():
                print(f"[suara] mesin cadangan siap: AivisSpeech {self.aivis.nama}")
                await self.rekam_semua("aivis")
                if self.saat_siap:
                    await self.saat_siap()
        except Exception as e:
            print(f"[suara] mesin cadangan gagal: {type(e).__name__}: {e}")

    def _sesi(self):
        if self.sesi is None:
            self.sesi = aiohttp.ClientSession(connector=aiohttp.TCPConnector(keepalive_timeout=60))
        return self.sesi

    def siapkan(self):
        """Buka sambungan selagi Claude masih berpikir, supaya kalimat pertama tidak menunggu TLS atau kartu grafis."""
        if not self.utama and (self.pembangun is None or self.pembangun.done()):
            self.pembangun = asyncio.create_task(self.aivis.hangatkan())
        if self.utama and (self.pemanas is None or self.pemanas.done()):
            self.pemanas = asyncio.create_task(self._hangatkan())
        elif self.habis and time.monotonic() >= self.libur_sampai and (self.pemeriksa is None or self.pemeriksa.done()):
            self.pemeriksa = asyncio.create_task(self.periksa_jatah())      # mungkin sudah terisi lagi; suaranya baru kembali kalau terbukti

    async def _hangatkan(self):
        try:
            async with self._sesi().head(self.alamat, timeout=aiohttp.ClientTimeout(total=3)) as r:
                await r.read()
        except (aiohttp.ClientError, asyncio.TimeoutError):
            pass                # hanya pemanasan; galat sungguhan muncul saat bicara

    async def tutup(self):
        for tugas in (self.pemanas, self.pemeriksa, self.pembangun):
            if tugas:
                tugas.cancel()
        if self.cadangan:
            self.cadangan.cancel()
        await self.aivis.tutup()
        if self.sesi:
            await self.sesi.close()

    async def rekam_semua(self, sumber, hanya_cache=False):
        self.gumam[sumber] = await self.rekam_gumam(sumber=sumber, hanya_cache=hanya_cache)
        if sumber == "aivis":
            for ekspresi, isi in (*PEMBUKA.items(), ("netral", SOPAN), *((e, u) for u, e in SERU.items())):
                self.pendek |= {_polos(u): mp3 for u, _, mp3 in await self.rekam_gumam(sumber=sumber, daftar=[(u, "", ekspresi) for u in isi.split()], hanya_cache=hanya_cache)}
            try:
                for u, ekspresi in json.loads(CELETUKAN.read_text("utf-8")) if CELETUKAN.exists() else ():
                    if (b := self._berkas(sumber, u, ekspresi)).exists() and b.stat().st_size > 1000:
                        self.pendek.setdefault(_polos(u), b.read_bytes())
            except (OSError, ValueError, TypeError):
                pass
        for apa, daftar in SERUAN.items():
            jadi = await self.rekam_gumam(sumber=sumber, daftar=daftar, hanya_cache=hanya_cache)
            raut = {u: e for u, _, e in daftar}
            self.seruan.setdefault(sumber, {})[apa] = [(u, t, raut[u], mp3) for u, t, mp3 in jadi]

    def _berkas(self, sumber, ucapan, ekspresi, folder=None):
        sidik = f"aivis|{self.aivis.nama}|{ucapan}" if sumber == "aivis" else f"{self.id}|{self.s.get('model_elevenlabs')}|{self.s.get('kestabilan_suara')}|{ucapan}"
        sidik += "" if ekspresi == "netral" else f"|{ekspresi}"
        return (folder or CELETUKAN.parent) / (hashlib.sha256(sidik.encode()).hexdigest()[:20] + ".mp3")

    async def rekam_gumam(self, folder=None, sumber="elevenlabs", daftar=GUMAM, hanya_cache=False):
        """[(ucapan, subtitle, audio)] dari cache; yang belum ada dibuat sekali saja."""
        hasil = []
        for ucapan, subtitle, *ekspresi in daftar:
            ekspresi = ekspresi[0] if ekspresi else "netral"
            berkas = self._berkas(sumber, ucapan, ekspresi, folder)
            try:
                if not berkas.exists():
                    if hanya_cache:
                        continue
                    if sumber == "aivis":
                        mp3 = await self.aivis.ucapkan(ucapan, ekspresi)
                    else:
                        async with self.jatah:
                            mp3 = await asyncio.wait_for(self._elevenlabs(ucapan, ekspresi), 10)
                    berkas.parent.mkdir(exist_ok=True)
                    berkas.write_bytes(mp3)
                hasil.append((ucapan, subtitle, berkas.read_bytes()))
            except Exception as e:
                print(f"[suara] rekaman dilewati: {type(e).__name__}: {e}")
                break
        return hasil

    async def ucapkan(self, teks, ekspresi="netral"):
        """Audio (bytes), DIAM bila Kanon ada tapi belum bisa bersuara, atau None bila semua gagal; halaman lalu memakai suara browser."""
        ekspresi = RUMPUN.get(ekspresi, ekspresi)
        if self.utama:
            try:
                async with self.jatah:      # antre di luar batas waktu; urutannya sesuai kalimat
                    if not self.utama:
                        raise RuntimeError("jatah baru saja habis")
                    return await asyncio.wait_for(self._elevenlabs(teks, ekspresi), 10)
            except Exception as e:
                print(f"[suara] ElevenLabs gagal, pindah ke cadangan: {type(e).__name__}: {e}")
                self.siapkan_cadangan()
        else:
            self.siapkan_cadangan()
        asli, jepang = teks, self.s.get("bahasa_suara", "ja") == "ja"
        if jepang and self.kanon and not (teks := bacaan(teks)):
            print("[suara] kalimat tanpa ucapan Jepang: tampil tanpa suara")
            return DIAM
        if not self.utama:
            if self.sumber == "aivis" and (mp3 := self.pendek.get(_polos(teks))):       # kalau lanjutannya bukan Kanon, pembukanya juga jangan
                return mp3
        for coba in (1, 2) if JEPANG.search(teks) or jepang and self.kanon else ():
            if not await self._tunggu_cadangan():
                if self.cadangan and not self.cadangan.done():
                    print("[suara] mesin Kanon belum siap: kalimat ini tampil tanpa suara")
                    return DIAM
                break
            try:
                mp3 = await self.aivis.ucapkan(teks, ekspresi)
                if len(teks) <= 12 and len(self.pendek) < 400:
                    self.pendek[_polos(teks)] = mp3
                    self._simpan_pendek(teks, ekspresi)
                return mp3
            except aiohttp.ClientConnectionError as e:      # mesinnya mati di luar kendali kita: nyalakan lagi, lalu ulangi
                print(f"[suara] AivisSpeech mati ({type(e).__name__}), dinyalakan lagi")
                self.aivis.gaya = None
                self.siapkan_cadangan()
            except Exception as e:
                print(f"[suara] AivisSpeech gagal, kalimat ini tampil tanpa suara: {type(e).__name__}: {e}")
                return DIAM
        if jepang and self.kanon:
            print("[suara] mesin Kanon tidak bisa menyala: kalimat ini tampil tanpa suara")
            return DIAM
        try:
            print("[suara] Kanon tidak terpasang, memakai suara Microsoft Edge")
            return await asyncio.wait_for(self._edge(asli), 12) or None
        except Exception as e:
            print(f"[suara] Edge gagal, pakai suara browser: {type(e).__name__}: {e}")
            return None

    def _simpan_pendek(self, teks, ekspresi):
        """Celetukan yang pernah terucap diingat, jadi besok langsung terdengar juga."""
        try:
            CELETUKAN.parent.mkdir(exist_ok=True)
            isi = json.loads(CELETUKAN.read_text("utf-8")) if CELETUKAN.exists() else []
            CELETUKAN.write_text(json.dumps([*(x for x in isi if x[0] != teks), [teks, ekspresi]][-200:], ensure_ascii=False), "utf-8")
            self._berkas("aivis", teks, ekspresi).write_bytes(self.pendek[_polos(teks)])
        except (OSError, ValueError, TypeError, IndexError):
            pass

    async def _elevenlabs(self, teks, ekspresi):
        isi = {"text": f"{ARAHAN.get(ekspresi, '')} {teks}".strip(), "language_code": "ja" if JEPANG.search(teks) else "id",
               "model_id": self.s.get("model_elevenlabs", "eleven_v4_turbo"),
               "voice_settings": {"stability": self.s.get("kestabilan_suara", 0.2), "similarity_boost": 1.0}}
        async with self._sesi().post(
                f"{self.alamat}/v1/text-to-speech/{self.id}/stream", json=isi,
                params={"output_format": "mp3_44100_128"}, headers={"xi-api-key": self.kunci}) as r:
            if r.status != 200:
                pesan = (await r.text())[:200]
                if r.status in (401, 402, 403) or "quota" in pesan:
                    self.libur_sampai, self.sisa = time.monotonic() + LIBUR, 0
                    self.habis = True
                raise RuntimeError(f"{r.status} {pesan}")
            if self.sisa is not None:
                self.sisa -= int(r.headers.get("character-cost", 0))
                if self.sisa < MENIPIS:
                    self.siapkan_cadangan()
                if self.sisa < CUKUP and self.aivis.siap:
                    self.habis, self.libur_sampai = True, time.monotonic() + LIBUR
            return await r.read() or None

    async def _edge(self, teks):
        potongan = bytearray()
        async for p in edge_tts.Communicate(teks, self.s["suara_jepang" if JEPANG.search(teks) else "suara"], pitch=self.s["nada"],
                                            rate=self.s["tempo"]).stream():
            if p["type"] == "audio":
                potongan += p["data"]
        return bytes(potongan)

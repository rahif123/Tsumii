"""Dunia Tsumii (web/dunia.html): tempat tinggal 3D-nya sendiri, dan dia terlihat hidup di sana.

Badannya bereaksi seketika di halaman itu, tanpa Claude. Yang diatur di sini: siapa yang sedang bersuara (dunia atau badan
di desktop), apa yang diketahui Claude tentang keadaannya di sana, kapan dia berkomentar, dan perintah @gerak miliknya.
"""
import random
import re
import time

from .bangunan import TEMPAT

LAKU = {"buku": "membaca buku di bawah pohon", "teh": "minum teh", "musik": "mendengarkan piringan hitam sambil bergoyang", "boneka": "bermain dengan boneka kucing", "rebah": "rebahan",
        "tidur": "tidur di tenda", "kolam": "berjongkok melihat ikan", "ayunan": "main ayunan", "teropong": "mengintip teropong", "langit": "mendongak memandangi langit",
        "batu": "melompati batu-batu kolam", "kupu": "mengejar kupu-kupu", "sembunyi": "bersembunyi di balik pohon", "ngambek": "duduk membelakanginya karena sebal", "menjauh": "menjauh darinya",
        "kantuk": "terkantuk-kantuk", "tengok": "berjongkok memeriksa sesuatu di tanah", "dekati": "menghampirinya", "jalan": "jalan-jalan", "berputar": "berputar-putar", "regang": "meregangkan badan",
        "gambar": "menggambar sesuatu yang baru untuk duniamu dengan pensil", "buatan": "menikmati buatanmu sendiri", "tonton": "menemaninya menggambar di duniamu",
        "hapus": "diam-diam menghapus barang buatannya", "pindah": "memindahkan barang sesuka hatimu", "cari": "mencari barangmu yang hilang", "diam": "berdiri santai"}
KE_BADAN = {"buku": "buku", "teh": "teh", "musik": "musik", "boneka": "boneka", "rebah": "rebah", "tidur": "tidur", "jalan": "jalan", "sembunyi": "intip"} | {
    k: k for k in ("kolam", "ayunan", "teropong", "langit", "batu", "kupu", "gambar", "buatan")}
GERAK = ("dekati", "menjauh", "lompat", "putar", "regang", "angguk", "geleng", "miring", "lambai", "tunjuk", "sentuh", "mundur", "hentak", "mengintip", "sembunyi_muka")
EMOTE = ("?", "!", "...", "hati", "nada", "marah", "keringat")
KENAL = {*GERAK, *EMOTE, *LAKU, "tenda", "pohon"}
MASUK = re.compile(r"\b(?:masuk|buka\w*|lihat|liat|main|pergi|pindah|ajak|tunjuk\w*)\b.{0,18}\bdunia(?:mu|nya| ?kamu| ?lu| ?lo| ?tsumi+)\b", re.I)
SUARA = {"gumam", "ucap", "lanjut", "tulis", "selesai", "diam", "mikir", "galat", "lakukan", "gerak", "melihat"}
# (yang terjadi, selalu dikomentari?). Badannya sudah bereaksi lebih dulu; ini hanya bahan untuk kata-katanya.
# Nama proyek dikutip dari obrolan, jadi tanpa ini kadang ikut masuk ke kalimat Jepangnya.
DI_JEPANG = " Di bagian Jepang, sebut nama proyek dan barangnya dalam bahasa Jepang."
KEJADIAN = {
    "masuk": ("Dia baru saja masuk ke duniamu dan melihatmu di sini. Sambut dengan gengsimu.", True),
    "ketahuan": ("Kamu ketiduran, lalu dia muncul dan kamu tersentak bangun. Mengelak: kamu tidak tidur, kok.", True),
    "dicolek_terus": ("Dia mencolekmu berkali-kali. Kamu menghentak dan sekarang menjauh karena sebal. Protes.", True),
    "bersin": ("Kamu baru saja bersin keras di depannya. Tutupi rasa malumu.", False),
    "kupu": ("Seekor kupu-kupu hinggap di kepalamu dan kamu menahan diri supaya tidak bergerak.", False),
    "ikan": ("Seekor ikan di kolammu tiba-tiba melompat tinggi. Kamu sempat kaget, lalu senang melihatnya.", False),
    "hujan": ("Hujan mulai turun di duniamu. Kamu sedang mendongak melihatnya.", False),
    "pelangi": ("Hujan di duniamu berhenti dan muncul pelangi. Kamu mau dia ikut melihatnya.", True),
    "ditunjuk": ("Dia mengetuk satu titik di tanah duniamu. Kamu mendatangi dan memeriksanya, tapi tidak menemukan apa-apa di situ.", False),
    "ingin": ("Barusan kamu tiba-tiba ingin punya ini di duniamu: {nama}. Alasanmu: {alasan} Kamu mengambil pensil dan mulai menggambarnya sekarang. Gumamkan keinginanmu itu, jangan menjelaskan panjang.", True),
    "ingin_usul": ("Kamu mulai menggambar {nama}, yang dia usulkan tadi. Yang ada di pikiranmu: {alasan} Kamu mengambil pensil dan mulai sekarang. Gengsi sedikit.", True),
    "jadi": ("Kamu baru saja selesai menggambar {nama} di duniamu, dan sekarang benda itu nyata di sana. Alasanmu membuatnya: {alasan} Pamerkan dengan gengsimu.", True),
    "ganti": ("Kamu menghapus {nama} yang lama dan sekarang menggambarnya ulang dengan bentuk yang lebih kamu sukai. Alasanmu: {alasan}", True),
    "bongkar": ("Kamu baru saja menghapus {nama} buatanmu sendiri dari duniamu. Alasanmu: {alasan}", True),
    "buatan": ("Dia menunjuk {nama}, buatanmu sendiri di duniamu. Alasanmu membuatnya: {alasan} Tanggapi: ceritakan satu hal kecil tentang benda itu.", True),
    "buatannya": ("Dia menunjuk {nama}, yang dia buat sendiri di duniamu. Tanggapi benda itu dengan satu hal kecil.", True),
    "ditaruh": ("Dia memakai kuasanya: menaruh {nama} di duniamu, begitu saja, tanpa bertanya. Tanggapi sekilas: protes letaknya, pura-pura tidak peduli, atau bilang mau kamu apakan.", False),
    "digeser": ("Dia memindahkan {nama} buatanmu ke tempat lain di duniamu. Tanggapi sekilas.", False),
    "dihapusnya": ("Dia menghapus {nama}, buatanmu sendiri, dari duniamu. Alasanmu dulu membuatnya: {alasan} Dia memang boleh, dan bisa mengembalikannya. Protes dengan gayamu, tanpa membuatnya merasa bersalah.", True),
    "menghapus": ("Karena jahil, kamu baru saja menghapus {nama} yang dia buat di duniamu, di depan matanya, dan kamu puas sekali. Kamu masih ingat bentuknya, jadi bisa kembali kalau dia memintanya. Goda dia atau pura-pura tidak bersalah. Jangan menghina buatannya.", True),
    "memindah": ("Kamu baru saja mengangkat {nama} milik dia dan memindahkannya ke dekat {tujuan}, tanpa bertanya, karena menurut seleramu lebih cocok di situ. Beri satu alasan seleramu yang khas kamu.", True),
    "kepergok": ("Kamu sedang diam-diam mengusik {nama} buatannya, lalu dia memergokimu. Benda itu tidak jadi kamu apa-apakan. Mengelak dengan panik dan gengsi.", True),
    "hilang": ("Kamu mau memakai {barang}, tapi tidak ada di tempatnya! Tadi masih ada. Kamu bingung dan mulai mencarinya. Gumamkan saja, jangan langsung menuduh.", True),
    "curiga": ("Kamu sudah mencari {barang} ke beberapa tempat dan tidak ketemu. Sekarang kamu menghampiri dia dengan mata menyipit: cuma ada kalian berdua di sini. Tanyai dia, apakah dia yang menyembunyikannya.", True),
    "tertipu": ("Kamu lari memeriksa {tempat} karena petunjuk dia, dan {barang} tidak ada di situ. Kamu ditipu. Protes.", True),
    "ketemu": ("Kamu menemukan {barang} di dekat {tempat}! {bagaimana} Kamu memeluknya dan membawanya pulang. Lega, tapi omeli dia dulu dengan gengsimu. Barang tidak bisa berjalan sendiri.{balas}", True),
    "dikembalikan": ("Dia mengembalikan {barang} yang tadi disembunyikannya. Lega, tapi gengsi: omeli sebentar.", True),
    "ketangkap": ("Dia mencoba mengambil {barang} di depan matamu, dan kamu langsung memergokinya. Barangnya tidak jadi diambil. Tegur dengan curiga.", True),
    "membalas": ("Ini balasanmu karena tadi dia menyembunyikan {barang}: kamu baru saja {ulah}. Sekarang kalian impas. Umumkan dengan puas. Barangnya bisa kembali kalau dia memintanya; jangan menghina buatannya.", True),
    "mengajak": ("Kamu ingin membangun {proyek} di duniamu, tapi berdua dengan dia, pelan-pelan beberapa hari. Bagianmu: {milikku}. Bagian dia: {miliknya}. Ajak dia sekarang: satu pertanyaan jelas yang menyebut {proyek} dan bertanya apakah dia mau membuatnya bersamamu. Gengsi: seolah kamu cuma butuh tenaga tambahan." + DI_JEPANG, True),
    "proyek_mulai": ("Kalian sepakat membangun {proyek} bersama di duniamu selama beberapa hari. Bagianmu: {milikku}. Bagian dia: {miliknya}. Kamu baru saja menggambar lingkaran kapur di tanah sebagai tempatnya. Semangat, tapi tutupi dengan gengsi." + DI_JEPANG, True),
    "proyek_bagiannya": ("Dia baru saja memasang {bagian} di {proyek} kalian, salah satu bagiannya. {sisa} Akui kerjanya sedikit, dengan gengsimu." + DI_JEPANG, True),
    "proyek_jadi": ("{proyek} yang kamu dan dia bangun bersama {lama} akhirnya selesai! Bagianmu: {milikku}. Bagian dia: {miliknya}. Rayakan berdua. Kamu bangga dan agak malu mengakuinya." + DI_JEPANG, True),
    "iseng": ("Kamu sedang asyik sendiri di duniamu dan dia melihatmu dari jendela. Putuskan sendiri: cukup @gerak tanpa ucapan, atau bergerak sambil menggumamkan satu hal kecil "
              "tentang yang sedang kamu lakukan, lihat, atau pikirkan.", True)}

BARANGNYA = {k for k, (teks, _) in KEJADIAN.items() if "{barang}" in teks}      # tentang barangnya yang disembunyikan (sembunyi.py)
BERBENDA = {k for k, (teks, _) in KEJADIAN.items() if "{nama}" in teks or "{proyek}" in teks} | BARANGNYA        # tentang buatannya; hanya "buatan" yang boleh datang dari halamannya
SEKILAS = {"ditaruh", "digeser"}        # pengguna bisa melakukannya berkali-kali berturut-turut, jadi tidak selalu dikomentari


def pilih_gerak(isi, bangunan=None):
    """'dekati, miring, terbang' -> yang dikenal saja, paling banyak empat. Nama buatannya menjadi nomornya: 'taman bunga' -> 'b3'."""
    hasil = []
    for x in (y.strip(" .").lower() for y in re.split(r"[,;>]|->", isi)):
        if x in KENAL:
            hasil.append(x)
        elif bangunan and (b := bangunan.bernama(x)):
            hasil.append(f"b{b['id']}")
    return hasil[:4]


class Dunia:
    JEDA, SEJAM = 22, 30                    # detik antarkomentar; komentar sejam yang membutuhkan Claude

    def __init__(self, jam=time.monotonic, acak=random, bangunan=None, gambaran=None, sembunyi=None, proyek=None):
        self.sembunyi, self.proyek = sembunyi, proyek
        self.jam, self.acak, self.ws, self.bangunan, self.benda, self.gambaran = jam, acak, None, bangunan, None, gambaran
        self.laku, self.di, self.pose, self.hujan, self.tidur = "diam", "", "berdiri", False, False
        self.komentar, self.lalu, self.nanti = [], -1e9, 0

    @property
    def buka(self):
        return self.ws is not None

    def masuk(self, ws):
        baru, self.ws = self.ws is None, ws
        self.tunda()
        return baru

    def keluar(self, ws):
        if self.ws is not ws:
            return False
        self.ws, self.tidur = None, False
        return True

    def lapor(self, d):
        self.laku = d.get("laku") if d.get("laku") in LAKU else "diam"
        self.pose, self.di = str(d.get("pose"))[:12], " ".join(str(d.get("di") or "").split())[:80]
        self.hujan, self.tidur = bool(d.get("hujan")), bool(d.get("tidur"))
        self.benda = self.bangunan.cari(d.get("benda")) if self.bangunan else None

    def badan(self):
        """Nama kegiatannya menurut batin.BADAN."""
        return "tidur" if self.tidur else self.pose if self.pose in ("jalan", "lari") and self.laku not in ("batu", "kupu") else KE_BADAN.get(self.laku, "")

    def tunda(self):
        self.nanti = self.jam() + self.acak.uniform(70, 170)

    def boleh(self, apa):
        """Dikomentari dengan kata-kata, atau cukup badannya yang bereaksi?"""
        kini = self.jam()
        self.komentar = [t for t in self.komentar if kini - t < 3600]
        if not self.buka or apa not in KEJADIAN or len(self.komentar) >= self.SEJAM or kini - self.lalu < self.JEDA and apa not in ("masuk", "ketahuan", "dicolek_terus", *(BERBENDA - SEKILAS)):
            return False
        return KEJADIAN[apa][1] or self.acak.random() < .6

    def berkomentar(self):
        self.lalu = self.jam()
        self.komentar.append(self.lalu)
        self.tunda()

    def iseng(self, diam):
        """Sudah waktunya dia bertingkah sendiri? Tidak kalau penggunanya sedang pergi, atau dia sendiri sedang tidur."""
        return self.buka and not self.tidur and diam < 120 and self.jam() > self.nanti

    def cara_pindah(self):
        if not self.bangunan or not any(b["maju"] >= 1 for b in self.bangunan.d["benda"]):
            return ""
        return (f"Kalau kamu sedang ingin, atau dia memintanya, kamu bisa memindahkan satu benda (punyamu atau punya dia) sesuai seleramu. Ucapkan dulu kalimatmu lengkap dengan || dan terjemahannya, lalu di baris berikutnya: @pindah NAMA BENDA | TEMPAT, "
                f"TEMPAT satu dari: {', '.join(TEMPAT)}.\n")

    def untuk_otak(self, jam, menjawab=True):
        waktu = "malam" if jam < 5 or jam >= 18 else "pagi" if jam < 9 else "siang" if jam < 16 else "sore"
        sedang = f"menikmati {self.benda['nama']} buatannya" if self.benda and self.benda.get("oleh") else LAKU[self.laku] + (f": {self.benda['nama']}" if self.benda and self.laku in ("gambar", "buatan") else "")
        buatan = self.bangunan.untuk_otak() if self.bangunan else ""
        return (f"<dunia>Kamu berada di duniamu sendiri, padang kecil yang melayang, dan dia melihatmu dari jendela. Di sana {waktu}{', hujan' if self.hujan else ''}. "
                f"Kamu sedang {sedang}{f', dekat {self.di}' if self.di else ''}. Yang ada: tenda, pohon besar dan buku, pemutar piringan hitam, meja teh, kolam ikan dengan batu pijakan, ayunan, "
                f"teropong, kupu-kupu{'; ditambah yang disebut di bawah ini' if buatan else ''}; jangan menyebut benda lain seolah ada. {buatan}{f' {self.sembunyi.untuk_otak()}' if self.sembunyi else ''}{f' {self.proyek.untuk_otak()}' if self.proyek else ''}{f' {self.gambaran.untuk_otak()}' if self.gambaran else ''}\n"
                "Di dunia ini kamu berkuasa: apa pun yang kamu mau bisa kamu gambar sampai menjadi nyata, dan buatanmu sendiri boleh kamu bongkar. Dia punya kuasa yang sama: menggambar, menaruh, memindahkan, dan menghapus benda di sini. Kalian membangunnya bersama.\n"
                f"{self.cara_pindah()}"
                f"Di sini badanmu bicara lebih dulu. Baris PERTAMA selalu: @gerak lalu 1 sampai 4 gerakan urut dipisah koma, dari: {', '.join(GERAK)}; pergi melakukan: "
                f"{', '.join(k for k in LAKU if k not in GERAK and k not in ('diam', 'tengok', 'kantuk', 'gambar', 'buatan', 'tonton', 'hapus', 'pindah', 'cari'))}{', atau nama buatanmu untuk pergi ke sana' if buatan else ''}; tanda di atas kepala: {' '.join(EMOTE)}. Pilih yang cocok dengan perasaan dan maksudmu, jangan itu-itu saja. "
                "Kalau dia menyuruhmu ke suatu tempat atau melakukan sesuatu di sana, lakukan (boleh sambil protes).\n"
                "Sesudah itu ucapanmu SANGAT pendek: satu baris, 1 sampai 6 kata, seperti orang yang asyik dengan dunianya sendiri. Boleh menggantung (…). Jangan menjelaskan gerakanmu."
                + (" Kalau dia bertanya sungguhan atau sedang ada masalah, jawab benar-benar, boleh dua atau tiga baris." if menjawab else "")
                + "\nContoh:\n@gerak ?, miring\n[netral] ……なにこれ。 || ...apa ini.</dunia>")

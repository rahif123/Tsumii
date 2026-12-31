"""Benang obrolan: apa yang baru saja kalian bicarakan, dan maksud ketikan yang santai.

Jawaban pendek seperti "sudaa" atau "adaa kokk" hanya berarti kalau dikaitkan dengan kalimat sebelumnya. Model kecil sering
membacanya sebagai kata baru, atau malah beralih ke judul jendela. Di sini kaitannya ditulis jelas oleh kode.
Isinya hanya di memori; riwayat yang bertahan tetap di Ingatan.
"""
import re
import time

from .kenangan import _inti

# ejaan santai -> maksudnya. Hanya yang artinya tidak mendua.
SANTAI = {
    "suda": "sudah", "udh": "udah", "sdh": "sudah", "blom": "belum", "blm": "belum", "belom": "belum", "lom": "belum",
    "gatau": "nggak tahu", "gtau": "nggak tahu", "gktau": "nggak tahu", "gataw": "nggak tahu", "gajadi": "nggak jadi", "gabisa": "nggak bisa", "gamau": "nggak mau", "gaada": "nggak ada",
    "ga": "nggak", "gak": "nggak", "gk": "nggak", "ngga": "nggak", "engga": "nggak", "tdk": "tidak",
    "bsk": "besok", "kmrn": "kemarin", "skrg": "sekarang", "skrng": "sekarang", "ntr": "nanti", "ntar": "nanti", "mlm": "malam", "td": "tadi", "tdi": "tadi",
    "kyknya": "kayaknya", "kynya": "kayaknya", "kyk": "kayak", "kek": "kayak", "keknya": "kayaknya", "bgt": "banget", "bngt": "banget",
    "yg": "yang", "dgn": "dengan", "krn": "karena", "karna": "karena", "tp": "tapi", "tpi": "tapi", "jg": "juga", "lg": "lagi", "lgi": "lagi", "aj": "aja", "sm": "sama", "org": "orang",
    "gmn": "gimana", "gmna": "gimana", "knp": "kenapa", "knpa": "kenapa", "dmn": "di mana", "dmna": "di mana", "sp": "siapa", "brp": "berapa", "kpn": "kapan",
    "gpp": "nggak apa-apa", "gapapa": "nggak apa-apa", "bntr": "bentar", "bnr": "bener", "bnyk": "banyak", "dlu": "dulu", "dl": "dulu", "trs": "terus", "trus": "terus", "abis": "habis", "msh": "masih",
    "mls": "malas", "mksd": "maksud", "mksdnya": "maksudnya", "tmn": "teman", "tgs": "tugas", "krj": "kerja", "mkn": "makan", "klo": "kalau", "kalo": "kalau", "kl": "kalau", "ak": "aku", "km": "kamu", "kmu": "kamu",
    "iy": "iya", "iyh": "iya", "y": "iya", "ok": "oke", "okey": "oke", "okeh": "oke", "mksh": "makasih", "makasi": "makasih", "smg": "semoga", "bs": "bisa", "udhan": "udahan",
}
JELAS = {x for x in SANTAI.values() if " " not in x}
# huruf kembar di ujung yang memang ejaannya
KEMBAR = set("app off all call full fall ball cell tell sell well will still kill skill bill pull roll null shell small free see tree three degree coffee wifi too zoo boss class pass miss less cross press access "
             "process business wireless glass kiss add odd buzz jazz staff stuff cliff diff egg".split())
SUDAH = re.compile(r"^(?:(?:iya|ya|oke|eh|ini|aku|nih|loh|lho|kan)\b[ ,]*)*(?:sudah|udah|dah|selesai|kelar|beres|done|baru (?:aja )?(?:mulai|selesai|kelar)|lagi (?:ini|dikerjain|ngerjain|jalan|makan|minum))\b(?!.*(?:\?|\b(?:tahu|tau|bosan|bosen|malas|males|belum|ngantuk|telat)\b))", re.I)


def _satu(kata):
    k = kata.lower()
    if k in KEMBAR or re.fullmatch(r"h*[me]+h*|(?:h[aeiou]+)+h?|(?:wk)+w?", k):
        return kata              # termasuk gumaman dan tawa
    k = re.sub(r"([a-z])\1{2,}", r"\1", k)          # "enaaak"
    k = re.sub(r"([a-z])\1$", r"\1", k)             # "adaa", "kokk"
    rapat = re.sub(r"([a-z])\1+", r"\1", k)          # "gataau", "sudaah"
    return SANTAI.get(k) or SANTAI.get(rapat) or (rapat if rapat in JELAS else k)


def baca_ketikan(teks):
    """Ketikan santai dengan ejaan yang lebih jelas, atau '' kalau tidak ada yang perlu diperjelas."""
    if len(teks) > 200 or re.search(r"https?:|[\\/]\w", teks):
        return ""
    jadi = re.sub(r"[A-Za-z]+", lambda m: _satu(m[0]), teks)
    return " ".join(jadi.split()) if jadi.lower() != teks.lower() else ""


def _kutip(teks, n=170):
    return " ".join(re.sub(r"[<>@|\"]", " ", str(teks)).split())[:n]


class Benang:
    SEGAR = 900             # detik; sesudah itu jawaban pendek belum tentu menanggapi yang tadi
    HANGAT = 600            # detik; selama itu ocehannya sendiri menyambung obrolan terakhir
    BARIS, PENDEK = 5, 6    # kalimat yang dibawa, dan paling banyak kata dalam jawaban pendek
    BERES = 3 * 3600        # detik; yang sudah dia kerjakan tidak dicatat sebagai niat lagi

    def __init__(self, jam=time.monotonic):
        self.jam = jam
        self.baris = []         # (kapan, siapa, kalimat)
        self.disuruh = None     # (hal, kapan): yang terakhir kamu ingatkan atau tagih
        self.beres = None       # (hal, kapan)

    def _segar(self, lama):
        return [x for x in self.baris if self.jam() - x[0] < lama]

    def terucap(self, kalimat, hal=""):
        """Yang baru saja diucapkan Tsumii. hal: isi pengingat atau niat yang sedang ditagih."""
        if kalimat := _kutip(kalimat):
            self.baris = [*self.baris, (self.jam(), "Kamu", kalimat)][-self.BARIS:]
        if hal:
            self.disuruh = hal, self.jam()

    def ucapan(self, teks):
        """Kata-kata pengguna. Kembalikan catatan untuk Claude tentang maksud dan sambungannya, atau ''."""
        jelas = baca_ketikan(teks)
        arti = jelas or teks
        isi, lalu = [], self._segar(self.SEGAR)
        if jelas:
            isi.append(f"Dia mengetik santai; bacanya: \"{_kutip(jelas)}\".")
        if lalu and len(arti.split()) <= self.PENDEK:
            isi.append("Obrolan kalian barusan:\n" + "\n".join(f"{s}: {k}" for _, s, k in lalu) + f"\nDia: {_kutip(arti)}\n"
                       "Lanjutkan dari situ: itu tanggapan untuk kalimatmu yang terakhir.")
        if self.disuruh and self.jam() - self.disuruh[1] < self.SEGAR and len(arti.split()) <= self.PENDEK and SUDAH.search(arti):
            self.beres, self.disuruh = (self.disuruh[0], self.jam()), None
        if self.beres and self.jam() - self.beres[1] < self.SEGAR:
            isi.append(f"Yang kamu ingatkan tadi ({_kutip(self.beres[0], 60)}) sudah dia kerjakan dan kamu percaya, apa pun yang terlihat di layar.")
        self.baris = [*self.baris, (self.jam(), "Dia", _kutip(arti))][-self.BARIS:]
        return f"<benang>{' '.join(isi)}</benang>" if isi else ""

    def sudah_beres(self, hal):
        """Hal yang barusan dia bilang sudah dikerjakan; menagihnya lagi berarti lupa."""
        return bool(self.beres and self.jam() - self.beres[1] < self.BERES and _inti(hal) & _inti(self.beres[0]))

    def untuk_sendiri(self):
        """Dia mau membuka mulut sendiri padahal kalian baru saja mengobrol."""
        lalu = self._segar(self.HANGAT)
        if not any(s == "Dia" for _, s, _ in lalu):
            return ""
        return ("\nObrolan kalian barusan:\n" + "\n".join(f"{s}: {k}" for _, s, k in lalu) + "\nItu masih segar. Kalau kamu bicara sekarang, sambung hal itu dan jangan melompat ke judul layar atau topik lain. "
                "Yang sudah dia jawab jangan ditanyakan atau diragukan lagi. Kalau memang sudah selesai dibahas, pilih diam.")

    def lupakan(self):
        self.baris, self.disuruh, self.beres = [], None, None

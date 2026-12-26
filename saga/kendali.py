"""Tangan Tsumii: membuka, menutup, mencari, dan mengatur laptop atas permintaan pengguna.

Tidak ada perintah bebas. Yang bisa dijalankan hanya daftar di sini: aplikasi yang terpasang, folder umum, alamat https,
tombol media, volume, dan daya. Perintah yang jelas dijalankan langsung; yang tidak jelas ditebak Claude lewat baris "@",
lalu diperiksa lagi di sini. Menutup selalu lewat jalan biasa, jadi aplikasi tetap menanyakan berkas yang belum disimpan.
"""
import ctypes
import difflib
import json
import os
import re
import subprocess
import time
import uuid
from ctypes import wintypes
from urllib.parse import quote_plus

import psutil

from . import jendela
from .pantau import JANGAN, NAMA_CANTIK

_NAMA = r"\w{0,5}?(?:ts|s|z)u+k?m+i+"      # Tsumii dan salah dengarnya, sama dengan MIRIP di telinga.py

U = ctypes.WinDLL("user32")
P = ctypes.c_void_p
U.PostMessageW.argtypes = [P, wintypes.UINT, P, P]
U.ShowWindow.argtypes = [P, ctypes.c_int]
U.GetWindowTextW.argtypes = [P, wintypes.LPWSTR, ctypes.c_int]

# Ada di menu Start, tapi bukan untuk dibuka karena salah dengar.
BAHAYA = re.compile(r"uninstall|unins\d|\breset\b|restore|recovery|(?:start|stop|backup) database|migrat|defrag|disk cleanup|registry|memory diagnostic|"
                    r"manual|documentation|\bdocs?\b|\bhelp\b|release notes|website|user guide|faq|troubleshoot|install additional|support center", re.I)
ALIAS = {
    "chrome": "google chrome", "krom": "google chrome", "crome": "google chrome", "edge": "microsoft edge", "mozilla": "firefox", "wa": "whatsapp", "watsap": "whatsapp",
    "vscode": "visual studio code", "vs code": "visual studio code", "vs kode": "visual studio code", "ppt": "powerpoint", "power point": "powerpoint", "eksel": "excel",
    "kalkulator": "calculator", "kamera": "camera", "jam": "clock", "alarm": "clock", "kalender": "calendar", "cuaca": "weather", "peta": "maps", "foto": "photos", "galeri": "photos",
    "pengaturan": "settings", "setelan": "settings", "setting": "settings", "settingan": "settings", "file": "file explorer", "explorer": "file explorer", "berkas": "file explorer",
    "catatan": "notepad", "tempelan": "sticky notes", "cmd": "command prompt", "powershell": "windows powershell", "terminal": "terminal", "epic": "epic games launcher", "epic games": "epic games launcher",
    "obs": "obs studio", "vlc": "vlc media player", "xampp": "xampp control panel", "zoom": "zoom workplace", "teams": "microsoft teams", "store": "microsoft store", "word": "word",
    "valo": "valorant", "hoyo": "hoyoplay", "gta launcher": "rockstar games launcher", "rockstar": "rockstar games launcher", "packet tracer": "cisco packet tracer", "netbeans": "apache netbeans ide 25",
    "task manager": "task manager", "perekam suara": "sound recorder", "pdf": "acrobat reader dc", "acrobat": "acrobat reader dc", "mendeley": "mendeley desktop",
}
FOLDER = {
    "download": "Downloads", "downloads": "Downloads", "unduhan": "Downloads", "donlotan": "Downloads", "dokumen": "Personal", "documents": "Personal", "document": "Personal",
    "desktop": "Desktop", "gambar": "My Pictures", "pictures": "My Pictures", "video": "My Video", "videos": "My Video", "musik": "My Music", "music": "My Music",
    "recycle bin": "RecycleBinFolder", "tempat sampah": "RecycleBinFolder", "sampah": "RecycleBinFolder",
}
SITUS = {
    "youtube": "www.youtube.com", "yt": "www.youtube.com", "yutub": "www.youtube.com", "youtube music": "music.youtube.com", "google": "www.google.com", "gmail": "mail.google.com", "email": "mail.google.com",
    "google drive": "drive.google.com", "drive": "drive.google.com", "google docs": "docs.google.com", "google maps": "maps.google.com", "translate": "translate.google.com", "google translate": "translate.google.com",
    "github": "github.com", "tiktok": "www.tiktok.com", "instagram": "www.instagram.com", "ig": "www.instagram.com", "facebook": "www.facebook.com", "fb": "www.facebook.com", "twitter": "x.com", "x": "x.com",
    "chatgpt": "chatgpt.com", "claude": "claude.ai", "gemini": "gemini.google.com", "netflix": "www.netflix.com", "spotify": "open.spotify.com", "shopee": "shopee.co.id", "tokopedia": "www.tokopedia.com",
    "netlify": "app.netlify.com", "kaggle": "www.kaggle.com", "wikipedia": "id.wikipedia.org", "whatsapp web": "web.whatsapp.com", "twitch": "www.twitch.tv", "pinterest": "www.pinterest.com", "canva": "www.canva.com",
    "linkedin": "www.linkedin.com", "reddit": "www.reddit.com", "discord": "discord.com", "figma": "www.figma.com",
}
DOMAIN = re.compile(r"(?:https?://)?((?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,12})/?", re.I)
CARI = {"youtube": "https://www.youtube.com/results?search_query=", "google": "https://www.google.com/search?q=", "maps": "https://www.google.com/maps/search/",
        "gambar": "https://www.google.com/search?udm=2&q="}

# Tindakan tanpa sasaran: nama -> ucapan yang memintanya.
_LAPTOP = r"(?: (?:laptop|komputer|pc|leptop)(?:nya|ku)?)"
_LAGU = r"(?: (?:lagu|musik|video)(?:nya)?)"
ATUR = {
    "volume naik": r"(?:volume|suara)(?:nya)? (?:naik\w*|besar\w*|tambah\w*|keras\w*)|(?:naik|besar|gede|keras|tambah)\w* (?:volume|suara)(?:nya)?" + _LAPTOP + "?",
    "volume turun": r"(?:volume|suara)(?:nya)? (?:turun\w*|kecil\w*|kurang\w*|pelan\w*)|(?:turun|kecil|kurang|pelan)\w* (?:volume|suara)(?:nya)?" + _LAPTOP + "?",
    "bisu": r"(?:bisu\w*|mute|matiin suara|matikan suara)" + _LAPTOP + "?",
    "bunyi": r"(?:unmute|nyala(?:in|kan) suara)" + _LAPTOP + "?",
    "putar": rf"(?:putar|puter|play|pause|jeda|lanjut|stop|henti)(?:in|kan)?{_LAGU}",
    "berikutnya": rf"(?:next|skip|ganti|lewat)(?:in|kan)?{_LAGU}|lagu (?:berikutnya|selanjutnya)",
    "sebelumnya": rf"(?:ulang(?:i|in)?|balik ke){_LAGU} (?:sebelumnya|tadi)|lagu sebelumnya",
    "desktop": r"(?:tampil(?:in|kan)|lihat(?:in|kan)?|ke) desktop|(?:kecil|minimize|minimal)\w* semua(?: jendela(?:nya)?)?",
    "kecilkan": r"(?:kecil|minimize|minimal|sembunyi)\w* (?:jendela(?:nya)?(?: ini)?|ini)",
    "besarkan": r"(?:besar|maximize|maksimal|penuh)\w* (?:jendela(?:nya)?(?: ini)?|ini)",
    "kunci": r"(?:kunci|lock)(?:in|kan)?" + _LAPTOP,
    "matikan": r"(?:matiin|matikan|shut ?down)" + _LAPTOP + "|shut ?down",
    "restart": r"(?:restart|mulai ulang|reboot|nyalain ulang)" + _LAPTOP + "?",
    "tidurkan": r"(?:tidurkan|tidurin|sleep(?:in|kan)?)" + _LAPTOP,
}
ATUR = {k: re.compile(v, re.I) for k, v in ATUR.items()}
DAYA = {"matikan": ("shutdown", "/s", "/t", "30"), "restart": ("shutdown", "/r", "/t", "30"), "tidurkan": ()}       # selalu ditanya dulu
VOLUME = re.compile(r"(?:(?:atur|set|jadi(?:in|kan)|ubah)\w* )?(?:volume|suara)(?:nya)?" + _LAPTOP + r"?(?: (?:jadi|ke|di))? (\d{1,3})(?: ?(?:%|persen))?", re.I)

BUKAN = re.compile(r"\b(?:tadi|kemarin|kenapa|gimana|gmn|bagaimana|cara|kalau|kalo|pas|sudah|udah|waktu|pernah|habis|abis|besok|nanti|apa(?:kah)?)\b", re.I)
AWAL = re.compile(rf"^(?:(?:{_NAMA}|eh|hei|hey|hai|halo|oi|woi|tolong|tlg|coba|bisa|boleh|dong|minta|mau|aku|ku|kamu|kau|please|sekarang|ya|oke|ok)[, ]+)+", re.I)
AKHIR = re.compile(rf"(?:[, ]+(?:dong|donk|ya|yah|deh|sih|sekarang|aja|please|bentar|dulu|makasih|gih|yuk|kah|ga|gak|nggak|buat aku|buatku|untukku|{_NAMA}))+$", re.I)
BUKA = re.compile(r"(?:buka(?:in|kan)?|nyala(?:in|kan)|jalan(?:in|kan)|open|start)(?: (?:aplikasi|app|program|game|situs|web|website|folder))?(?:nya)? (.+)", re.I)
TUTUP = re.compile(r"(?:tutup(?:in|kan)?|close|keluar(?:in|kan)? dari)(?: (?:aplikasi|app|program|game|jendela))?(?:nya)? (.+)", re.I)
MENCARI = re.compile(r"(?:cari(?:in|kan)?|search|putar(?:in|kan)?|puter(?:in)?|play|setel(?:in|kan)?|tonton) (.+?) (?:di|lewat|pakai) (youtube|yutub|yt|google|maps|google maps)", re.I)
PISAH = re.compile(r"\s*(?:,|\bdan\b|\bsama\b|\bterus\b|\blalu\b|&)\s*(?:buka(?:in|kan)? |tutup(?:in|kan)? )?", re.I)
YA = re.compile(r"(?:iya+|ya+|yakin|gas+|oke|ok|boleh|lanjut|betul|he ?eh|sip|udah)(?: (?:iya|ya|yakin|dong|deh|aja|udah|sudah|gas|matiin|matikan|lanjut|oke|disimpan|kok))*", re.I)
BATAL = re.compile(r"\b(?:batal\w*|jangan|ga jadi|gak jadi|nggak jadi|enggak|nggak|tidak|cancel|stop)\b", re.I)
# Kata yang membuat usulan Claude masuk akal. Judul jendela saja tidak pernah cukup untuk menjalankan sesuatu.
MEMINTA = {
    "buka": re.compile(r"\b(?:buka|nyala|jalan|open|start|main|putar|puter|tampil|lihat|liat|masuk|ke|pakai|pake|mau|butuh)\w*", re.I),
    "cari": re.compile(r"\b(?:cari|search|googling|putar|puter|play|setel|tonton|nonton|dengar|denger|buka)\w*", re.I),
    "tutup": re.compile(r"\b(?:tutup|close|keluar|mati|udahan|hilang)\w*", re.I),
    "atur": re.compile(r"\b(?:volume|suara|lagu|musik|video|bisu|mute|keras|pelan|kecil|besar|gede|berisik|jendela|desktop|layar|kunci|lock|mati|shut|restart|reboot|tidur|sleep|laptop|komputer|next|skip|pause|jeda|lanjut|stop)\w*", re.I),
}


def _rapi(teks):
    return " ".join(re.sub(r"[^\w.!+&%/:, -]", " ", teks.lower()).split()).strip(" .,!-")


def _inti(nama):
    """'Google Chrome' dan 'chrome' harus bertemu."""
    return re.sub(r"[^\w+]+", " ", re.sub(r"\([^)]*\)|[®™]", "", nama.lower())).strip()


class Kendali:
    SEGAR = 1800            # detik sebelum daftar aplikasinya dibaca ulang
    TUNGGU = 30             # detik menunggu "iya" sebelum laptopnya dimatikan

    def __init__(self, jam=time.monotonic):
        self.jam, self.aplikasi, self.dibaca = jam, {}, -1e9
        self.ditanya = None         # (tindakan daya, kedaluwarsa)
        self.berjalan = -1e9        # hitungan mundur daya yang masih bisa dibatalkan, sampai saat ini

    # --- mengenali
    def muat(self):
        """Baca daftar aplikasi dari menu Start. Lambat (±1 detik), jadi dipanggil di utas lain."""
        if self.jam() - self.dibaca < self.SEGAR:
            return
        self.dibaca = self.jam()
        try:
            r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                                "[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-StartApps | Select-Object Name,AppID | ConvertTo-Json -Compress"],
                               capture_output=True, timeout=30, creationflags=0x08000000)
            self.isi([(x["Name"], x["AppID"]) for x in json.loads(r.stdout.decode("utf-8-sig"))])
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as e:
            print(f"[kendali] daftar aplikasi gagal dibaca: {type(e).__name__}: {e}")

    def isi(self, daftar):
        hasil = {}
        for nama, alamat in daftar:
            if BAHAYA.search(f"{nama} {alamat.rsplit(chr(92), 1)[-1]}") or re.match(r"https?:", alamat, re.I) or re.search(r"\.(?:pdf|txt|html?|chm|hlp|url|ini|bat|msc)$", alamat, re.I):
                continue
            hasil.setdefault(_inti(nama), (nama, alamat))
        self.aplikasi = hasil

    def temukan(self, cari, longgar=True):
        """('aplikasi' | 'folder' | 'situs', nama untuk disebut, alamat), atau None."""
        cari = _rapi(cari)
        if m := re.fullmatch(r"folder (.+)", cari):
            return self._folder(m[1])
        cari = re.sub(r"^(?:aplikasi|app|program|game|situs|web|website) |(?<=\w{3})nya$", "", cari)
        kunci = _inti(ALIAS.get(cari, cari))
        if not kunci:
            return None
        if kunci in self.aplikasi:
            return "aplikasi", *self.aplikasi[kunci]
        if (f := self._folder(cari)) or cari in SITUS and (f := ("situs", cari.capitalize(), "https://" + SITUS[cari])):
            return f
        if m := DOMAIN.fullmatch(cari):
            return "situs", m[1], "https://" + m[1].lower()
        if len(kunci) >= 3:         # sebagian namanya, kata utuh; yang paling pendek paling mungkin dimaksud
            cocok = [k for k in self.aplikasi if re.search(rf"(?<!\w){re.escape(kunci)}(?!\w)", k)]
            if cocok:
                return "aplikasi", *self.aplikasi[min(cocok, key=len)]
        if longgar and len(kunci) >= 5:
            for mirip in difflib.get_close_matches(kunci, [*self.aplikasi, *(a for a in ALIAS if len(a) > 4)], 3, .85):
                if (k := _inti(ALIAS.get(mirip, mirip))) in self.aplikasi:
                    return "aplikasi", *self.aplikasi[k]
        return None

    @staticmethod
    def _folder(nama):
        nama = re.sub(r"nya$", "", nama)
        return ("folder", nama.capitalize(), "shell:" + FOLDER[nama]) if nama in FOLDER else None

    def perintah(self, teks):
        """[(tindakan, sasaran)] kalau kalimatnya jelas sebuah perintah, selain itu None dan biar Claude yang menafsirkan."""
        t = _rapi(teks)
        if len(t.split()) > 14 or BUKAN.search(t) or JANGAN.search(t) or re.search(r"\bjangan\b", t):
            return None
        t = AKHIR.sub("", AWAL.sub("", t + " ").strip())
        if m := VOLUME.fullmatch(t):
            return [("atur", f"volume {min(100, int(m[1]))}")]
        for nama, pola in ATUR.items():
            if pola.fullmatch(t):
                return [("atur", nama)]
        if m := MENCARI.fullmatch(t):
            di = "maps" if "maps" in m[2] else "google" if m[2] == "google" else "youtube"
            return [("cari", f"{di} | {m[1]}")]
        for tindakan, pola in (("buka", BUKA), ("tutup", TUTUP)):
            if m := pola.fullmatch(t):
                bagian = [m[1]] if tindakan == "buka" and self.temukan(m[1], False) else [b for b in PISAH.split(m[1]) if b]
                if tindakan == "buka" and not all(self.temukan(b, False) for b in bagian) or tindakan == "tutup" and not all(self.jendela(b) or (self.temukan(b, False) or " ")[0] == "aplikasi" for b in bagian):
                    return None
                return [(tindakan, b) for b in bagian[:4]]
        return None

    def bekal(self, teks):
        """Untuk Claude: aplikasi yang ada, hanya kalau kalimatnya terdengar seperti permintaan."""
        if not re.search(r"\b(?:buka|tutup|nyala|jalan|open|close|cari|putar|puter|setel|volume|matiin|matikan|restart)\w*", teks, re.I) or JANGAN.search(teks):
            return ""
        return ("\n(Kalau ini permintaan untuk laptopnya, jalankan dengan @buka, @tutup, @cari, atau @atur sesudah ucapanmu. Aplikasi yang ada: "
                + ", ".join(n for n, _ in self.aplikasi.values())[:2600] + ".)")

    # --- menjalankan
    def usul(self, tindakan, isi, ucapan):
        """Usulan Claude. Ditolak bila ucapan penggunanya sendiri tidak terdengar meminta itu."""
        if not MEMINTA[tindakan].search(ucapan) or JANGAN.search(ucapan):
            return None
        if tindakan == "buka" and (m := DOMAIN.fullmatch(_rapi(isi))) and not (_rapi(isi) in SITUS.values() or m[1].lower().removeprefix("www.").split(".")[0] in ucapan.lower()):
            return None             # alamat yang tidak disebut pengguna, mungkin dari judul jendela
        if tindakan == "atur" and _rapi(isi) in DAYA and not re.search(r"\b(?:mati|shut|restart|reboot|mulai ulang|tidur|sleep)\w*", ucapan, re.I):
            return None
        return self.jalankan(tindakan, isi)

    def jalankan(self, tindakan, isi):
        """(kunci seruan, yang dikerjakan). Kuncinya berakhiran _gagal bila tidak bisa."""
        try:
            return getattr(self, "_" + tindakan)(isi)
        except OSError as e:
            print(f"[kendali] {tindakan} gagal: {e}")
            return "kendali_gagal", isi

    def _buka(self, isi):
        q = self.temukan(isi)
        if not q or not q[2]:
            return "kendali_gagal", isi
        jenis, nama, alamat = q
        os.startfile("shell:AppsFolder\\" + alamat if jenis == "aplikasi" else alamat)
        return "buka", nama

    def _cari(self, isi):
        di, ada, apa = isi.partition("|")
        di, apa = (di.strip().lower(), apa.strip()) if ada else ("google", di.strip())
        if not apa:
            return "kendali_gagal", isi
        di = "youtube" if di in ("yt", "yutub") else di if di in CARI else "google"
        os.startfile(CARI[di] + quote_plus(apa[:200]))
        return "buka", f"{apa[:60]} di {di.capitalize()}"

    def jendela(self, cari):
        """[(pegangan, nama, judul)] jendela milik aplikasi itu; 'ini' = yang paling depan."""
        semua, cari = _terbuka(), _rapi(cari)
        if cari in ("ini", "jendela ini", "yang ini", "aplikasi ini"):
            return semua[:1]
        kunci = _inti(ALIAS.get(cari, cari))
        if len(kunci) < 2:
            return []
        pola = re.compile(rf"(?<!\w){re.escape(kunci)}(?!\w)")
        # Nama program selalu di ujung judul; judul halaman di depannya tidak ikut dihitung.
        return [(h, n, judul) for h, n, judul in semua if pola.search(_inti(n)) or pola.search(_inti(re.split(r" [-–—|] ", judul)[-1]))]

    def _tutup(self, isi):
        ada = self.jendela(isi)
        for h, *_ in ada:
            U.PostMessageW(h, 0x0010, None, None)        # WM_CLOSE, sama seperti menekan tombol X
        return ("tutup", ada[0][1]) if ada else ("kendali_gagal", isi)

    def _atur(self, isi):
        isi = _rapi(isi)
        if m := re.fullmatch(r"volume (\d{1,3}) ?%?", isi):
            return "atur", f"Volume {volume(min(100, int(m[1])))}%"
        if isi in ("volume naik", "volume turun"):
            return "atur", f"Volume {volume(max(0, min(100, volume() + (10 if isi == 'volume naik' else -10))))}%"
        if isi in ("bisu", "bunyi"):
            volume(bisu=isi == "bisu")
            return "atur", "Suara dimatikan" if isi == "bisu" else "Suara dinyalakan"
        if isi in ("putar", "berikutnya", "sebelumnya"):
            tombol = {"putar": 0xB3, "berikutnya": 0xB0, "sebelumnya": 0xB1}[isi]
            U.keybd_event(tombol, 0, 1, 0)
            U.keybd_event(tombol, 0, 3, 0)
            return "atur", {"putar": "Putar atau jeda", "berikutnya": "Lagu berikutnya", "sebelumnya": "Lagu sebelumnya"}[isi]
        if isi == "desktop":
            for h, *_ in _terbuka():
                U.ShowWindow(h, 6)
            return "atur", "Semua jendela dikecilkan"
        if isi in ("kecilkan", "besarkan"):
            ada = _terbuka()[:1]
            for h, *_ in ada:
                U.ShowWindow(h, 6 if isi == "kecilkan" else 3)
            return ("atur", ada[0][1]) if ada else ("kendali_gagal", isi)
        if isi == "kunci":
            U.LockWorkStation()
            return "atur", "Laptop dikunci"
        if isi in DAYA:
            self.ditanya = isi, self.jam() + self.TUNGGU
            return "yakin", {"matikan": "Laptop mau dimatikan", "restart": "Laptop mau dimulai ulang", "tidurkan": "Laptop mau ditidurkan"}[isi]
        return "kendali_gagal", isi

    def jawaban(self, teks):
        """Jawaban atas "yakin?", atau pembatalan. None = ucapan ini bukan soal itu."""
        t = AKHIR.sub("", _rapi(teks))
        if self.ditanya and self.jam() < self.ditanya[1]:
            apa, self.ditanya = self.ditanya[0], None
            if YA.fullmatch(_rapi(teks)) and not BATAL.search(t):
                if apa == "tidurkan":
                    subprocess.Popen(["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"], creationflags=0x08000000)
                    return "atur", "Laptop tidur"
                subprocess.run(DAYA[apa], creationflags=0x08000000, check=False)
                self.berjalan = self.jam() + 30
                return "daya", ""
            return ("daya_batal", "") if BATAL.search(t) else None
        if self.jam() < self.berjalan and BATAL.search(t):
            self.berjalan = -1e9
            subprocess.run(["shutdown", "/a"], creationflags=0x08000000, check=False)
            return "daya_batal", ""
        return None


def _terbuka():
    """[(pegangan, nama program, judul)] jendela biasa dari yang paling depan, termasuk yang sedang diperkecil. Milik Tsumii tidak ikut."""
    hasil = []

    def satu(h, _):
        if not U.IsWindowVisible(h) or U.GetWindowLongW(h, -20) & 0x80 or not U.GetWindowTextLengthW(h):
            return True
        tersembunyi, pid, kelas, judul = wintypes.DWORD(), wintypes.DWORD(), ctypes.create_unicode_buffer(64), ctypes.create_unicode_buffer(300)
        jendela.D.DwmGetWindowAttribute(h, 14, ctypes.byref(tersembunyi), 4)
        U.GetClassNameW(h, kelas, 64)
        U.GetWindowTextW(h, judul, 300)
        if tersembunyi.value or kelas.value in jendela.BUKAN or judul.value.startswith("Tsumii"):
            return True
        U.GetWindowThreadProcessId(h, ctypes.byref(pid))
        try:
            exe = psutil.Process(pid.value).name().removesuffix(".exe")
        except psutil.Error:
            return True
        if exe.lower() == "applicationframehost":       # wadah aplikasi dari Store; namanya ada di judul
            exe = re.split(r" [-–—|] ", judul.value)[-1]
        hasil.append((h, NAMA_CANTIK.get(exe.lower(), exe), judul.value))
        return True
    U.EnumWindows(jendela._Panggil(satu), None)
    return hasil


def volume(jadi=None, bisu=None):
    """Volume utama Windows dalam persen; diubah dulu bila diminta."""
    ole = ctypes.OleDLL("ole32")
    sidik = lambda s: (ctypes.c_byte * 16).from_buffer_copy(uuid.UUID(s).bytes_le)

    def panggil(benda, nomor, *isi):
        tabel = ctypes.cast(benda, ctypes.POINTER(ctypes.POINTER(P)))[0]
        return ctypes.WINFUNCTYPE(ctypes.HRESULT, P, *(type(x) if not isinstance(x, _Rujuk) else P for x in isi))(tabel[nomor])(
            benda, *(x if not isinstance(x, _Rujuk) else ctypes.addressof(x.isi) for x in isi))

    def lepas(benda):
        ctypes.WINFUNCTYPE(ctypes.c_ulong, P)(ctypes.cast(benda, ctypes.POINTER(ctypes.POINTER(P)))[0][2])(benda)
    ctypes.WinDLL("ole32").CoInitializeEx(None, 0)
    pencacah, alat, suara, nilai = P(), P(), P(), ctypes.c_float()
    ole.CoCreateInstance(sidik("bcde0395-e52f-467c-8e3d-c4579291692e"), None, 23, sidik("a95664d2-9614-4f35-a746-de8db63617e6"), ctypes.byref(pencacah))
    try:
        panggil(pencacah, 4, ctypes.c_int(0), ctypes.c_int(1), _Rujuk(alat))
        panggil(alat, 3, _Rujuk(sidik("5cdf2c82-841e-4546-9722-0cf74078229a")), ctypes.c_uint(23), P(), _Rujuk(suara))
        if bisu is not None:
            panggil(suara, 14, ctypes.c_int(bisu), P())
        if jadi is not None:
            panggil(suara, 7, ctypes.c_float(jadi / 100), P())
            panggil(suara, 14, ctypes.c_int(jadi == 0), P())
        panggil(suara, 9, _Rujuk(nilai))
        return round(nilai.value * 100)
    finally:
        for benda in (suara, alat, pencacah):
            if benda:
                lepas(benda)


class _Rujuk:
    def __init__(self, isi):
        self.isi = isi

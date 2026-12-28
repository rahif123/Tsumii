"""Hal penting di luar layar: cuaca, udara, gempa, hari libur, keadaan laptop, dan apa yang menunggu hari ini.

Angkanya selalu dari sumber asli, bukan karangan Claude. Yang dikirim keluar hanya nama kota dan koordinatnya
(dibulatkan ±1 km) ke Open-Meteo, atau ke Photon bila kotanya tidak ketemu. Kotanya disebut sendiri oleh pengguna; lokasinya tidak pernah ditebak dari jaringan.
"""
import asyncio
import json
import math
import re
import shutil
from datetime import date, datetime, timedelta, timezone

import aiohttp

from .laptop import daya

HARI = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")
BULAN = ("Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember")
LANGIT = {0: "cerah", 1: "cerah", 2: "berawan sebagian", 3: "mendung", 45: "berkabut", 48: "berkabut", 51: "gerimis", 53: "gerimis", 55: "gerimis rapat", 61: "hujan ringan",
          63: "hujan sedang", 65: "hujan lebat", 66: "hujan", 67: "hujan lebat", 71: "salju", 73: "salju", 75: "salju lebat", 77: "salju", 80: "hujan ringan", 81: "hujan deras",
          82: "hujan sangat deras", 85: "hujan salju", 86: "hujan salju", 95: "hujan petir", 96: "hujan petir dan es", 99: "hujan petir dan es"}

SISTEM = {"memcompression", "svchost", "system", "registry", "dwm", "csrss", "lsass", "msmpeng", "explorer"}

RINGKAS = re.compile(r"\b(?:briefing|agenda|jadwal(?:ku)?)\b|\b(?:info|kabar|berita|yang penting|ada apa|hal penting)\b.*\bhari ini\b|\bhari ini\b.*\b(?:ada apa|ngapain aja)\b", re.I)
CUACA = re.compile(r"\b(?:cuaca\w*|hujan\w*|ujan\w*|gerimis|mendung|cerah|payung|jas hujan|jemur\w*|gerah|(?:panas|dingin)\w* (?:banget |sekali )?(?:di luar|hari ini|cuaca\w*|ya)|suhu (?:di )?(?:luar|kota|udara|hari ini)|"
                   r"matahari (?:terbit|terbenam)|weather)\b", re.I)
UDARA = re.compile(r"\b(?:kualitas udara|udara\w*|polusi|kabut|asap|masker|aqi)\b", re.I)
GEMPA = re.compile(r"\bgempa\w*", re.I)
TANGGAL = re.compile(r"\b(?:libur\w*|tanggal(?:an)?|kalender|cuti|hari apa|(?:berapa|brp) (?:hari|minggu) lagi|tenggat\w*|deadline)\b", re.I)
LAPTOP = re.compile(r"\b(?:bat(?:re|rai|erei|ery)|baterai\w*|ram|storage|penyimpanan|harddisk|ssd|cpu|prosesor)\b|\b(?:laptop|komputer|leptop|pc)\w*\b.*\b(?:lemot|berat|lambat|lelet|panas|penuh|gimana|kenapa|sehat)\w*", re.I)
_BUKAN_KOTA = r"(?:luar|dalam|sini|situ|sana|rumah\w*|kota\w*|tempat\w*|daerah\w*|laptop\w*|kamar\w*|layar\w*|game|mana|firefox|chrome|google|youtube)"
KOTA_LAIN = re.compile(rf"\b(?:cuaca\w*|hujan|ujan|udara\w*|suhu\w*|mendung|cerah|panas|dingin)\b(?: \w+){{0,3}}? di (?!{_BUKAN_KOTA}\b)((?:(?!(?:hari|besok|sekarang|nanti|malam|pagi|siang|sore|gimana|kayak|ga|gak|nggak|ya|dong|sih|deh|lagi|itu|berapa|apa)\b)[^\W\d_]+ ?){{1,3}})", re.I)


JAM_LAIN = re.compile(rf"\b(?:jam|pukul|waktu)\b(?: \w+){{0,3}}? di (?!{_BUKAN_KOTA}\b)((?:(?!(?:hari|besok|sekarang|ya|dong|sih|deh|lagi|itu|berapa|apa)\b)[^\W\d_]+ ?){{1,3}})", re.I)


async def _ambil(url, pengenal="desktop-companion", /, **isi):
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=8), headers={"User-Agent": pengenal}) as s, s.get(url, params=isi) as r:
        r.raise_for_status()
        return await r.json(content_type=None)


def tanggal(d):
    return f"{HARI[d.weekday()]} {d.day} {BULAN[d.month - 1]} {d.year}"


def jarak(a, b, c, d):
    """Kilometer antara dua titik di bumi."""
    a, b, c, d = map(math.radians, (a, b, c, d))
    return 12742 * math.asin(math.sqrt(math.sin((c - a) / 2) ** 2 + math.cos(a) * math.cos(c) * math.sin((d - b) / 2) ** 2))


def hujan(jam, mulai, selesai):
    """'jam 14 sampai 17 (peluang sampai 80%)' dari ramalan per jam dalam [mulai, selesai); kosong bila tidak ada."""
    rentang = []
    for waktu, peluang, mm in zip(jam["time"], jam["precipitation_probability"], jam["precipitation"]):
        w = datetime.fromisoformat(waktu)
        if mulai <= w < selesai and (peluang or 0) >= 50 and (mm or 0) >= .2:
            if rentang and w - rentang[-1][1] <= timedelta(hours=2):
                rentang[-1][1:] = [w, max(rentang[-1][2], peluang)]
            else:
                rentang.append([w, w, peluang])
    return ", ".join(f"jam {a.hour} sampai {b.hour + 1} (peluang sampai {p}%)" for a, b, p in rentang[:3])


def sebut_udara(u):
    aqi, pm = u.get("us_aqi"), u.get("pm2_5")
    if aqi is None:
        return ""
    mutu = next(k for batas, k in ((50, "baik"), (100, "sedang"), (150, "tidak sehat untuk yang sensitif"), (200, "tidak sehat"), (300, "sangat tidak sehat"), (9999, "berbahaya")) if aqi <= batas)
    return f"kualitas udara {mutu} (AQI {round(aqi)}, PM2,5 {round(pm or 0)})"


def sebut_cuaca(kota, d):
    c, h, j = d["cuaca"]["current"], d["cuaca"]["daily"], d["cuaca"]["hourly"]
    kini = datetime.fromisoformat(c["time"])
    besok = kini.replace(hour=0, minute=0) + timedelta(days=1)
    baris = [f"Cuaca {kota} jam {kini:%H.%M}: {LANGIT.get(c['weather_code'], 'tidak jelas')}, {round(c['temperature_2m'])} derajat (terasa {round(c['apparent_temperature'])}), kelembapan {round(c['relative_humidity_2m'])}%."]
    for nama, i, a, b in (("Sisa hari ini", 0, kini.replace(minute=0), besok), ("Besok", 1, besok, besok + timedelta(days=1))):
        basah = hujan(j, a, b)
        baris.append(f"{nama}: {'' if i == 0 else LANGIT.get(h['weather_code'][1], '') + ', '}{round(h['temperature_2m_min'][i])} sampai {round(h['temperature_2m_max'][i])} derajat, "
                     + (f"hujan {basah}" if basah else "kemungkinan hujan kecil") + ".")
    baris.append(f"Matahari terbit {h['sunrise'][0][-5:]}, terbenam {h['sunset'][0][-5:]}.")
    if u := sebut_udara(d.get("udara") or {}):
        baris.append(u[0].upper() + u[1:] + ".")
    return " ".join(baris)


def keadaan_laptop():
    """Baterai, RAM, cakram, dan yang paling makan tempat di RAM."""
    import psutil
    psutil.cpu_percent()
    colok, persen = daya()
    m, d = psutil.virtual_memory(), shutil.disk_usage("C:\\")
    pakai = {}
    for p in psutil.process_iter(["name", "memory_info"]):
        if p.info["memory_info"] and p.info["name"]:
            n = p.info["name"].removesuffix(".exe")
            if n.lower() in SISTEM:
                continue
            n = {"run": "kamu sendiri", "pythonw": "kamu sendiri"}.get(n, n)
            pakai[n] = pakai.get(n, 0) + p.info["memory_info"].rss
    besar = ", ".join(f"{n} {b / 2**30:.1f} GB" for n, b in sorted(pakai.items(), key=lambda x: -x[1])[:4])
    return (f"Laptop: {'baterai ' + str(persen) + '%' + (', sedang dicas' if colok else ', tidak dicas') + '; ' if persen is not None else ''}RAM terpakai {m.percent:.0f}% dari {m.total / 2**30:.0f} GB; "
            f"prosesor {psutil.cpu_percent(.2):.0f}%; sisa ruang C: {d.free / 2**30:.0f} GB dari {d.total / 2**30:.0f} GB. Paling banyak memakai RAM: {besar}.")


class Kabar:
    SEGAR, BASI = 20 * 60, 3 * 3600         # detik; lebih tua dari BASI tidak disebut lagi

    def __init__(self, berkas, kota="", ambil=_ambil, jam=datetime.now):
        self.berkas, self.ambil, self.jam = berkas, ambil, jam
        self.d = {"kota": None, "libur": {}, "sudah": {}}
        try:
            self.d |= json.loads(berkas.read_text("utf-8"))
        except (OSError, ValueError, TypeError):
            pass
        self.dari_setelan = kota if not self.d["kota"] else ""
        self.kini, self.gempa, self.dicoba, self.mulai = {}, None, {}, jam()

    def simpan(self):
        try:
            baru = self.berkas.with_name(self.berkas.name + ".baru")
            baru.write_text(json.dumps(self.d, ensure_ascii=False, indent=1), "utf-8")
            baru.replace(self.berkas)
        except OSError as e:
            print(f"[kabar] tidak tersimpan: {e}")

    # --- kota
    async def cari_kota(self, nama):
        nama = " ".join(re.sub(r"[^\w' -]", " ", nama).split())[:60]
        nama = re.sub(r"^(?:kota|kab(?:upaten)?) ", "", nama, flags=re.I)
        if len(nama) < 2:
            return None
        ada = (await self.ambil("https://geocoding-api.open-meteo.com/v1/search", name=nama, count=10, language="id")).get("results") or []
        if not ada:             # kabupaten seperti Gunungkidul hanya ada di OpenStreetMap
            hasil = (await self.ambil("https://photon.komoot.io/api/", q=nama, limit=5)).get("features") or []
            for x in sorted(hasil, key=lambda x: x["properties"].get("countrycode") != "ID"):
                p, (lon, lat) = x["properties"], x["geometry"]["coordinates"]
                if p.get("osm_key") in ("place", "boundary") and p.get("name"):
                    return {"nama": p["name"], "daerah": p.get("state") or p.get("country") or "", "lat": round(lat, 2), "lon": round(lon, 2)}
            return None
        x = max(ada, key=lambda x: ((x.get("population") or 0) + 1) * (5 if x.get("country_code") == "ID" else 1))
        daerah = x.get("admin1") if x.get("country_code") == "ID" else x.get("country")
        return {"nama": x["name"].removeprefix("Kota "), "daerah": daerah or "", "lat": round(x["latitude"], 2), "lon": round(x["longitude"], 2)}

    async def pasang(self, nama):
        """Kota tempat tinggalnya. Mengembalikan kalimat untuk ditampilkan."""
        try:
            k = await self.cari_kota(nama)
            if k:
                self.d["kota"], self.kini = k, {}
                self.simpan()
                await self._cuaca()
        except (aiohttp.ClientError, asyncio.TimeoutError, OSError, ValueError, KeyError) as e:
            print(f"[kabar] kota: {type(e).__name__}")
            return f"Kota {self.sebut_kota()} tercatat, cuacanya menyusul" if self.d["kota"] and self.d["kota"].get("nama") in nama else "Kotanya belum tercatat, internetnya bermasalah"
        if not k:
            return f"Kota \"{nama[:40]}\" nggak ketemu. Coba sebut ibu kota kabupatennya"
        c = self.kini["cuaca"]["current"]
        return f"{self.sebut_kota()} tercatat. Sekarang {LANGIT.get(c['weather_code'], '')}, {round(c['temperature_2m'])} derajat"

    def sebut_kota(self, k=None):
        k = k or self.d["kota"]
        return ", ".join(dict.fromkeys(filter(None, (k["nama"], k["daerah"])))) if k else ""

    # --- mengambil
    async def _unduh(self, k):
        cuaca, udara = await asyncio.gather(
            self.ambil("https://api.open-meteo.com/v1/forecast", latitude=k["lat"], longitude=k["lon"], timezone="auto", forecast_days=2,
                       current="temperature_2m,apparent_temperature,relative_humidity_2m,weather_code,precipitation", hourly="precipitation_probability,precipitation",
                       daily="weather_code,temperature_2m_max,temperature_2m_min,sunrise,sunset"),
            self.ambil("https://air-quality-api.open-meteo.com/v1/air-quality", latitude=k["lat"], longitude=k["lon"], timezone="auto", current="pm2_5,us_aqi"), return_exceptions=True)
        if isinstance(cuaca, BaseException):
            raise cuaca
        return {"cuaca": cuaca, "udara": {} if isinstance(udara, BaseException) else udara.get("current") or {}, "saat": self.jam()}

    async def _cuaca(self):
        k = self.d["kota"]
        baru = await self._unduh(k)
        if k is self.d["kota"]:
            self.kini = baru

    async def _gempa(self):
        g = (await self.ambil("https://data.bmkg.go.id/DataMKG/TEWS/autogempa.json"))["Infogempa"]["gempa"]
        lat, lon = map(float, g["Coordinates"].split(","))
        self.gempa = {"id": g["DateTime"], "saat": datetime.fromisoformat(g["DateTime"]).astimezone().replace(tzinfo=None), "kuat": float(g["Magnitude"]), "dalam": g["Kedalaman"],
                      "di": g["Wilayah"], "potensi": g.get("Potensi", ""), "terasa": g.get("Dirasakan", ""), "lat": lat, "lon": lon}

    async def _libur(self):
        for tahun in (self.jam().year, self.jam().year + 1):
            if str(tahun) not in self.d["libur"]:
                self.d["libur"][str(tahun)] = [[x["date"], x["localName"]] for x in await self.ambil(f"https://date.nager.at/api/v3/PublicHolidays/{tahun}/ID")]
                self.simpan()

    async def segarkan(self, paksa=()):
        """Ambil yang sudah basi, di latar, supaya jawabannya tidak perlu menunggu internet."""
        if self.dari_setelan:
            nama, self.dari_setelan = self.dari_setelan, ""
            await self.pasang(nama)
        kerja = []
        for nama, tugas, umur in (("cuaca", self._cuaca, self.SEGAR), ("gempa", self._gempa, 5 * 60), ("libur", self._libur, 6 * 3600)):
            if nama == "cuaca" and not self.d["kota"]:
                continue
            if nama in paksa or nama not in self.dicoba or (self.jam() - self.dicoba[nama]).total_seconds() > umur:
                self.dicoba[nama] = self.jam()
                kerja.append((nama, tugas()))
        for (nama, _), h in zip(kerja, await asyncio.gather(*(t for _, t in kerja), return_exceptions=True)):
            if isinstance(h, Exception):
                print(f"[kabar] {nama} gagal diambil: {type(h).__name__}")
                self.dicoba[nama] = self.jam() - timedelta(seconds={"cuaca": self.SEGAR, "gempa": 300, "libur": 6 * 3600}[nama] - 120)      # coba lagi 2 menit kemudian

    # --- menjawab
    def cuaca(self):
        if self.kini and (self.jam() - self.kini["saat"]).total_seconds() < self.BASI:
            return sebut_cuaca(self.sebut_kota(), self.kini)
        return ""

    def liburan(self, dalam=400, banyak=3):
        kini = self.jam().date()
        ada = sorted((date.fromisoformat(t), n) for isi in self.d["libur"].values() for t, n in isi)
        return [f"{n} {tanggal(t)} ({self.lagi(t)})" for t, n in ada if 0 <= (t - kini).days <= dalam][:banyak]

    def lagi(self, t):
        n = (t - self.jam().date()).days
        return {0: "hari ini", 1: "besok", 2: "lusa"}.get(n, f"{n} hari lagi")

    def tunggu(self, pengingat, dalam=400):
        """Pengingat yang terpasang, dengan hitungan harinya."""
        hasil = []
        for p in sorted(pengingat, key=lambda p: p["kapan"]):
            w = datetime.fromisoformat(p["kapan"][:16])
            if 0 <= (w.date() - self.jam().date()).days <= dalam:
                hasil.append(f"{p['teks']} {self.lagi(w.date())} jam {w:%H.%M}")
        return hasil[:6]

    def sebut_gempa(self):
        g = self.gempa
        if not g:
            return ""
        jauh = f", {round(jarak(self.d['kota']['lat'], self.d['kota']['lon'], g['lat'], g['lon']))} km dari {self.d['kota']['nama']}" if self.d["kota"] else ""
        return (f"Gempa terbaru yang dilaporkan BMKG: magnitudo {str(g['kuat']).replace('.', ',')}, {tanggal(g['saat'])} jam {g['saat']:%H.%M}, kedalaman {g['dalam']}{jauh}. {g['di']}. {g['potensi']}."
                + (f" Dirasakan (skala MMI): {g['terasa']}." if g["terasa"] else ""))

    async def untuk_otak(self, teks, pengingat=()):
        """Data yang dibutuhkan untuk menjawab ucapan ini; kosong bila tidak menyangkut apa pun di sini."""
        semua, bagian, paksa = bool(RINGKAS.search(teks)), [], set()
        mau_cuaca = semua or CUACA.search(teks) or UDARA.search(teks)
        lain, jam = KOTA_LAIN.search(teks), JAM_LAIN.search(teks)
        if jam and not mau_cuaca:
            try:
                async with asyncio.timeout(6):
                    if k := await self.cari_kota(jam[1].strip()):
                        beda = (await self.ambil("https://api.open-meteo.com/v1/forecast", latitude=k["lat"], longitude=k["lon"], timezone="auto", current="weather_code"))["utc_offset_seconds"]
                        w = datetime.now(timezone(timedelta(seconds=beda)))
                        bagian.append(f"Di {self.sebut_kota(k)} sekarang {tanggal(w)} jam {w:%H.%M}.")
            except (aiohttp.ClientError, asyncio.TimeoutError, OSError, ValueError, KeyError):
                pass
        if mau_cuaca and self.d["kota"] and not lain and not self.cuaca():
            paksa.add("cuaca")
        if GEMPA.search(teks):
            paksa.add("gempa")
        if paksa:
            try:
                await asyncio.wait_for(self.segarkan(paksa), 5)
            except asyncio.TimeoutError:
                pass
        if mau_cuaca and lain:
            nama = lain[1].strip()
            try:
                async with asyncio.timeout(6):
                    k = await self.cari_kota(nama)
                    bagian.append(sebut_cuaca(self.sebut_kota(k), await self._unduh(k)) if k else f"Tempat bernama \"{nama}\" tidak ketemu; minta dia menyebut kota atau ibu kota kabupatennya.")
            except (aiohttp.ClientError, asyncio.TimeoutError, OSError, ValueError, KeyError):
                bagian.append(f"Cuaca {nama} sedang tidak bisa diambil, internetnya bermasalah.")
        elif mau_cuaca:
            bagian.append(self.cuaca() or ("Data cuaca sedang tidak bisa diambil, internetnya bermasalah." if self.d["kota"] else
                                           "Cuacanya belum bisa dilihat karena kotanya belum diketahui. Tanyakan dia tinggal di kota mana."))
        if GEMPA.search(teks):
            bagian.append(self.sebut_gempa() or "Data gempa BMKG sedang tidak bisa diambil.")
        if semua or TANGGAL.search(teks):
            t = self.jam().date()
            bagian.append(f"Hari ini {tanggal(t)}, besok {tanggal(t + timedelta(days=1))}.")
            bagian.append("Libur nasional berikutnya: " + "; ".join(self.liburan(banyak=2 if semua else 4)) + "." if self.liburan() else "")
            ada = self.tunggu(pengingat, 7 if semua else 400)
            bagian.append("Pengingat terpasang: " + "; ".join(ada) + "." if ada else "Tidak ada pengingat terpasang.")
        if semua or LAPTOP.search(teks):
            bagian.append(await asyncio.to_thread(keadaan_laptop))
        isi = " ".join(filter(None, bagian))
        return f"\n<kabar>Data asli dari program. Pakai angkanya persis, sebut yang ditanyakan atau yang penting saja: {isi}</kabar>" if isi else ""

    # --- memulai sendiri
    def _belum(self, kunci, jeda):
        s = self.d["sudah"].get(kunci)
        return not s or self.jam() - datetime.fromisoformat(s) > timedelta(hours=jeda)

    def sudah(self, kunci):
        self.d["sudah"] = {k: v for k, v in self.d["sudah"].items() if self.jam() - datetime.fromisoformat(v) < timedelta(days=60)} | {kunci: self.jam().isoformat(timespec="minutes")}
        self.simpan()

    def penting(self, pengingat=()):
        """(kunci, kejadian) yang patut disampaikan tanpa ditanya, atau None. Tandai dengan sudah(kunci) sesudah terucap."""
        kini = self.jam()
        if (kini - self.mulai).total_seconds() < 90:        # biarkan dia menyapa dulu
            return None
        g = self.gempa
        if g and kini - g["saat"] < timedelta(minutes=40) and self.d["kota"] and self._belum("gempa " + g["id"], 9999):
            jauh = jarak(self.d["kota"]["lat"], self.d["kota"]["lon"], g["lat"], g["lon"])
            if g["kuat"] >= 4.5 and jauh < 300 or g["kuat"] >= 6.5 and jauh < 1000:
                return "gempa " + g["id"], f"{self.sebut_gempa()} Sampaikan dengan jelas dan serius, tanyakan apakah dia baik-baik saja. Jangan bercanda dan jangan menambah-nambahi."
        if kini.hour < 5:
            return None
        if kini.hour < 20 and self._belum(f"pagi {kini:%Y-%m-%d}", 9999) and (self.kini or not self.d["kota"]):
            isi = [self.cuaca(), *("Libur nasional: " + x + "." for x in self.liburan(3, 1)), *(["Yang menunggu: " + "; ".join(x) + "."] if (x := self.tunggu(pengingat, 7)) else [])]
            if any(isi):
                return f"pagi {kini:%Y-%m-%d}", ("Ini pertama kalinya hari ini dia membuka laptop bersamamu. Sampaikan yang penting untuk sisa harinya dalam paling banyak tiga baris, seperti asisten yang gengsian: "
                                                "cuaca dan saran singkat (payung, minum), lalu yang menunggu bila ada. Angkanya persis. " + " ".join(filter(None, isi)))
        if not self.d["kota"]:
            return ("kota", "Kamu bisa memberi tahu cuaca dan gempa di dekatnya, tapi belum tahu dia tinggal di kota mana. Tanyakan sekali, singkat, dengan gengsi.") if self._belum("kota", 24 * 14) else None
        if self.cuaca():
            w, c = self.kini["cuaca"], self.kini["cuaca"]["current"]
            basah = hujan(w["hourly"], kini.replace(minute=0, second=0, microsecond=0), kini + timedelta(hours=2))
            if basah and not c["precipitation"] and self._belum("hujan", 5):
                return "hujan", f"Sebentar lagi kemungkinan hujan di {self.d['kota']['nama']}: {basah}. Peringatkan dia singkat, misalnya soal jemuran, payung, atau kendaraan."
            if (self.kini["udara"].get("us_aqi") or 0) > 150 and self._belum("udara", 20):
                return "udara", f"Di {self.d['kota']['nama']}, {sebut_udara(self.kini['udara'])}. Suruh dia tutup jendela atau pakai masker kalau keluar, dengan gayamu."
        return None

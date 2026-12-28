"""Mesin suara lokal AivisSpeech: dinyalakan bila perlu, dan selalu ikut mati bersama Tsumii."""
import asyncio
import ctypes
import json
import time
import os
from ctypes import wintypes
from pathlib import Path

import aiohttp

LOKAL = Path(os.environ.get("LOCALAPPDATA", ""))
TEMPAT = (LOKAL / "aivisspeech-engine/isi/Windows-x64/run.exe",
          LOKAL / "Programs/AivisSpeech/AivisSpeech-Engine/run.exe")
# (tempo, dinamika tempo, kekuatan gaya). Tinggi nada sengaja tidak diubah: hasilnya jadi seperti robot.
GERAK = {"netral": (1.05, 1.2, 1.0), "kesal": (1.18, 1.5, 1.3), "malu": (1.14, 1.5, 1.3), "senyum": (1.08, 1.3, 1.3),
         "tertawa": (1.12, 1.5, 1.5), "kaget": (1.2, 1.6, 1.5), "khawatir": (.97, 1.1, 1.1), "ngantuk": (.88, 1.0, .8)}


GEMUK = 450 * 2 ** 20           # byte RAM mesin suara yang dianggap berlebihan; untuk bicara dia hanya memakai sekitar 260 MB


def ringankan(pid=None, batas=0):
    """Kembalikan RAM sisa memuat model. Yang masih dipakai ditarik lagi oleh Windows saat disentuh, jadi tidak ada yang rusak."""
    if os.name != "nt":
        return False
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.OpenProcess.restype, k.OpenProcess.argtypes = wintypes.HANDLE, [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k.K32EmptyWorkingSet.argtypes = k.CloseHandle.argtypes = [wintypes.HANDLE]
    k.K32GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
    proses = k.OpenProcess(0x0500, False, pid or os.getpid())       # QUERY_INFORMATION | SET_QUOTA
    if not proses:
        return False
    try:
        info = (ctypes.c_size_t * 9)()                  # PROCESS_MEMORY_COUNTERS (64-bit): [2] = RAM yang sedang dipakai
        if batas and not (k.K32GetProcessMemoryInfo(proses, info, ctypes.sizeof(info)) and info[2] > batas):
            return False
        return bool(k.K32EmptyWorkingSet(proses))
    finally:
        k.CloseHandle(proses)


def ikat_umur(pid):
    """Masukkan proses ke Job Windows, supaya ikut mati walau server ditutup paksa. Kembalikan pegangannya."""
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateJobObjectW.restype = k.OpenProcess.restype = wintypes.HANDLE
    k.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    k.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    job = k.CreateJobObjectW(None, None)
    info = (ctypes.c_byte * 144)()                      # JOBOBJECT_EXTENDED_LIMIT_INFORMATION (64-bit)
    ctypes.c_uint32.from_buffer(info, 16).value = 0x2000    # KILL_ON_JOB_CLOSE
    k.SetInformationJobObject(job, 9, info, 144)
    proses = k.OpenProcess(0x0101, False, pid)          # SET_QUOTA | TERMINATE
    if not (job and proses and k.AssignProcessToJobObject(job, proses)):
        print(f"[mesin] tidak bisa mengikat umur proses (galat {ctypes.get_last_error()})")
    if proses:
        k.CloseHandle(proses)
    return job


class Aivis:
    def __init__(self, suara, exe="", alamat="http://127.0.0.1:10101"):
        self.nama, self.alamat = suara, alamat
        self.exe = Path(exe) if exe else next((p for p in TEMPAT if p.exists()), None)
        self.proses = self.job = self.gaya = self.sesi = None
        self.giliran = asyncio.Lock()
        self.terakhir = self.sesak = -1e9       # kapan terakhir bersuara, dan kapan kartu grafisnya terakhir ketahuan penuh

    @property
    def siap(self):
        return self.gaya is not None and (self.proses is None or self.proses.returncode is None)

    async def _minta(self, cara, jalur, detik=30, **k):
        if self.sesi is None:
            self.sesi = aiohttp.ClientSession()
        async with self.sesi.request(cara, self.alamat + jalur, timeout=aiohttp.ClientTimeout(total=detik), **k) as r:
            r.raise_for_status()
            return await r.read()

    async def _hidup(self):
        try:
            await self._minta("GET", "/version", 2)
            return True
        except (aiohttp.ClientError, asyncio.TimeoutError):
            return False

    async def nyalakan(self):
        """Nyalakan mesin (atau pakai yang sudah menyala), cari suaranya, lalu panaskan. True bila siap."""
        self.gaya = None
        if not self.nama:
            return False
        if not await self._hidup():
            if not (self.exe and self.exe.exists()):
                print("[mesin] AivisSpeech belum terpasang")
                return False
            self.proses = await asyncio.create_subprocess_exec(
                str(self.exe), "--host", "127.0.0.1", "--port", self.alamat.rsplit(":", 1)[1], "--use_gpu",
                cwd=self.exe.parent, stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL,
                creationflags=0x08000000)
            self.job = ikat_umur(self.proses.pid)
            for _ in range(120):
                if self.proses.returncode is not None:
                    print(f"[mesin] AivisSpeech berhenti saat dinyalakan (kode {self.proses.returncode})")
                    return False
                if await self._hidup():
                    break
                await asyncio.sleep(.5)
            else:
                return False
        for s in json.loads(await self._minta("GET", "/speakers")):
            if s["name"].startswith(self.nama):
                gaya = s["styles"][0]["id"]
                await self._buat("準備できたわよ。", gaya, "netral", 60)       # yang pertama lambat, jadi dipancing di sini
                self.gaya = gaya
                self.ringankan(0)
                return True
        print(f"[mesin] suara {self.nama} belum terpasang di AivisSpeech")
        return False

    def ringankan(self, batas=GEMUK):
        """Hanya mesin yang kita nyalakan sendiri, dan hanya selagi dia tidak bersuara."""
        if self.proses and self.proses.returncode is None and not self.giliran.locked():
            return ringankan(self.proses.pid, batas)
        return False

    async def _buat(self, teks, gaya, ekspresi, detik=10):
        q = json.loads(await self._minta("POST", "/audio_query", detik, params={"text": teks, "speaker": gaya}))
        tempo, dinamika, kuat = GERAK.get(ekspresi, GERAK["netral"])
        q.update(speedScale=tempo, tempoDynamicsScale=dinamika, intonationScale=kuat, outputStereo=False)
        return await self._minta("POST", "/synthesis", detik, params={"speaker": gaya}, json=q)

    async def ucapkan(self, teks, ekspresi):
        async with self.giliran:        # satu per satu, supaya kalimat pertama tidak berebut kartu grafis
            try:
                return await self._buat(teks, self.gaya, ekspresi)
            finally:
                self.terakhir = time.monotonic()

    async def hangatkan(self):
        """Bangunkan kartu grafisnya selagi Claude masih berpikir. Sesudah diam beberapa detik, kalimat pertama dua kali lebih lama."""
        kini = time.monotonic()
        if not self.siap or self.giliran.locked() or kini - self.terakhir < 1.5 or kini - self.sesak < 60:
            return
        async with self.giliran:
            try:
                await self._buat("うん。", self.gaya, "netral", 5)
            except (aiohttp.ClientError, asyncio.TimeoutError):
                pass                    # galat sungguhan muncul saat bicara
            self.terakhir = time.monotonic()
            if self.terakhir - kini > 1.2:      # kartu grafisnya dipakai game: pemanasan malah ikut antre
                self.sesak = self.terakhir

    async def tutup(self):
        if self.sesi:
            await self.sesi.close()
        if self.job:                    # menutup Job mematikan mesin beserta anak prosesnya
            ctypes.WinDLL("kernel32").CloseHandle(wintypes.HANDLE(self.job))
            self.job = None
            await self.proses.wait()

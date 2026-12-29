"""Membuat model 3D Tsumii untuk dunianya (web/dunia/tsumii.glb) dengan Blender, tanpa jendela:

    blender -b --factory-startup --python-exit-code 1 --python alat/model/buat_tsumii.py -- web/dunia/tsumii.glb [tsumii.blend] [bob | dua | samping]

Koordinat di sini memakai aturan three.js: x ke kanan, y ke atas, z ke arah kamera. Tinggi badannya kira-kira 2,2.
"""
import math
import random
import sys

import bpy
from mathutils import Vector, noise

LEHER, KEPALA = 1.16, 1.16 + .47                      # tinggi leher dan pusat kepala
RX, RY, RZ = .54, .50, .50                         # jari-jari kepala
HX, HY, HZ = .62, .67, .60                          # permukaan rambut di atas kepala
hexa = lambda h: tuple(((c / 255 + .055) / 1.055) ** 2.4 if c > 10 else c / 3294.6 for c in ((h >> 16) & 255, (h >> 8) & 255, h & 255))
campur = lambda a, b, t: tuple(x + (y - x) * t for x, y in zip(a, b))
halus = lambda x: (lambda q: q * q * (3 - 2 * q))(min(1, max(0, x)))
WARNA = dict(rambut=0x766bb0, rambut_gelap=0x4f4585, rambut_terang=0xb9aee2, kulit=0xffe8ce, jaket=0x4a4668, jaket_gelap=0x353150, toska=0x58b5ad, toska_gelap=0x3a8a88, kemeja=0xfff8ee, rok=0xa595cb, rok_gelap=0x8273b4, dasi=0x5c5488, merah=0xf590ae, emas=0xffd98a)
WARNA = {k: hexa(v) for k, v in WARNA.items()}
random.seed(11)


class Jaring:
    def __init__(self):
        self.p, self.f, self.c, self.h, self.helai = [], [], [], [], (-1, 0)      # h: nomor helai dan letaknya di helai itu (0 akar, 1 ujung)

    def titik(self, p, c):
        self.p.append(tuple(p)); self.c.append(c); self.h.append(self.helai); return len(self.p) - 1

    def kisi(self, n, m, titik, tutup_m=True, balik=False):
        """n baris x m kolom. titik(i, j) -> (letak, warna)"""
        a = len(self.p)
        for i in range(n):
            for j in range(m):
                self.titik(*titik(i, j))
        for i in range(n - 1):
            for j in range(m if tutup_m else m - 1):
                k = (j + 1) % m
                q = (a + i * m + j, a + (i + 1) * m + j, a + (i + 1) * m + k, a + i * m + k)
                self.f.append(q[::-1] if balik else q)
        return a

    def jadikan(self, nama, letak=(0, 0, 0)):
        me = bpy.data.meshes.new(nama)
        me.from_pydata([(x, -z, y) for x, y, z in self.p], [], self.f)
        cat = me.color_attributes.new("Cat", "FLOAT_COLOR", "POINT")
        for i, c in enumerate(self.c):
            cat.data[i].color = (*c, 1)
        if any(h >= 0 for h, _ in self.h):                     # dibaca web/dunia/rambut.js untuk melenturkannya
            for i, n in enumerate(("_HELAI", "_T")):
                me.attributes.new(n, "FLOAT", "POINT").data.foreach_set("value", [float(q[i]) for q in self.h])
        me.shade_smooth()
        o = bpy.data.objects.new(nama, me)
        o.location = (letak[0], -letak[2], letak[1])
        bpy.context.scene.collection.objects.link(o)
        return o


def di_kepala(az, y, angkat=0.0):
    """Titik di permukaan rambut: az sudut dari depan, y tinggi dari pusat kepala. Di bawah telinga rambutnya membulat masuk ke dagu, lalu melebar lagi di atas baju."""
    r = math.sqrt(max(0, 1 - (y / (HY + angkat)) ** 2)) if y > 0 else 1 - .25 * halus(-y / .52) + .25 * halus((-y - .56) / .45)
    return Vector((math.sin(az) * (HX * r + angkat * min(1, r + .2)), y, math.cos(az) * (HZ * r + angkat * min(1, r + .2))))


def lengkung(ks, t):
    """Catmull-Rom melalui titik-titik kendali"""
    n = len(ks) - 1; q = min(n - 1e-6, t * n); i = int(q); u = q - i
    a, b, c, d = ks[max(0, i - 1)], ks[i], ks[i + 1], ks[min(n, i + 2)]
    return .5 * ((2 * b) + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3)


def helai(g, titik, lebar, tebal=.5, warna="rambut", ruas=18, sisi=10, pusat=Vector((0, -.1, 0)), awal=.45, alur=.07, pangkal=.0, lancip=1.9):
    """Sehelai rambut tebal yang meruncing. titik: daftar Vector, dari akar ke ujung."""
    ks = [Vector(p) for p in titik]; benih = random.random() * 50
    dasar, gelap, terang = WARNA["rambut"], WARNA["rambut_gelap"], WARNA["rambut_terang"]
    if warna == "gelap":
        dasar, terang, gelap = campur(dasar, gelap, .42), dasar, gelap
    a = len(g.p); kerangka = None; nomor = max([h for h, _ in g.h], default=-1) + 1
    for i in range(ruas + 1):
        t = i / ruas; g.helai = (nomor, t); p = lengkung(ks, t); s = (lengkung(ks, min(1, t + .02)) - lengkung(ks, max(0, t - .02))).normalized()
        luar = p - Vector((pusat.x, min(p.y, .25) if pusat.y < 0 else pusat.y, pusat.z))
        if luar.length < 1e-4 or luar.cross(s).length < .05:
            luar = kerangka or Vector((0, .3, 1))
        kiri = s.cross(luar).normalized(); n = kiri.cross(s).normalized(); kerangka = n
        w = lebar * (awal + (1 - awal) * halus(t / .32)) * max(0, 1 - t ** lancip) ** .85
        for j in range(sisi):
            f = j / sisi * 2 * math.pi; r = 1 + alur * math.cos(3 * f + 1.2 + t * 2)
            v = p + kiri * math.cos(f) * w * r + n * math.sin(f) * w * tebal * r
            garis = noise.noise(Vector((j * 1.9 + benih, t * 3.2, benih))) * .5 + noise.noise(Vector((j * .8 + benih, t * 9, benih * 2))) * .25
            c = campur(gelap, dasar, .4 + .6 * halus((t + pangkal) / .4) - .35 * halus(-math.sin(f) * .5 + .5 - .35)); kilau = math.exp(-((t - .3) / .13) ** 2) * .45; c = campur(c, terang, min(1, max(0, .02 + garis * 1.15 + (.34 + kilau) * max(0, math.sin(f)) + .3 * t ** 2)) * .95)
            g.titik(v, c)
    for i in range(ruas):
        for j in range(sisi):
            k = (j + 1) % sisi; A, B = a + i * sisi, a + (i + 1) * sisi
            g.f.append((A + j, A + k, B + k, B + j))
    g.helai = (nomor, 0.0); z = g.titik(ks[0], gelap); g.helai = (-1, 0)
    for j in range(sisi):
        g.f.append((z, a + (j + 1) % sisi, a + j))


R = lambda *isi: [di_kepala(*k) for k in isi]


def pipi(g, S):
    """Helai yang melingkar ke pipi dan dua yang mencuat di telinga, sama di semua gaya."""
    helai(g, S((.8, .46, .01), (1.02, .18, .06), (1.02, -.10, .08), (.88, -.27, .065), (.62, -.315, .05)), .125, .45, ruas=20)
    helai(g, S((1.2, .24, .0), (1.42, .07, .09), (1.5, -.05, .2), (1.52, -.05, .32), (1.52, .06, .42)), .125, .5, ruas=18)


def belahan(g, sampai, tebal=.3):
    """Rambut belakang yang disisir rapat dari ubun-ubun ke tengkuk atau ke ikatannya. sampai(geser) -> titik-titik lanjutannya."""
    for geser in (-1.62, -1.16, -.7, -.23, .23, .7, 1.16, 1.62):
        helai(g, R((math.pi + geser * .4, .62, .0), (math.pi + geser * .75, .47, .0), (math.pi + geser, .2, .04), *sampai(geser)), .25, tebal, ruas=22, sisi=12, lancip=2.2)


def bob(hasil):
    """Pendek sebatas dagu dan mengembang: lapisan dalam melengkung masuk ke leher, ujung-ujung luarnya melentik bergantian."""
    g = Jaring()
    for i in range(8):
        az = math.pi + (i - 3.5) * .44
        helai(g, R((az, .2, -.05), (az, -.2, .0), (az + .05, -.45, .0), (az, -.62, -.06)), .24, .34, "gelap", 14)
    for i, geser in enumerate((-1.5, -1.0, -.5, 0, .5, 1.0, 1.5)):
        az = math.pi + geser; b = .1 * (-1) ** i
        helai(g, R((math.pi + geser * .4, .62, .0), (math.pi + geser * .75, .47, .01), (az * .97 + .03 * math.pi, .2, .07), (az, -.12, .13), (az + b, -.42, .10), (az + b * 2.6, -.60 - .04 * (i % 2), .10)), .285, .36, ruas=26, sisi=12, lancip=1.7)
    for i, geser in enumerate((-1.25, -.75, -.25, .25, .75, 1.25)):          # ujung-ujung yang melentik keluar
        az = math.pi + geser; b = .16 * (-1) ** i
        helai(g, R((az, .12, .02), (az, -.18, .1), (az + b * .5, -.42, .15), (az + b, -.52, .25), (az + b * 1.7, -.45, .35)), .12, .5, ruas=18, awal=.25)
    hasil["RambutBelakang"] = g
    for s, nama in ((1, "RambutKanan"), (-1, "RambutKiri")):
        g = Jaring(); S = lambda *isi: R(*[(s * a, y, l) for a, y, l in isi]); pipi(g, S)
        helai(g, S((1.0, .55, .0), (1.45, .26, .04), (1.6, -.1, .12), (1.45, -.38, .10), (1.2, -.55, .05)), .235, .4, ruas=24, sisi=12, lancip=1.8)
        helai(g, S((.7, .55, .01), (1.08, .29, .045), (1.24, -.06, .11), (1.12, -.36, .09), (.84, -.5, .06)), .175, .45, ruas=24, sisi=12, lancip=1.7)
        helai(g, S((1.4, .0, .04), (1.5, -.26, .13), (1.45, -.45, .19), (1.42, -.5, .3), (1.42, -.4, .39)), .115, .5, ruas=18)
        hasil[nama] = g


def ekor(g, s, simpul, arah, panjang=1.0, tebal=1.0):
    """Seikat rambut dari simpulnya: menggembung dulu, lalu meruncing dan melentik."""
    for dx, dz, w, l, b in ((0, 0, .17, 1.0, .10), (.07, .09, .14, .9, -.12), (-.06, .08, .13, .82, .14), (.06, -.09, .14, .94, -.08), (-.07, -.07, .12, .78, .12)):
        X, Y, Z = simpul; l *= panjang; dx, dz = dx * tebal, dz * tebal
        helai(g, [Vector((X, Y, Z)), Vector((X + s * (.10 + dx * .6), Y - .05, Z + arah * .06 + dz)), Vector((X + s * (.17 + dx * 1.7), Y - .25 * l, Z + arah * .16 + dz * 1.7)), Vector((X + s * (.12 + dx * 1.8), Y - .5 * l, Z + arah * .2 + dz * 1.8)), Vector((X + s * (.12 + dx + b), Y - .72 * l, Z + arah * .2 + dz * 1.3 + b * .5))], w * tebal, .62, ruas=22, sisi=10, awal=.5, lancip=1.7)


def pita(g, s, simpul):
    for q, jari in (((0, 0, 0), (.075, .085, .085)), ((.0, .02, .12), (.05, .085, .115)), ((.0, .02, -.12), (.05, .085, .115))):
        def titik(i, j):
            f, a = math.pi * i / 8, j / 14 * 2 * math.pi
            return (simpul[0] + s * .05 + q[0] + math.sin(f) * math.cos(a) * jari[0], simpul[1] + q[1] + math.cos(f) * jari[1], simpul[2] + q[2] + math.sin(f) * math.sin(a) * jari[2]), campur(WARNA["toska"], WARNA["toska_gelap"], .25 - .3 * math.cos(f))
        g.kisi(9, 14, titik)


def kuncir_dua(hasil):
    """Dua kuncir rendah dengan pita toska."""
    g = Jaring(); belahan(g, lambda q: ((math.pi + q * 1.12, -.12, .05), (math.pi + math.copysign(1.35, q) * .5 + q * .6, -.36, .03), (math.pi + math.copysign(1.35, q), -.40, .0))); hasil["RambutBelakang"] = g; h = Jaring()
    for s, nama in ((1, "RambutKanan"), (-1, "RambutKiri")):
        g = Jaring(); S = lambda *isi: R(*[(s * a, y, l) for a, y, l in isi]); pipi(g, S); simpul = tuple(di_kepala(s * 1.8, -.36, .05))
        helai(g, S((1.0, .55, .0), (1.45, .26, .04), (1.6, -.08, .08), (1.75, -.36, .03)), .22, .36, ruas=20, sisi=12, lancip=2.4)
        helai(g, S((.75, .5, .01), (1.1, .25, .05), (1.2, -.08, .09), (1.1, -.36, .07), (1.0, -.58, .08)), .11, .5, ruas=20, lancip=1.6)
        ekor(g, s, simpul, .4); pita(h, s, simpul); hasil[nama] = g
    hasil["Pita"] = h


def kuncir_samping(hasil):
    """Satu kuncir longgar yang jatuh di depan bahu kiri, di seberang bunganya."""
    g = Jaring(); belahan(g, lambda q: ((math.pi + q, -.14, .05), (math.pi + q * .8 + .35, -.38, .03), (math.pi + q * .5 + .8, -.48, .0))); hasil["RambutBelakang"] = g; h = Jaring()
    for s, nama in ((1, "RambutKanan"), (-1, "RambutKiri")):
        g = Jaring(); S = lambda *isi: R(*[(s * a, y, l) for a, y, l in isi]); pipi(g, S)
        helai(g, S((1.0, .55, .0), (1.45, .26, .04), (1.6, -.08, .08), (1.7, -.4, .02)), .22, .36, ruas=20, sisi=12, lancip=2.2)
        helai(g, S((.75, .5, .01), (1.1, .25, .05), (1.2, -.08, .09), (1.1, -.36, .07), (1.0, -.58, .08)), .11, .5, ruas=20, lancip=1.6)
        if s < 0:
            simpul = tuple(di_kepala(-1.45, -.42, .06)); ekor(g, -1, simpul, 1.0, 1.12, 1.25); pita(h, -1, simpul)
        hasil[nama] = g
    hasil["Pita"] = h


def rambut(gaya):
    hasil = {}
    # kubah tipis di bawah helai-helainya: tinggi di dahi, rendah di tengkuk
    g = Jaring()
    def kubah(i, j):
        a = -math.pi + j / 40 * 2 * math.pi; batas = .30 - .82 * halus((abs(a) - .75) / .7); y = HY * .985 * math.cos(math.acos(max(-1, min(1, batas / HY))) * i / 11) if i else HY * .985
        return di_kepala(a, y, -.012), campur(WARNA["rambut"], WARNA["rambut_gelap"], .35 + .3 * noise.noise(Vector((a * 2, y * 4, 0))))
    g.kisi(12, 40, kubah)
    # helai besar di ubun-ubun, menutup sisi kepala
    for az, l in ((1.75, .2), (-1.75, .2), (2.35, .22), (-2.35, .22), (2.95, .22), (-2.9, .22)):
        helai(g, R((az * .8, .6, .0), (az, .42, -.02), (az * 1.02, -.02, .05), (az, -.38, .03)), l, .36, ruas=14)
    hasil["RambutKubah"] = g
    {"bob": bob, "dua": kuncir_dua, "samping": kuncir_samping}[gaya](hasil)
    # poni: tersibak dari ubun-ubun, lebar lalu runcing, ujungnya melengkung
    g = Jaring()
    for a0, a1, a2, y, l, lentik in ((-.5, -1.02, -1.02, -.17, .17, .10), (-.3, -.56, -.6, .03, .19, .1), (-.05, -.1, -.1, .0, .19, .1), (.42, .98, .98, -.16, .165, -.10), (.28, .66, .68, .02, .18, -.1), (.14, .3, .32, .06, .17, -.1)):
        helai(g, R((a0, .65, .0), ((a0 + a1) / 2, .52, .02), (a1, .28, .07), (a2, y + .1, .075), (a2 + lentik, y - .045, .06)), l * 1.08, .36, ruas=24, sisi=12, awal=.7, lancip=1.35)
    for a, b, y in ((-.42, -.4, .06), (.48, .44, .06)):
        helai(g, R((a * .6, .55, .04), (a, .34, .105), (b, y + .06, .125), (b + .13, y, .115)), .055, .5, ruas=14)
    hasil["Poni"] = g
    # yang selalu mencuat: sabit besar, tandanya Tsumii
    g = Jaring()
    helai(g, [Vector(v) for v in ((-.02, -.06, .02), (-.09, .1, .02), (-.05, .27, .03), (.12, .37, .04), (.32, .33, .05), (.45, .2, .06))], .095, .72, ruas=22, sisi=12, pusat=Vector((.16, .05, -1)), awal=.8)
    helai(g, [Vector(v) for v in ((.03, -.05, .0), (.1, .06, .0), (.2, .12, .01), (.31, .1, .02))], .05, .7, ruas=12, pusat=Vector((.16, .0, -1)), awal=.8)
    hasil["Mencuat"] = g
    return hasil


def putar(g, profil, m, warna, dari=0, sejauh=2 * math.pi, ubah=None, balik=False, penuh=True):
    n = len(profil)
    def titik(i, j):
        a = dari + j / (m if penuh else m - 1) * sejauh; r, y = profil[i]
        if ubah:
            r, y = ubah(a, r, y, i / (n - 1))
        return (math.sin(a) * r, y, math.cos(a) * r), warna(a, i / (n - 1), y) if callable(warna) else warna
    return g.kisi(n, m, titik, penuh, balik)


def bercak(a, y, benih, kuat=.5):
    return kuat * (noise.noise(Vector((math.sin(a) * 2.2, y * 3.4 + benih, math.cos(a) * 2.2))) + .6 * noise.noise(Vector((math.sin(a) * 6, y * 5 + benih, math.cos(a) * 6))))


JR = ((.70, .004), (.742, .014), (.748, .04), (.72, .13), (.665, .3), (.595, .5), (.51, .72), (.42, .93), (.33, 1.08), (.26, 1.17), (.2, 1.2))
def jari_rok(y):
    for (r, a), (q, b) in zip(JR[2:], JR[3:]):
        if y <= b:
            return r + (q - r) * max(0, y - a) / (b - a)
    return .2


def baju():
    hasil = {}; W = WARNA
    # rok: kerucut lembut, bawahnya sedikit bergelombang
    g = Jaring(); lipit = lambda a, r, y, t: (r * (1 + .014 * math.cos(9 * a + .6) * halus(1 - y / .7)), y)
    prof = [(0, .012), (.5, .008)] + list(JR)
    # rapatkan barisnya supaya sapuan warnanya halus
    prof2 = [prof[0]]
    for a, b in zip(prof, prof[1:]):
        k = max(1, round(math.dist(a, b) / .07)); prof2 += [(a[0] + (b[0] - a[0]) * i / k, a[1] + (b[1] - a[1]) * i / k) for i in range(1, k + 1)]
    putar(g, prof2, 56, lambda a, t, y: campur(campur(W["rok_gelap"], W["rok"], halus(y / .55 + .25)), (1, .93, 1), max(0, bercak(a, y, 3, .35))), ubah=lipit)
    hasil["Rok"] = g
    # jaket: jubah pendek yang jatuh lembut, terbuka di depan, kelimannya melengkung turun ke sudut-sudutnya
    g, trim = Jaring(), Jaring(); m = 61; buka = .2
    def jubah(luar, tepi=False):
        n = 5 if tepi else 20
        def titik(i, j):
            u = j / (m - 1); q = abs(u - .5) * 2; s = i / (n - 1); s = .925 + .075 * s if tepi else s * .925
            lebar = buka + .17 * s                                         # celah di depan melebar ke bawah
            a = lebar + u * (2 * math.pi - 2 * lebar)
            bawah = .33 - .13 * halus((q - .62) / .38) + .02 * math.cos(6 * a); y = 1.17 + (bawah - 1.17) * s ** .94
            r = jari_rok(y) + .035 + .075 * s ** 1.6 * (1 + .35 * math.cos(6 * a + .5)) + .03 * math.sin(math.pi * s) + (0 if luar else -.03) + (.008 if tepi and luar else 0)
            if tepi:
                c = campur(W["toska"], W["toska_gelap"], .35 + bercak(a, y, 9, .6))
            else:
                c = campur(campur(W["jaket"], W["jaket_gelap"], .1 + .5 * s * (1 - halus(q)) + bercak(a, y, 5, .7)), W["rok"], .10 * halus(1 - s))
            return (math.sin(a) * r, y, math.cos(a) * r), c if luar else campur(c, (0, 0, 0), .3)
        return n, titik
    for h, tepi in ((g, False), (trim, True)):
        n, f = jubah(True, tepi); A = h.kisi(n, m, f, False); n, f = jubah(False, tepi); B = h.kisi(n, m, f, False, True)
        baris = [(i * m, (i + 1) * m) for i in range(n - 1)]
        for p, q in baris:                                                    # tutup sisi celah di depan
            h.f.append((A + p, B + p, B + q, A + q)); h.f.append((A + p + m - 1, A + q + m - 1, B + q + m - 1, B + p + m - 1))
        for j in range(m - 1):
            e = (n - 1) * m; h.f.append((A + e + j, B + e + j, B + e + j + 1, A + e + j + 1))
    hasil["Jaket"], hasil["Keliman"] = g, trim
    # kemeja dan dasi di celah jaketnya
    g = Jaring()
    putar(g, [(jari_rok(y) + .012, y) for y in (.70, .78, .87, .96, 1.05, 1.13)], 15, lambda a, t, y: campur(W["kemeja"], W["rok"], .12 * (1 - t)), -.27, .54, ubah=lambda a, r, y, t: (r - .012 * halus(t * 2 - 1), y + (1 - t) * .13 * (abs(a) / .27)), balik=True, penuh=False)
    hasil["Kemeja"] = g
    g = Jaring()
    prof = [(.005, .56, .05), (.075, .66, .055), (.066, .8, .05), (.05, .93, .045), (.043, 1.0, .05), (.06, 1.03, .06), (.05, 1.07, .055)]
    g.kisi(len(prof), 10, lambda i, j: (((lambda w, y, d, f: (math.cos(f) * w, y, jari_rok(y) + .03 + math.sin(f) * d * .5))(*prof[i], j / 10 * 2 * math.pi)), campur(W["dasi"], W["jaket_gelap"], .3 * (1 - i / 6))), balik=True)
    hasil["Dasi"] = g
    # syal: gelung tebal di leher, simpul, dua sayap pita, dua ekor pendek
    g = Jaring()
    def gelung(i, j):
        f, a = i / 12 * 2 * math.pi, j / 36 * 2 * math.pi; r = .27 + .085 * math.cos(f) * (1 + .1 * math.sin(3 * a)); y = 1.165 + .07 * math.sin(f) - .035 * math.cos(a)
        return (math.sin(a) * r, y, math.cos(a) * r), campur(W["toska"], W["toska_gelap"], .3 - .3 * math.sin(f) + bercak(a, y, 2, .5))
    g.kisi(13, 36, gelung, balik=True)
    def gumpal(pusat, jari, putar_z=0, w="toska", n=9, m=14):
        c0, s0 = math.cos(putar_z), math.sin(putar_z)
        def titik(i, j):
            f, a = math.pi * i / (n - 1), j / m * 2 * math.pi; x, y, z = math.sin(f) * math.cos(a) * jari[0], math.cos(f) * jari[1], math.sin(f) * math.sin(a) * jari[2]
            return (pusat[0] + x * c0 - y * s0, pusat[1] + x * s0 + y * c0, pusat[2] + z), campur(W[w], W["toska_gelap"] if w == "toska" else W[w], .25 - .3 * math.cos(f))
        g.kisi(n, m, titik, balik=False)
    for s in (-1, 1):
        ks = [Vector((0, 1.09, .39)), Vector((.12 * s, 1.15, .45)), Vector((.26 * s, 1.12, .43)), Vector((.345 * s, 1.02, .37)), Vector((.36 * s, .94, .33))]
        a = len(g.p); ruas, sisi = 16, 12
        for i in range(ruas + 1):
            t = i / ruas; p = lengkung(ks, t); d = (lengkung(ks, min(1, t + .02)) - lengkung(ks, max(0, t - .02))).normalized(); luar = Vector((.35 * s, .25, 1)); kiri = d.cross(luar).normalized(); n = kiri.cross(d).normalized(); w = .108 * math.sin(math.pi * min(.985, .1 + t * .885)) ** .7
            for j in range(sisi):
                f = j / sisi * 2 * math.pi; g.titik(p + kiri * math.cos(f) * w + n * math.sin(f) * w * .38, campur(W["toska"], W["toska_gelap"], min(1, max(0, .55 - .55 * math.sin(f) * .6 - .5 * halus(t * 2.2) + .2 * noise.noise(Vector((j, t * 6, s)))))))
        for i in range(ruas):
            for j in range(sisi):
                k = (j + 1) % sisi; A, B = a + i * sisi, a + (i + 1) * sisi; g.f.append((A + j, A + k, B + k, B + j))
    gumpal((0, 1.09, .445), (.075, .07, .06))
    hasil["Syal"] = g
    return hasil


def kecil():
    hasil = {}; W = WARNA
    # kulit kepala
    g = Jaring()
    def kepala(i, j):
        f, a = math.pi * i / 23, j / 40 * 2 * math.pi; y = math.cos(f); pipi = 1 + .035 * math.exp(-((y + .38) / .3) ** 2)
        return (math.sin(f) * math.sin(a) * RX * pipi, y * RY, math.sin(f) * math.cos(a) * RZ), W["kulit"]
    g.kisi(24, 40, kepala); hasil["Kepala"] = g
    # tangan: bola lembut di ujung manset
    g = Jaring()
    g.kisi(12, 18, lambda i, j: (((lambda f, a: (math.sin(f) * math.sin(a) * .122, math.cos(f) * .118, math.sin(f) * math.cos(a) * .122))(math.pi * i / 11, j / 18 * 2 * math.pi)), W["kulit"]))
    hasil["Tangan"] = g
    g = Jaring(); putar(g, [(.05, .235), (.095, .225), (.118, .17), (.135, .115), (.14, .09), (.1, .085)], 18, lambda a, t, y: campur(W["jaket"], W["jaket_gelap"], .4 * t), balik=False)
    putar(g, [(.1, .108), (.146, .108), (.153, .092), (.148, .072), (.1, .07)], 18, W["toska"]); hasil["Manset"] = g
    # bunga lima kelopak dan dua jepit
    g = Jaring()
    for i in range(5):
        b = i * 2 * math.pi / 5
        def kelopak(p, q):
            f, a = math.pi * p / 7, q / 12 * 2 * math.pi; x, y, z = math.sin(f) * math.cos(a) * .078, math.cos(f) * .088 + .092, math.sin(f) * math.sin(a) * .036 + .03 * (math.cos(f) * .5 + .5)
            return (x * math.cos(b) - y * math.sin(b), x * math.sin(b) + y * math.cos(b), z), campur(hexa(0xe56a92), hexa(0xffb3c8), halus((math.cos(f) + 1) * .62))
        g.kisi(8, 12, kelopak)
    g.kisi(7, 12, lambda i, j: (((lambda f, a: (math.sin(f) * math.cos(a) * .046, math.cos(f) * .046, .03 + math.sin(f) * math.sin(a) * .036))(math.pi * i / 6, j / 12 * 2 * math.pi)), W["emas"]))
    hasil["Bunga"] = g
    g = Jaring()
    for k in (0, 1):
        g.kisi(9, 10, lambda i, j: (((lambda x, f: (x * .125, -.085 * k + math.cos(f) * .023 * (1 - abs(x) ** 6) ** .5, math.sin(f) * .02 * (1 - abs(x) ** 6) ** .5 - .05 * x * x))(-1 + 2 * i / 8, j / 10 * 2 * math.pi)), W["kemeja"]))
    hasil["Jepit"] = g
    return hasil


def lukis_bayangan(semua, sembunyi):
    """Bayangan di lekuk-lekuknya dilukis ke titik modelnya: digelapkan ke ungu kemerahan, bukan ke hitam."""
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = 48; sc.world = sc.world or bpy.data.worlds.new("Dunia"); sc.world.light_settings.distance = .42
    p = bpy.context.preferences.addons["cycles"].preferences
    try:
        p.compute_device_type = "OPTIX"; p.get_devices(); [setattr(d, "use", d.type == "OPTIX") for d in p.devices]; sc.cycles.device = "GPU"
    except TypeError:
        pass
    m = bpy.data.materials.new("M_Tsumii"); m.use_nodes = True; hasil = {}
    for o in semua:
        o.data.materials.append(m); o.hide_render = o.name in sembunyi
    for o in semua:
        o.hide_render = False; a = o.data.color_attributes.new("Teduh", "FLOAT_COLOR", "POINT"); o.data.color_attributes.active_color = a
        bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.object.bake(type="AO", target="VERTEX_COLORS"); o.hide_render = o.name in sembunyi
    for o in semua:
        kulit = o.name.startswith(("Kepala", "Tangan")); teduh = [x.color[0] for x in o.data.color_attributes["Teduh"].data]; cat = o.data.color_attributes["Cat"]
        kuat = .05 if kulit else .8; hasil[o.name] = round(sum(teduh) / len(teduh), 2)
        for i, t in enumerate(teduh):
            c = cat.data[i].color; k = kuat * (1 - halus(min(1, t * 1.12))); gelap = (c[0] * .42, c[1] * .3, c[2] * .46)
            cat.data[i].color = (*campur(c[:3], gelap, k), 1)
        o.data.color_attributes.remove(o.data.color_attributes["Teduh"]); o.data.color_attributes.active_color = o.data.color_attributes["Cat"]; o.data.color_attributes.render_color_index = 0
    return hasil


def main():
    keluar = sys.argv[sys.argv.index("--") + 1:]; gaya = keluar[2] if len(keluar) > 2 else "samping"
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.preferences.addon_enable(module="cycles"); bpy.context.preferences.filepaths.save_version = 0
    pusat = (0, KEPALA, 0); semua = []
    for nama, g in rambut(gaya).items():
        semua.append(g.jadikan(nama, (pusat[0], pusat[1] + (.63 if nama == "Mencuat" else 0), 0)))
    semua += [g.jadikan(nama) for nama, g in baju().items()]
    for nama, g in kecil().items():
        semua.append(g.jadikan(nama, {"Kepala": pusat, "Tangan": (1.6, .4, 0), "Manset": (1.6, .4, 0), "Bunga": (3, 1, 0), "Jepit": (3, 2, 0)}[nama]))
    for o in semua:                                         # arah permukaan dan titik kembar
        bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.remove_doubles(threshold=1e-5); bpy.ops.mesh.normals_make_consistent(inside=False) if o.name not in ("Kemeja",) else None; bpy.ops.object.mode_set(mode="OBJECT")
    print("teduh", lukis_bayangan(semua, set()))
    print("titik", sum(len(o.data.vertices) for o in semua), "segitiga", sum(len(p.vertices) - 2 for o in semua for p in o.data.polygons))
    if len(keluar) > 1:
        bpy.ops.wm.save_as_mainfile(filepath=keluar[1], compress=True)
    bpy.ops.export_scene.gltf(filepath=keluar[0], export_format="GLB", export_yup=True, export_apply=False, export_texcoords=False, export_animations=False, export_vertex_color="ACTIVE", export_attributes=True, export_materials="PLACEHOLDER")


main()

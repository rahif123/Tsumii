"""Menduga keadaan pengguna dari kata-katanya sendiri, dengan aturan biasa di laptop ini.

Hasilnya dugaan, bukan pembacaan perasaan, dan tidak pernah disimpan: yang dicatat ke berkas hanya permintaan yang dia ucapkan
sendiri soal cara mengobrol. Diam, jawaban singkat, dan raut muka tidak dianggap tanda apa pun.
"""
import re

_r = lambda pola: re.compile(rf"\b(?:{pola})", re.I)
# emosi: (valensi, gairah, kendali dari -1 sampai 1; yang mungkin dibutuhkan; tandanya dalam ucapan)
EMOSI = {
    "lelah": ((-.5, -.6, -.4), "istirahat, atau sekadar diakui bahwa harinya berat", _r(r"cap(?:e|ek)k?\b(?! deh)|lelah|letih|ngos-?ngosan|burn ?out|tepar\b|drop banget")),
    "frustrasi": ((-.6, .6, -.4), "didengarkan dulu sebelum diberi jalan keluar", _r(r"(?:masih|tetep|tetap|malah|selalu) (?:aja )?(?:gagal|error|salah|ga(?:k)? bisa)|gagal (?:lagi|terus|mulu)|frustrasi|frustasi|stu?ck\b|buntu\b|mentok\b|"
                                                                                   r"udah (?:coba|nyoba|usaha|berusaha).{0,40}(?:tapi|gagal|ga(?:k)?\b|nggak)")),
    "kecewa": ((-.6, -.2, -.3), "ruang untuk harapan yang tidak kesampaian", _r(r"kecewa|ditolak\b|ga(?:k)? (?:lolos|lulus|keterima|jadi)\b|nggak (?:lolos|lulus|keterima|jadi)\b|padahal (?:udah|sudah)|zonk\b")),
    "marah": ((-.6, .8, .3), "didengar tanpa disuruh tenang", _r(r"marah\b|kesel|kesal|sebel\b|emosi (?:banget|gw|gue|aku)|jengkel|nyebelin|ga(?:k)? adil|muak\b")),
    "cemas": ((-.5, .6, -.6), "kejelasan atas hal yang belum pasti", _r(r"cemas|khawatir|kuatir|takut\b|deg-?degan|gugup|nervous|panik|overthinking|kepikiran terus|was-?was|gelisah")),
    "sedih": ((-.7, -.3, -.5), "teman bicara, atau waktu sendiri", _r(r"sedih|nangis|galau|patah hati|nyesek|down (?:banget|nih)|terpuruk|hancur (?:banget|rasanya)")),
    "kesepian": ((-.6, -.3, -.4), "merasa ada yang sungguh memperhatikan", _r(r"kesepian|sendirian (?:terus|mulu|aja)|ga(?:k)? (?:ada|punya) (?:temen|teman|yang (?:ngerti|peduli))|nggak (?:ada|punya) (?:temen|teman|yang (?:ngerti|peduli))")),
    "berduka": ((-.8, -.2, -.7), "ditemani tanpa ditenangkan buru-buru", _r(r"meninggal\b|wafat\b|berpulang|berduka|kehilangan (?:ayah|ibu|kakek|nenek|kakak|adik|temen|teman|sahabat)")),
    "malu": ((-.4, .4, -.6), "tidak dijadikan bahan ledekan soal itu", _r(r"malu-?maluin|malu banget|dipermalukan|diketawain|salah ngomong di depan")),
    "menyalahkan diri": ((-.7, .1, -.6), "diperlakukan sebaik dia memperlakukan teman", _r(r"(?:ini )?(?:semua )?salah(?:ku| aku| gue| gw)\b|aku (?:emang |memang )?(?:bodoh|bego|goblok|payah|ga(?:k)? berguna|nggak berguna|gagal)|nyesel|menyesal|merasa bersalah")),
    "senang": ((.8, .5, .4), "ikut merayakan", _r(r"seneng|senang\b|happy|bahagia|yeay|yey\b|asik+\b|asyik+\b|alhamdulillah")),
    "bangga": ((.8, .5, .6), "usahanya diakui", _r(r"(?:akhirnya|udah|sudah) (?:lolos|lulus|keterima|diterima|berhasil|selesai|kelar|jadi|bisa)\b|berhasil\b|juara\b|menang lomba|bangga")),
    "lega": ((.6, -.4, .3), "menikmati leganya", _r(r"\blega\b|untung(?:nya)? (?:udah|sudah|aja)|syukurlah")),
    "malas": ((-.2, -.5, -.2), "alasan yang terasa miliknya sendiri", _r(r"mager|males|malas\b|ga(?:k)? (?:semangat|mood|niat)|nggak (?:semangat|mood|niat)|nunda|ntar(?:an)? (?:aja|dulu) (?:ngerjain|tugas)")),
    "bingung arah": ((-.3, .3, -.5), "ditemani berpikir, bukan diputuskan", _r(r"masa depan|bingung (?:mau|harus|milih|pilih)|abis lulus|habis lulus|quarter ?life|salah jurusan|ga(?:k)? tau mau (?:jadi|kerja) apa")),
}
SANGKAL = re.compile(r"(?:ga(?:k)?|nggak|enggak|tidak|bukan|ndak|gausah|jangan)\s*$", re.I)
KRISIS = re.compile(r"bunuh diri|(?:pengen|pingin|ingin|mau|mending(?:an)?)(?: aku| gue| gw)? mati(?: aja| saja)?\b(?! (?:ketawa|penasaran|lampu|listrik|gaya))|ga(?:k)? (?:mau|pengen|ingin|sanggup) hidup|nggak (?:mau|pengen|ingin|sanggup) hidup|"
                    r"cap(?:e|ek)k? hidup|akhiri (?:hidup|semua(?:nya)? ini)|nyakitin diri|menyakiti diri|self.?harm|lebih baik (?:aku )?(?:ga|gak|nggak|tidak) ada", re.I)
BANTUAN = ("Ini serius: berhenti bercanda, jangan jutek, dan jangan menyangkal bahwa kamu peduli. Kalimat pendek dan lembut. Akui yang dia rasakan, lalu tanyakan langsung dan tenang apakah dia sedang berpikir "
           "untuk menyakiti dirinya dan apakah dia aman sekarang. Kamu AI dan tidak bisa menjaganya sendirian: minta dia menghubungi orang yang dia percaya sekarang juga, dan sebut layanan Healing119, telepon 119 lalu "
           "ekstensi 8, 24 jam. Kalau dalam bahaya saat ini, ke IGD terdekat. Jangan berjanji merahasiakan, jangan berceramah, jangan mendiagnosis, dan jangan pindah topik.")
# Yang dia minta sendiri soal cara mengobrol: (kunci, kalimatnya, tanda)
KESUKAAN = (("dengar", "Saat dia bercerita hal berat, dia mau didengarkan, bukan langsung diberi solusi atau nasihat", re.compile(
    r"(?:ga|gak|nggak|gausah|jangan)(?: usah| perlu)? (?:di)?(?:kasih |ngasih |beri )?(?:solusi|saran|nasi?hat\w*|ceramah\w*|nasehat\w*)|(?:cuma|hanya|pengen|pengin|mau) (?:cerita|curhat|didenger\w*|didengar\w*) (?:aja|doang|saja)", re.I)),
    ("solusi", "Saat ada masalah, dia mau langsung ke solusinya", re.compile(r"langsung (?:aja |ke )?(?:ke )?(?:solusi|intinya|jawabannya)", re.I)),
    ("tanya", "Dia tidak suka ditanya terus-menerus", re.compile(r"jangan (?:banyak |kebanyakan )?(?:tanya|nanya)\w*(?: terus| mulu| melulu)?|(?:tanya|nanya) (?:mulu|melulu|terus) (?:sih|deh)", re.I)),
    ("serius", "Kalau dia bilang serius, berhenti bercanda", re.compile(r"(?:jangan|ga usah|gak usah|nggak usah) (?:be?r?canda|becanda|ngeledek|ledekin)\w*", re.I)))
COCOK = re.compile(r"\bmakasih|\bterima ?kasih|\bthanks|\b(?:iya|ya|nah) (?:bener|benar|betul|sih|juga)|\bmendingan\b|\blebih (?:tenang|baik|enakan|lega)|\bkamu (?:ngerti|paham|baik|pengertian)", re.I)
MELESET = re.compile(r"\bbukan (?:gitu|itu|begitu)|\bga(?:k)? nyambung|\bnggak nyambung|\bsok (?:tau|tahu)|\bapaan sih|\bceramah|\budah ah\b|\bga(?:k)? ngerti (?:aku|kamu)|\bkok malah", re.I)


def duga(teks):
    """[emosi] yang mungkin, paling banyak dua, dari yang pertama disebut."""
    ada = []
    for nama, (_, _, tanda) in EMOSI.items():
        if (m := tanda.search(teks)) and not SANGKAL.search(teks[:m.start()]):
            ada.append((m.start(), nama))
    return [nama for _, nama in sorted(ada)[:2]]


def sebut(emosi):
    """Dugaan itu dalam kata-kata, dengan kerendahan hati yang semestinya."""
    v, a, d = (sum(EMOSI[e][0][i] for e in emosi) / len(emosi) for i in range(3))
    nada = ("berat" if v < -.3 else "menyenangkan" if v > .3 else "campur aduk") + (", tegang" if a > .3 else ", tenaganya rendah" if a < -.25 else "") + (", dan terasa di luar kendalinya" if d < -.35 else "")
    return (f"Dugaan dari kata-katanya, belum pasti: mungkin {' atau '.join(emosi)} (keadaannya {nada}). Yang mungkin dibutuhkan: {'; '.join(EMOSI[e][1] for e in emosi)}. "
            "Jangan menyatakan perasaannya sebagai kepastian, dan jangan mendiagnosis; kalau perlu, tanya.")

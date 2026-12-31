"""Rekam ucapan pendek Tsumii untuk chibi di halaman web (web/suara), dengan suara AivisSpeech 花音.

    python -m alat.suara_web            # semuanya
    python -m alat.suara_web dunia      # hanya untuk dunia 3D-nya (web/dunia/demo.js)

Kalimatnya sama dengan SERUAN di saga/suara.py, ditambah sapaan khusus halaman web. Terjemahan Inggrisnya ditulis di sini.
"""
import asyncio
import json
import os
import sys
from pathlib import Path

import av
import io

from saga.mesin import Aivis
from saga.suara import SERUAN

WEB = Path(__file__).resolve().parent.parent / "web/suara"
KHUSUS = {
    "sapa": [("だ、誰？……べ、別に、待ってたわけじゃないから。", "S-siapa? ...B-bukannya aku nungguin kamu, ya.", "kaget"),
             ("あ、来たの？ちょっとだけ、遊んであげる。", "Oh, kamu datang? Ya udah, kutemani main sebentar.", "senyum")],
    "pulang": [("もう終わり？……また来なさいよ。", "Udahan? ...Datang lagi, ya.", "malu")],
}
INGGRIS = {
    "だ、誰？……べ、別に、待ってたわけじゃないから。": "W-who's there? ...I wasn't waiting for you or anything.", "あ、来たの？ちょっとだけ、遊んであげる。": "Oh, you came? Fine, I'll play with you for a bit.",
    "もう終わり？……また来なさいよ。": "Done already? ...Come back sometime.",
    "ちょっ……な、なに撫でてるのよ。": "H-hey... why are you petting me?!", "べ、別に嬉しくなんかないから。": "I-it's not like I'm happy about it.", "も、もうちょっとだけなら……。": "J-just a little longer is... fine.",
    "もう、しつこい！": "Ugh, you're so persistent!", "つつかないでってば！": "I said stop poking me!", "ふん、もう知らない！": "Hmph, do whatever you want!",
    "目が、回る……。": "Everything's... spinning...", "投げないでよ、ばか！": "Don't throw me, dummy!",
    "今さら撫でても、許さないんだから。": "Petting me now? I still haven't forgiven you.", "さわらないで。まだ怒ってるの。": "Don't touch me. I'm still mad.",
    "ひゃっ、見つかった！": "Eek, you found me!", "み、見てないわよ！": "I-I wasn't peeking!", "きゃっ！": "Kyaa!", "ちょっと、動かさないで！": "Hey, stop moving things around!",
    "なに？": "What?", "ん、呼んだ？": "Hm, did you call me?", "なによ、聞いてるわよ。": "What? I'm listening.", "べ、別に、待ってたわけじゃないから。なに？": "I-I wasn't waiting to be called. What is it?",
    "ボール！？……べ、別に遊びたいわけじゃないけど。": "A ball?! ...N-not that I want to play.", "ほら、投げて投げて！": "Come on, throw it, throw it!",
    "はぁ、疲れた……。ちょっとだけ楽しかった。": "Phew, I'm tired... That was a little fun.", "もう走れない……休憩！": "I can't run anymore... break time!",
}
# Dunia 3D di halaman web: (Jepang, Indonesia, Inggris, raut). Nama kelompoknya dipakai demo.js dan contoh.json.
DUNIA = {
    "sapa_dunia": [("ここ、わたしの世界。……見るだけなら、いいわよ。", "Ini duniaku. ...Kalau cuma lihat-lihat, boleh.", "This is my world. ...You can look, I guess.", "senyum")],
    "cangkir": [("カップの中にお庭があったら、かわいくない？", "Taman di dalam cangkir... lucu, kan?", "A garden inside a teacup... cute, right?", "suka")],
    "bangku": [("座るところ、作ってあげる。……わたしが座りたいだけだから。", "Kubuatin tempat duduk. ...Aku yang mau duduk, kok.", "I'll make a place to sit. ...Only because I want to sit.", "malu")],
    "lampu": [("夕方に本を読むなら、明かりがいるでしょ。", "Kalau mau baca sore-sore, butuh lampu, kan.", "You need a light if you're going to read in the evening.", "netral")],
    "jemuran": [("雨のせいで、洗濯物が乾かないのよ。", "Gara-gara hujan, cucianku nggak kering-kering.", "My laundry won't dry because of all this rain.", "cemberut")],
    "bunga": [("わたしより背の高いお花、植えてやるんだから。", "Aku mau menanam bunga yang lebih tinggi dariku.", "I'm going to plant flowers taller than me.", "jahil")],
    "jadi": [("できた！……まあまあ、でしょ？", "Jadi! ...Lumayan, kan?", "Done! ...Not bad, right?", "bangga"), ("ほら、完成。ほめてもいいわよ。", "Nih, selesai. Boleh dipuji, kok.", "There, finished. You may praise me.", "bangga"),
             ("ふふん、上手にかけた。", "Hehe, gambarnya bagus.", "Heh, I drew that well.", "senyum")],
    "hapus": [("えっ、消しちゃうの？……いいわよ、また作るから。", "Eh, dihapus? ...Ya udah, nanti kubuat lagi.", "Huh, you're erasing them? ...Fine, I'll make more.", "kaget")],
    "buatan": [("それ、わたしが作ったの。……すごいでしょ。", "Itu buatanku. ...Keren, kan?", "I made that. ...Impressive, right?", "bangga")],
    "ditunjuk": [("ん？そこに、何かあるの？", "Hm? Ada apa di situ?", "Hm? Is something there?", "penasaran"), ("どこ？何も見えないけど。", "Mana? Nggak kelihatan apa-apa.", "Where? I don't see anything.", "penasaran")],
    "hujan": [("えっ、雨！？ぬれちゃう！", "Eh, hujan?! Nanti basah!", "Huh, rain?! I'll get wet!", "panik")],
    "pelangi": [("見て、虹！……べ、別に、はしゃいでないから。", "Lihat, pelangi! ...A-aku nggak heboh, ya.", "Look, a rainbow! ...I-I'm not excited or anything.", "kagum")],
    "ikan": [("今、魚がはねた！", "Barusan ikannya lompat!", "A fish just jumped!", "kagum")],
    "kupu": [("しーっ。ちょうちょが、とまってるの。", "Ssst. Ada kupu-kupu hinggap.", "Shh. A butterfly landed on me.", "suka")],
    "ketahuan": [("ね、寝てないわよ！", "A-aku nggak tidur, ya!", "I-I wasn't sleeping!", "malu")],
    "malam": [("もう夜？……ちょっと、眠いかも。", "Sudah malam? ...Agak ngantuk, nih.", "Night already? ...I'm a little sleepy.", "ngantuk")],
    # mengusik barang yang ditaruh pengunjungnya
    "ditaruh": [("ちょっと、勝手に置かないでよ。……まあ、いいけど。", "Hei, jangan asal taruh. ...Ya udah, boleh.", "Hey, don't just put things here. ...Well, fine.", "sinis"), ("ふーん、そこに置くんだ。", "Hmm, ditaruh di situ, ya.", "Hmm, so that's where you're putting it.", "penasaran")],
    "menghapus": [("消しちゃった。……なによ、わたしの世界でしょ。", "Kuhapus. ...Apa? Ini kan duniaku.", "Erased it. ...What? This is my world.", "melet"), ("あれ、どこいったのかしら。わたし、知らないわよ？", "Lho, ke mana, ya? Aku nggak tahu, tuh.", "Huh, where did it go? I have no idea.", "jahil")],
    "memindah": [("こっちのほうが、いいでしょ。感謝しなさい。", "Lebih bagus di sini, kan. Berterima kasihlah.", "It looks better here, right? You're welcome.", "bangga"), ("ちょっと動かしただけ。文句ある？", "Cuma kugeser sedikit. Kenapa, protes?", "I only moved it a little. Got a problem?", "jahil")],
    "kepergok": [("ひゃっ！？……な、なにもしてないわよ！", "Hyaa?! ...A-aku nggak ngapa-ngapain!", "Eek?! ...I-I wasn't doing anything!", "panik")],
    "dibalikin": [("わかったわよ、返せばいいんでしょ、返せば。", "Iya, iya. Kubalikin, puas?", "Fine, fine. I'll give it back, happy?", "cemberut")],
    # petak umpet barangnya
    "hilang": [("あれ？ここにあったはずなのに……。", "Eh? Tadi ada di sini, kok...", "Huh? It was right here...", "khawatir")],
    "curiga": [("ねえ。もしかして、あなたが隠した？", "Hei. Jangan-jangan kamu yang ngumpetin?", "Hey. Did you hide it, by any chance?", "sinis")],
    "mengaku": [("やっぱり！もう、自分で見つけるからいいわよ。", "Tuh, kan! Huh, biar kucari sendiri.", "I knew it! Hmph, I'll find it myself.", "kesal")],
    "mengelak": [("ふーん……。目が泳いでるわよ。", "Hmm... Matamu ke mana-mana, tuh.", "Hmm... You're avoiding my eyes.", "sinis")],
    "ketemu": [("あった！……もう、二度とやらないでよね。", "Ketemu! ...Huh, jangan diulangi, ya.", "Found it! ...Don't ever do that again.", "lega")],
    "dikembalikan": [("……返してくれるなら、許してあげる。", "...Kalau dikembalikan, kumaafkan.", "...If you're giving it back, I forgive you.", "malu")],
    "ketangkap": [("こら、見えてるわよ。それ、わたしの。", "Hei, kelihatan, tahu. Itu punyaku.", "Hey, I can see you. That's mine.", "sinis")],
}
DARI_APLIKASI = ("elus", "goda", "pusing", "tolak", "intip", "jatuh", "panggil", "bola", "bola_selesai")
# Di halaman web yang bergeser bukan jendela, jadi terjemahannya disesuaikan.
GANTI = {"ちょっと、動かさないで！": "Hei, jangan digeser-geser!"}


def mp3(wav):
    """Mono 44,1 kHz, 64 kbps: sekitar 15 KB per kalimat."""
    keluar = io.BytesIO()
    with av.open(io.BytesIO(wav)) as a, av.open(keluar, "w", "mp3") as b:
        s = b.add_stream("libmp3lame", rate=44100, layout="mono", bit_rate=64000)
        for bingkai in a.decode(audio=0):
            for p in s.encode(bingkai):
                b.mux(p)
        for p in s.encode(None):
            b.mux(p)
    return keluar.getvalue()


async def rekam(mesin, semua, awalan="", lama=()):
    """lama: yang sudah direkam sebelumnya; yang kalimat dan rautnya tidak berubah tidak direkam ulang."""
    daftar, sudah = [], {(k["berkas"], k["ja"], k["raut"]) for k in lama}
    for apa, isi in semua.items():
        for n, (ja, indo, inggris, raut) in enumerate(isi, 1):
            berkas = f"{awalan}{apa}{n}.mp3"
            if (berkas, ja, raut) not in sudah or not (WEB / berkas).exists():
                (WEB / berkas).write_bytes(mp3(await mesin.ucapkan(ja, raut)))
            daftar.append({"apa": apa, "ja": ja, "id": indo, "en": inggris, "raut": raut, "berkas": berkas})
    return daftar


def katalog():
    """Benda jadi yang bisa ditaruh pengunjung: rancangannya sama dengan di aplikasinya."""
    from saga.bangunan import KATALOG, periksa
    return [{"apa": n, "nama": {"id": i, "en": e}, "rancangan": periksa({"bagian": KATALOG[n][1], "pakai": {"cara": KATALOG[n][0], "di": [0, .74, 0]}}, longgar=True)}
            for n, i, e in (("pohon", "Pohon", "Tree"), ("lampu", "Lampu", "Lamp"), ("bangku", "Bangku", "Bench"), ("jamur", "Jamur", "Mushroom"), ("rumah", "Rumah", "House"), ("cermin", "Cermin", "Mirror"))]


async def utama(hanya=""):
    WEB.mkdir(exist_ok=True)
    (WEB.parent / "dunia/katalog.json").write_text(json.dumps(katalog(), ensure_ascii=False, separators=(",", ":")) + "\n", "utf-8", newline="\n")
    mesin = Aivis("花音", alamat=os.environ.get("SAGA_AIVIS", "http://127.0.0.1:10101"))
    chibi = {k: [(ja, GANTI.get(ja, indo), INGGRIS[ja], raut) for ja, indo, raut in isi] for k, isi in {**KHUSUS, **{k: SERUAN[k] for k in DARI_APLIKASI}}.items()}
    try:
        assert await mesin.nyalakan(), "AivisSpeech tidak bisa dinyalakan"
        for nama, semua, awalan in (("suara", chibi, ""), ("dunia", DUNIA, "d_")):
            if hanya in ("", nama):
                catatan = WEB / f"{nama}.json"
                daftar = await rekam(mesin, semua, awalan, json.loads(catatan.read_text("utf-8"))["kalimat"] if catatan.exists() else ())
                catatan.write_text(json.dumps({"suara": "AivisSpeech: 花音", "kalimat": daftar}, ensure_ascii=False, indent=1) + "\n", "utf-8", newline="\n")
                print(nama, len(daftar), "kalimat,", sum((WEB / k["berkas"]).stat().st_size for k in daftar) // 1024, "KB")
    finally:
        await mesin.tutup()


if __name__ == "__main__":
    asyncio.run(utama(*sys.argv[1:2]))

# Tsumii

**Bagaimana rasanya punya teman di laptop yang tahu kamu sedang apa, dan punya pendapat soal itu?**

Tsumii adalah teman virtual tsundere untuk Windows. Dia melihat jendela yang sedang kamu buka, berbicara bahasa Jepang dengan subtitle Indonesia seperti di anime, dan sesekali menyeletuk sendiri: saat kamu kabur dari kodingan ke YouTube, kelamaan main game, atau masih kerja jam satu pagi.

[![Tsumii menegur karena menonton video saat seharusnya ngoding](media/tsumii-sampul.jpg)](media/tsumii.mp4)

**[Tonton videonya (80 detik, bersuara)](media/tsumii.mp4).** Layar dan dialog di video ditulis untuk demo; badan, gerak, balon, dan mulutnya digambar kode yang sama dengan aplikasinya.

**[Tonton dia jahil di dunia 3D-nya (82 detik, bersuara)](media/dunia.mp4).** Direkam dari dunia aslinya oleh `alat/buat_video_dunia.py`; tetikusnya digerakkan skrip dan dialognya ditulis untuk video ini.

Tsumii karakter orisinal; ilustrasinya dibuat dengan ChatGPT. Seluruh geraknya (kedip, lirikan, alis, bibir, rambut, napas) berasal dari **satu ilustrasi** yang dilenturkan langsung di GPU lewat satu shader, tanpa Live2D. Shader yang sama dipakai badannya di pojok layar (OpenGL) dan halaman demonya (WebGL).

Versi chibinya tidak memakai ilustrasi itu. Dia digambar lewat kode di `alat/gambar_chibi.py` dengan kuas yang tebal-tipis dan sedikit goyang. Tiap bagian digambar tiga kali lalu diputar bergantian, jadi garisnya hidup seperti animasi gambar tangan. `saga/chibi.py` merangkai bagian-bagiannya: kaki dan tangan berputar di sendinya, rambut melentur, dan mukanya punya delapan raut.

## Cara kerja

```
jendela aktif ──> saringan privasi ──> aturan "patut dikomentari?" ──┐
 (tiap detik)      (judul dibuang)        (kode biasa, bukan AI)     ├─> Claude ─> suara ─> mulut & ekspresi
suara / tulisanmu ───────────────────────────────────────────────────┘
```

- **Kapan bicara ditentukan kode, apa yang dikatakan ditentukan Claude.** Kegiatan harus menetap 20 detik dan ada jeda minimal 2 menit antar celetukan. Jadi dia tidak cerewet dan jatah Claude tidak terbuang.
- **Otaknya tidak punya tangan.** Claude dijalankan tanpa alat apa pun, jadi judul jendela yang berisi perintah jahat tidak bisa menyentuh komputermu.
- **Jawaban dialirkan.** Begitu Claude selesai menulis kalimat pertama, teksnya tampil dan suaranya dibuat, sementara kalimat berikutnya masih ditulis. Celetukan pembukanya (「えっ、」「はあ？」「さあね。」) sudah direkam lebih dulu, jadi terdengar begitu Claude menulisnya, dan lanjutannya dibuat sambil celetukan itu diucapkan. Di laptop pembuatnya, dengan AivisSpeech, suara pertama terdengar sekitar 1,1 detik (median; 0,9 sampai 2,6) sesudah pertanyaannya diterima, turun dari 1,9 detik. Suara gratis Edge menambah 2,5 sampai 5 detik.
- **Jawaban pendek dikaitkan ke kalimat sebelumnya.** Ketikan seperti "sudaa" atau "gataauu" dibaca kode sebagai "sudah" dan "nggak tahu", lalu dikirim bersama beberapa kalimat terakhir. Kalau dia mengingatkan sesuatu dan kamu jawab sudah, dia percaya dan tidak menagihnya lagi.
- **Geraknya bertahap.** Mata bergerak dulu, kepala menyusul, rambut paling akhir. Bukaan mulut mengikuti keras suara.

## Menjalankan

Butuh Windows, Python 3.12 ke atas, Chrome atau Edge, dan [Claude Code](https://claude.com/claude-code) yang sudah login.

Klik dua kali `jalankan.bat`; Tsumii muncul di pojok layar tanpa jendela, seperti VTuber. Klik kanan lalu pilih **Jadi chibi** kalau kamu mau dia kecil dan berjalan-jalan di tepi bawah layar.

![Beberapa pose Tsumii di pojok layar](media/pojok.png)

![Tsumii versi chibi berjalan, berlari, duduk, tidur, dan diangkat](media/chibi.png)

| Lakukan | Hasilnya |
|---|---|
| Klik badannya | Menulis ke Tsumii, atau memotong ucapannya |
| Geser | Memindahkannya sepanjang tepi bawah layar |
| Klik kanan, lalu **Dengarkan aku**, atau `Ctrl+Alt+T` di mana pun | Mengobrol lewat suara |
| Bilang atau tulis "lihat layarku" | Dia melihat jendela yang sedang terbuka, lalu mengomentari atau membantu |
| "ingetin aku makan jam 7 malam" | Dia mengingatkan, dan mengomel sampai tiga kali kalau diabaikan |
| "aku mau tidur", "lanjut skripsi dulu" | Dia mengingatnya. Kalau kamu malah main game: "katanya mau tidur?" |
| Klik kanan, lalu **Menengok kalau dipanggil "Tsumii"** | Mik terus menyala, tapi dia hanya menanggapi kalau namanya kamu sebut. Klik lagi untuk mematikan miknya |
| "aku tinggal di Bandung" | Dia mencatat kotamu untuk cuaca |
| "besok hujan ga?", "cuaca di Jakarta gimana?", "perlu masker ga?" | Cuaca per jam dan kualitas udara (Open-Meteo) |
| "ada gempa ga?", "libur berikutnya kapan?", "jam berapa di Tokyo?" | Gempa terbaru BMKG, libur nasional, dan jam kota lain |
| "batre berapa?", "laptopku kok lemot?" | Baterai, RAM, prosesor, sisa ruang, dan aplikasi terberat |
| "ada apa aja hari ini?" | Semua yang penting, termasuk pengingat yang menunggu |
| "buka chrome", "buka folder tugas", "buka task manager terus tutup discord" | Dia membuka atau menutupnya |
| "puterin lagu yoasobi di youtube", "cari resep nasi goreng di google" | Dia membukakan hasil pencariannya |
| "volume 30", "kecilin suaranya", "next lagu", "tampilkan desktop", "kunci laptop" | Dia mengaturnya |
| "matiin laptop", "restart laptop" | Dia bertanya dulu; baru jalan kalau kamu jawab "iya", dan masih bisa dibatalkan selama 30 detik |
| "main suit yuk", "main bola", "tebak-tebakan", atau klik kanan, **Main bareng** | Main bersama; bolanya kamu lempar dengan mouse dan dia yang mengejar |
| "nyanyi dong", atau klik kanan, **Nyanyi dong** | Dia menyanyi. Klik dia sekali untuk menghentikannya |
| "temenin aku ngerjain laporan 25 menit" | Mode fokus: dia diam, kecuali kamu kabur ke hiburan |
| Klik kanan, lalu **Ingatan dan pengingat** | Melihat dan menghapus semua yang dia ingat |
| Klik kanan, lalu **Intip buku hariannya** | Membaca yang dia tulis tentang harimu. Dia akan protes |
| Klik kanan, lalu **Jadi chibi** atau **Jadi ukuran penuh** | Mengganti bentuk badannya |
| Klik kanan, lalu **Diam di tempat** | Menghentikan chibi yang keluyuran; selama sesi fokus dia duduk sendiri |
| Seret chibi, lalu lepaskan | Mengangkat dan menjatuhkannya; dia akan protes. Dilempar kencang, dia pusing |
| Usap kepalanya dengan kursor | Dia tersipu, membuang muka, atau menyandar; kalau masih sebal, dia menolak dulu |
| Dekati saat dia mengintip | Dia buru-buru sembunyi lagi, atau keluar menyambut kalau sedang senang |
| Klik berkali-kali | Dia ngambek: lari, bersembunyi, atau menghentak-hentakkan kaki |
| Bicara saat dia sedang bicara (mik menyala) | Dia berhenti dan mendengarkan |
| "rangkuman hari ini", atau tunggu jam 9 malam | Dia menceritakan berapa lama kamu ngoding, menonton, dan seterusnya |
| Klik kanan, lalu **Nyala saat laptop dinyalakan** | Dia bangun sendiri setiap kamu masuk Windows |
| Klik kanan | Jeda pantauan, ukuran, pindah sisi, tidurkan |

Bagian kosong di sekitarnya tembus klik. Dia menghilang saat ada game atau film layar penuh, dan tertidur kalau laptop tidak disentuh 3 menit.

**Mendengar tanpa jendela.** Ucapanmu diubah menjadi teks oleh Whisper yang berjalan di laptop, jadi rekaman suaramu tidak dikirim ke mana pun; hanya teksnya yang sampai ke Claude. Pertama kali dinyalakan, modelnya diunduh dulu.

| | Kata salah, kalimat santai | Kata salah, rekaman orang | Waktu |
|---|---|---|---|
| Prosesor: Whisper `small` (460 MB) | 35% | 37% | 0,4 detik |
| Kartu grafis NVIDIA: `large-v3-turbo` (1,6 GB) | 13% | 12% | 0,3 detik |

Diukur pada 40 kalimat santai bersuara buatan dan 24 rekaman orang dari [FLEURS](https://huggingface.co/datasets/google/fleurs), semuanya dibuat pelan, berderau, dan bergema seperti mik laptop. Untuk memakai kartu grafis, jalankan `.venv\Scripts\python -m pip install -r requirements-gpu.txt`; sisanya dipilih otomatis. Memori grafis hanya terpakai selama mik menyala. Tiga tebakan teratasnya diteruskan ke Claude, yang memilih maksud paling masuk akal dari bunyi, layar, dan isi obrolan.

Dia memiringkan kepala saat menangkap suaramu. Mik selalu mati saat Tsumii baru dinyalakan.

**Bisa disela tanpa mendengar dirinya sendiri.** Suara yang keluar dari speaker ikut direkam di memori, lalu dikurangkan dari suara mik dengan peredam gema WebRTC. Yang tersisa hanya suaramu. Supaya dia tidak berhenti gara-gara ketukan meja, sisanya harus cukup keras selama 0,3 detik dan dikenali sebagai ucapan. Dalam simulasi ruangan, dia berhenti sekitar 1,2 detik setelah disela, dan kata pertamamu bisa tidak tertangkap kalau dia sedang bicara keras. Atur lewat `bisa_disela`.

**Jendela jadi tempat bermain.** Tsumii kecil bisa melompat ke tepi atas jendela yang tidak dimaksimalkan, berjalan di atasnya, dan duduk dengan kaki menjuntai. Geser jendelanya pelan, dia ikut; sentak atau tutup, dia jatuh. Yang dibaca hanya letak dan urutan jendela.

![Tsumii mengintip dari balik taskbar dan jendela, bergelantungan, membaca, minum teh, mendengarkan musik, dan tertidur di meja](media/ulah.png)

**Punya kesibukan sendiri.** Kalau tidak diajak bicara, dia membaca, minum teh, mendengarkan musik, bermain dengan boneka kucingnya, atau memanjat tepi layar. Dia juga bersembunyi di balik taskbar, tepi layar, atau jendela, lalu mengintip. Bagian yang tertutup memang tidak digambar, jadi tetap tembus klik. Ditinggal lebih dari semenit, dia mencari pojok yang nyaman, dan bisa tertidur di meja kecilnya.

**Ingat diperlakukan bagaimana.** Elusan membuatnya senang; colekan dan lemparan membuatnya sebal. Suasana hati itu mengubah kelakuannya (menghampiri atau menghindari kursormu) dan nada bicaranya, bertahan walau dimatikan, dan mereda dalam kira-kira setengah jam.

**Rangkuman harian dihitung kode.** Program menjumlahkan lama tiap jenis kegiatan; Claude hanya merangkai kalimatnya, jadi angkanya tidak dikarang. Waktunya diatur lewat `jam_rangkuman`; nilai `0` mematikannya.

**Melihat hanya saat diminta.** Sehari-hari Tsumii cuma tahu nama program dan judul jendela. Kalau kamu menyuruhnya melihat layar, satu potret jendela terdepan dikirim ke Claude; jendela lain tidak ikut, gambarnya tidak disimpan ke disk, dan aplikasi yang dirahasiakan ditolak.

**Dipanggil tanpa menguping.** Dalam mode panggil, ucapan diubah menjadi teks di laptop, lalu dibuang di proses itu juga kalau namanya tidak disebut di awal atau di akhir kalimat. Teks yang dibuang tidak ditampilkan, tidak disimpan, dan tidak dikirim ke Claude. Sesudah dipanggil, dia mendengarkan tanpa perlu disebut lagi sampai 25 detik sejak ucapannya selesai; selama itu, ucapan siapa pun di dekat mik ikut diterima. Selagi sepi, memori kartu grafisnya dilepas (963 menjadi 99 MB) dan dimuat lagi dalam 0,2 detik begitu ada yang bicara. Pada 122 rekaman suara buatan, tidak ada panggilan yang luput dan tidak ada kalimat lain yang salah picu; aturannya disusun dari rekaman yang sama, jadi di ruangan sungguhan bisa lebih buruk.

**Peka terhadap laptopnya.** Baterai menipis, charger dicabut, internet putus, unduhan selesai, dan USB dicolok dibaca dari Windows oleh kode biasa, lalu ditanggapi dengan rekaman suara tanpa memanggil Claude. Dari folder unduhan hanya dilihat ada tidaknya berkas yang selesai; namanya tidak disimpan dan tidak dikirim. Matikan dengan `"peka_laptop": false`.

**Buku harian dari sudut pandangnya.** Tiap malam proses Claude tersendiri menulis beberapa kalimat dari hitungan kegiatan dan potongan obrolan hari itu, yang sebelumnya memang sudah dikirim ke Claude saat mengobrol. Hasilnya di `.diari.json`, paling banyak 90 halaman, dan sesekali diungkitnya. Hitungan begadang dan "berapa hari yang lalu" dihitung kode.

**Asisten yang tidak mengarang angka.** `saga/kabar.py` mengambil datanya di latar tiap 20 menit, jadi jawabannya tidak menunggu internet, lalu menyertakannya hanya kalau pertanyaanmu menyangkut itu. Dia juga mengabari sendiri secukupnya: ringkasan saat laptop pertama dibuka hari itu, hujan yang sebentar lagi turun, udara yang tidak sehat, dan gempa kuat di dekatmu. Ini bukan peringatan dini; untuk keselamatan tetap ikuti BMKG. Lokasimu tidak pernah ditebak: hanya kota yang kamu sebut yang dipakai, dan yang dikirim ke penyedia cuaca hanya nama dan koordinat kotanya. Keadaan laptop dikirim ke Claude hanya saat kamu menanyakannya. Matikan dengan `"kabar": false`. Sumber: [Open-Meteo](https://open-meteo.com), [BMKG](https://data.bmkg.go.id), [Nager.Date](https://date.nager.at), [Photon](https://photon.komoot.io) (data © OpenStreetMap).

**Mengendalikan laptop tanpa memberi Claude kendali.** Perintah yang jelas dikenali `saga/kendali.py` dan langsung dijalankan tanpa Claude. Yang samar ("bukain yang buat ngedit foto") ditafsirkan Claude menjadi baris seperti `@buka Photos`, lalu diperiksa lagi. Yang bisa dijalankan hanya aplikasi di menu Start, folder di tempat biasa (Desktop, Dokumen, Downloads, dan sekitarnya), alamat https, pencarian, volume, tombol media, dan daya. Tidak ada perintah bebas, penghapusan berkas, atau pengetikan. Entri seperti "Uninstall" dan "Restore Database" dikecualikan. Usulan yang tidak cocok dengan ucapanmu sendiri ditolak, jadi judul jendela tidak bisa menyuruhnya. Menutup aplikasi sama seperti menekan tombol X; hanya Discord, Spotify, dan Telegram yang prosesnya ikut diakhiri, karena tombol X cuma menyembunyikannya. Untuk permintaan yang samar, daftar nama aplikasimu ikut dikirim ke Claude, dan nama foldermu juga kalau kamu menyebut folder. Matikan semuanya dengan `"kendali": false`.

**Keakraban yang tumbuh pelan.** Hubungannya melewati empat tahap: masih canggung, mulai akrab, sudah terbiasa, dan sangat akrab. `saga/akrab.py` menghitungnya dari hari yang sungguh kalian lewati bersama (mengobrol, bermain, mengelus, berterima kasih). Tiap hari ada jatahnya, jadi tidak bisa dikebut; tahap terakhir butuh setidaknya 15 hari. Tahapnya tidak turun kalau dia diusili atau lama ditinggal.

| Yang berubah | Canggung | Sangat akrab |
|---|---|---|
| Cara bicara | Sopan, pakai です・ます | Spontan, meledek, pedulinya diucapkan terang-terangan |
| Seruan rekaman | "I-iya. Ada perlu apa?" | "Pas banget, aku udah ngerasa bakal dipanggil." |
| Gerak | Membuang muka, lebih sering bersembunyi, tidak mendekat | Menghampiri kursor, manja saat dielus, lebih lincah |
| Bahan obrolan | Belum menggoda | Mengungkit lelucon kalian dan memakai panggilan khusus |

Lelucon dan panggilannya diusulkan Claude lewat `@lelucon` dan `@panggilan`, lalu diperiksa kode seperti ingatan yang lain. Julukan karangannya baru boleh sejak tahap ketiga; "panggil aku Bos" selalu dituruti. Semuanya di `.akrab.json`, terlihat dan bisa dihapus lewat klik kanan, **Ingatan dan pengingat**.

**Suit yang jujur.** Tangannya diacak program sebelum tombol pilihanmu muncul, dan pemenangnya dihitung program. Claude tidak ikut campur, jadi dia tidak bisa curang.

**Kehidupan sendiri yang berlanjut.** Paling sering tiap 30 menit dan paling banyak 12 kali sehari, `saga/batin.py` meminta proses Claude tersendiri merenung sebagai Tsumii: apa yang dia rasakan dan sebabnya, proyek pikirannya sendiri, pendiriannya, dan hal yang ingin dia bicarakan. Hasilnya diperiksa kode, disimpan di `.batin.json`, dan dibawa ke semua obrolan, jadi tetap sama sesudah laptop dimatikan. Kira-kira separuh celetukannya berasal dari situ. Saat sepi, program hanya memberitahukan situasinya; dia sendiri yang memutuskan bicara, melakukan sesuatu, atau diam beserta alasannya, dan berapa menit lagi mau memikirkannya lagi (2 sampai 30). Program mencatat ajakannya disambut atau tidak di tiap kegiatan, dan catatan itu ikut dia pertimbangkan. Kalau `kontak_wikipedia` diisi (Wikipedia mewajibkan alamat kontak), dia juga membaca sampai 4 artikel sehari tentang topik yang membuatnya penasaran; topik yang menyinggung hal tentangmu tidak pernah dikirim.

**Keseharian.** Tanpa Claude, dia memilih kegiatan berikutnya menurut jam, energi, suasana hati, dan yang baru saja dia lakukan: teh di pagi hari, musik di sore hari, tidur larut malam. Yang terpotong dia teruskan sesudahnya, dan kalau diajak bicara saat tidur dia bangun.

**Kamar.** Klik kanan, **Buka kamarnya**. Kegiatannya dikerjakan di perabotnya masing-masing. Isinya mengikuti catatannya: satu buku untuk tiap artikel atau topik yang sungguh dia pelajari, satu kertas di papan untuk tiap perkembangan kegiatannya, dan langit menurut jam laptop. Digambar dengan kode (`python -m alat.gambar_kamar`).

**Dunianya.** Klik kanan, **Masuk ke dunianya**, atau bilang "masuk ke duniamu". Tsumii pindah dari desktop ke tempat tinggal 3D-nya sendiri dan bebas berjalan ke segala arah: membaca di bawah pohon, main ayunan, melompati batu kolam, mengejar kupu-kupu, mendongak saat hujan, ketiduran lalu mengelak. Badannya bereaksi seketika di halaman (`web/dunia/`), sebelum ada kata-kata; sesudah itu Claude memilih gerakan (`@gerak`) dan satu kalimat yang sangat pendek (`saga/dunia.py`). Seret untuk memutar pandangan, klik Tsumii untuk mencoleknya, tahan untuk mengelus, klik tanah untuk menunjukkan sesuatu. Kalau jendelanya ditutup atau tertutup jendela lain, dia pulang ke desktop. Dunianya tampil seperti gambar tangan di atas kertas: garis tinta yang sedikit goyah, bayangan titik-titik, dan warna krayon hanya di beberapa benda, jadi Tsumii yang paling menonjol. Tujuh kupu-kupu berkeliling dan sesekali singgah, di benda atau di kepalanya; lima ikan koi berenang di kolam, dan kalau ada yang melompat dia ikut kaget. Badannya model 3D (`web/dunia/tsumii.glb`) yang dibangun dengan Blender lewat skrip [`alat/model/buat_tsumii.py`](alat/model/buat_tsumii.py), lengkap dengan warna dan bayangan yang dilukis ke modelnya; rambutnya punya fisika sendiri per helai (`web/dunia/rambut.js`): tertinggal saat dia berlari, mengembang saat berputar, dan jatuh lurus saat kepalanya miring. Dunia dan 24 raut mukanya (jahil, bangga, cemberut, melet, kagum, dan lain-lain; tiap raut punya sikap badan sendiri) digambar kode di browser memakai [three.js](https://threejs.org) (MIT, disertakan di `web/pustaka/`).

**Kamu juga bisa membangunnya, bersama dia.** Tekan **Gambar & bangun** di dunianya. Kuasamu sama dengan miliknya:

- **Gambar.** Ketuk tanah, lalu mencoret langsung di sana, berdiri atau rebah di tanah (jalan, kolam, karpet). Tsumii datang ke sebelahmu, menebak apa yang kamu gambar, dan sesekali ikut menggores; minta saja, "gambarin matahari dong". Tekan **Jadikan nyata**, dan coretan kalian menjadi benda 3D yang dia beri nama. Kadang dia ingin membangun temannya di sebelah.
- **Taruh benda.** Pohon, bunga, lampu, bangku, rumah, kolam, pagar, cermin, jamur, atau kincir angin, tinggal ketuk tempatnya.
- **Dia jahil.** Selagi kamu melihat dunianya, tangannya sesekali gatal: barangmu dihapus dengan karet pensilnya, atau diangkat ke tempat yang dia suka. Makin tinggi sifat jahilnya (simulasi), makin sering, paling banyak 12 kali sehari, dan tidak saat kamu sedang bercerita soal hal berat. Ketuk dia atau tulis "heh!" selagi beraksi, dan dia kepergok. Tidak ada yang hilang selamanya: bilang "balikin", atau tekan **Minta balik** di **Atur**. Barang yang kamu **Kunci**, atau kamu larang ("jangan hapus kucingku"), tidak disentuhnya; "jangan jahil" membuatnya berhenti tiga jam. Kamu juga bisa menyuruhnya: "pindahin lampunya ke dekat kolam".
- **Umpetin barangnya.** Sembunyikan buku, boneka kucing, atau cangkir tehnya selagi dia tidak melihat. Dia baru sadar saat mau memakainya, mencari ke mana-mana, dan mungkin menuduhmu. Mengaku, mengelak, memberi petunjuk ("panas!"), atau menipunya: semua ditanggapi (`saga/sembunyi.py`). Sesudah ketemu dia bisa membalas, dan besoknya menyinggungnya sekali. Barangnya bisa kamu kembalikan kapan saja.
- **Proyek berdua.** Sepakat membangun sesuatu bersama ("bikin taman bareng yuk"), atau dia yang mengajak kalau kalian sudah cukup akrab. Bagiannya dibagi, tempatnya ditandai lingkaran kapur, dan Tsumii mengerjakan satu bagian sehari, hanya selagi dunianya terbuka. Bagianmu kamu taruh atau gambar sendiri, tanpa tenggat, dan proyeknya bisa disudahi kapan saja (`saga/proyek.py`).
- **Atur.** Geser, putar, besarkan, beri gerak, atau hapus apa pun yang sudah dibangun, termasuk buatan Tsumii (dia mungkin protes). Yang terakhir dihapus bisa dikembalikan selama aplikasinya menyala. Tenda, pohon besar, dan perabot bawaan dunianya tetap.

Goresanmu disimpan sebagai titik dan warna di `.bangunan.json`, paling banyak 30 benda, dan Tsumii tidak bisa mengubah milikmu. Selagi kamu menggambar, gambarnya dikirim ke Claude tiap kali kamu berhenti sebentar, paling banyak 50 kali sejam (`saga/gambaran.py`); yang bisa Claude goreskan hanya 16 bentuk yang sudah ditentukan.

**Dia membangun dunianya sendiri.** Selama dunianya terbuka, rasa penasaran dan jahilnya (simulasi di `saga/batin.py`) menumbuhkan keinginan. Saat cukup besar, proses Claude tersendiri mengarang apa yang dia mau dan alasannya, dari kegiatan, pendirian, dan bacaannya sendiri: taman di dalam cangkir, corong pendengar hujan, cermin yang sungguh memantulkan. Yang dihasilkan hanya data, daftar bentuk dasar beserta ukuran dan warnanya, tidak pernah kode. `saga/bangunan.py` memeriksa semuanya (ukuran, warna, bagian yang melayang) dan mengembalikan rancangan yang keliru. Lalu dia mencari lahan kosong, mengambil pensil, dan menggambarnya bagian demi bagian (`web/dunia/buatan.js`), dengan garis yang terus digambar ulang seperti animasi tangan (*line boil*). Sesudah jadi, bendanya dia pakai: diduduki, dilihat, atau untuk bercermin. Dia boleh mengganti dan membongkar buatannya sendiri, bukan benda asli dunianya. Kamu juga bisa mengusulkan ("bikin taman dong di duniamu") atau menghapus lewat klik kanan, **Ingatan dan pengingat**. Paling banyak empat ide sendiri dan enam usulan sehari, sepuluh bangunan sekaligus, tersimpan di `.bangunan.json`. Data tentangmu tidak ikut dikirim, kecuali usulanmu itu.

**Kenangan bersama.** Kejadian yang berarti (`.kenangan.json`) dicatat saat dia merenung, tapi hanya kalau menunjuk baris obrolan yang benar-benar ada. Dia bisa menanyakan kelanjutannya esok hari, dan mengaku tidak ingat kalau tidak tercatat.

**Pikiran diam-diam dan rasa sayang sebagai sahabat.** Sesudah kalian mengobrol dan sepi 45 detik, proses Claude tersendiri memikirkan apa yang sedang kamu jalani, apa yang belum dia tahu, dan apa yang mau dia tanyakan nanti (paling banyak 10 kali sehari). Jawabannya tidak menunggu ini. Jadi "udah selesai nih" bisa dia sambungkan dengan revisi yang kamu ceritakan kemarin, dan salah sangkanya diperbaiki. Rasa sayangnya melewati empat tahap: penasaran, nyaman, percaya, dan sayang sebagai sahabat. Kode menghitungnya dari alasan yang menunjuk ucapanmu yang sungguh ada, pada hari yang berbeda; tahap terakhir butuh 12 alasan dalam 14 hari. Tahapnya tidak turun karena kamu sibuk. Usulan yang romantis, posesif, atau menyimpulkan penyakit, agama, politik, dan kepribadianmu ditolak, dan obrolan saat kamu dalam bahaya tidak dicatat di sini. Semuanya di `.sahabat.json`; lihat dan hapus lewat **Ingatan dan pengingat**, atau hentikan lewat **Jeda pikirannya tentangku**.

**Belajar tentang manusia.** Dengan `kontak_wikipedia` terisi, sampai dua kali sehari dia mempelajari satu dari 22 topik (mendengarkan, cemas, kecewa, sudut pandang orang lain, dan lain-lain) dari Wikipedia dan ulasan ilmiah di Europe PMC. Kutipannya diperiksa kode ada di sumbernya, lalu dia diuji pada satu kasus tanpa melihat sumber; hanya yang lolos yang memengaruhi caranya menanggapimu. Topik yang ternyata dibutuhkan dalam obrolan didahulukan, dan cara yang berkali-kali meleset dipelajari ulang. Pengujinya juga AI, jadi "lolos" bukan jaminan benar, dan dia bukan psikolog. Dugaan perasaanmu dibuat di laptop dari kata-katamu dan tidak disimpan; Europe PMC hanya menerima nomor artikelnya, dan Wikipedia hanya judul topik beserta alamat kontakmu. Catatannya di `.belajar.json`. Semuanya bisa dijeda, dilihat, dan dihapus lewat klik kanan.

**Keadaannya sendiri.** Energi, rasa penasaran, kejahilan, dan keinginan mengobrolnya dihitung aturan biasa dari yang sungguh terjadi, lalu memengaruhi seberapa sering dia bicara dan apa yang dilakukan badannya. Dia juga tahu keadaannya yang sebenarnya: kalau ditanya sedang apa, jawabannya cocok dengan yang terlihat di layar, dan dia tahu dirinya tidak mengalami apa pun selama laptop mati. Ini tiruan kehidupan batin, bukan kesadaran; kalau sungguh ditanya, dia mengaku AI. Lihat dan hapus lewat klik kanan, **Ingatan dan pengingat**; hentikan sementara lewat **Jeda inisiatifnya**, atau matikan dengan `"batin": false`.

**Ingatan yang tidak bisa dititipi orang lain.** Claude tidak menulis ke ingatan secara langsung. Dia mengusulkan lewat baris seperti `@pengingat 19:00 | makan malam`, lalu kode biasa yang memeriksa dan menyimpannya di `.ingatan.json`. Usulan hanya diterima dari ucapanmu; jawaban atas potret layar atau judul jendela tidak bisa mengubah ingatan, dan kata sandi ditolak. Kalau dia mengaku akan mengingatkan tanpa benar-benar mencatat, programnya memberi tahu kamu. Pengingat tetap berbunyi walau Claude sedang tidak bisa dihubungi, asalkan laptopnya menyala.

Lebih suka tampilan halaman biasa? Ubah `tampilan` menjadi `"jendela"`.

Untuk mengatur nama panggilan, suara, jeda, atau daftar rahasia, salin `setelan.contoh.json` menjadi `setelan.json`.

Ingin melihat tampilannya saja? Buka `http://127.0.0.1:8765/?demo`. Dialog demo ditulis tangan dan layar tidak dipakai.

### Mengajak bicara lebih dulu

Tsumii tidak menunggu diajak bicara; kapan dan apa yang dia lakukan diputuskannya sendiri (lihat "Kehidupan sendiri yang berlanjut"). Dengan `"batin": false`, kira-kira tiap 2,5 menit dia melakukan sesuatu menurut undian: bercerita, menggumamkan pikirannya, bertanya, atau menyanyi. Kalau empat kali tidak dijawab, jaraknya menjadi sekitar 5 menit. Dia diam saat kamu di aplikasi chat atau rapat, membuka jendela rahasia, atau tidak menyentuh laptop. Atur lewat `jeda_inisiatif_detik`; nilai `0` mematikannya.

**Menagih janji.** "Aku mau tidur" dicatat Claude sebagai `@niat tidur | pergi`, lalu `saga/niat.py` yang menentukan kapan itu dilanggar: malah membuka hiburan, balik lagi setelah pergi sebentar, atau 10 menit kemudian masih di depan laptop. Tagihannya paling banyak tiga kali, dan tetap teringat walau laptopnya sempat dimatikan. Dalam uji, 21 dari 21 ucapan (termasuk yang mengecoh, seperti "aku nggak mau tidur") ditangani dengan benar.

**Menyanyi.** Tiga lagu akustik di `web/lagu` orisinal: lirik, melodi, dan petikan gitarnya ditulis untuk proyek ini di [`alat/buat_lagu.py`](alat/buat_lagu.py). VOICEVOX menyanyikan melodinya, lalu [Seed-VC](https://github.com/Plachtaa/seed-vc) mengganti penyanyinya menjadi suara Kanon dengan nada dan tempo yang sama. Kalau kamu mengisi folder `lagu-pribadi`, yang diputar hanya isi folder itu (90 detik pertama, atur lewat `detik_lagu`); folder itu tidak ikut ke Git. Lirik berjalannya bisa ditambahkan lewat berkas `.json` bernama sama. Selagi mik menyala dia menyanyi lebih pelan, tetapi musik yang terus berbunyi tetap bisa menenggelamkan suaramu saat menyela.

**Tidak gampang berganti topik.** Kalau dia sedang bertanya dan kamu membelok, dia menanggapi hal barumu, lalu kembali menanyakan yang tadi, paling banyak dua kali. Bilang "ga usah dibahas" untuk menutupnya. Basa-basi seperti "sudah makan?" tidak ditagih.

**Ngambek sampai dibujuk.** Dilempar atau dicolek dua kali dalam sepuluh menit, atau diberi kata yang sungguh merendahkan, membuatnya ngambek: membelakangimu, menolak dielus, dan menjawab ketus, walau topiknya diganti atau aplikasinya dimatikan. Dia tetap membantu. Minta maaf, membujuk, mengelusnya setelah mulai luluh, atau menggambarkan sesuatu meredakannya, sedikitnya dalam dua langkah. Tanpa dibujuk, sesudah 12 jam dia hanya setengah reda. Kalau kamu sendiri sedang susah, ngambeknya mengalah. Aturannya ada di `saga/ganjalan.py`; ini tiruan perilaku, bukan perasaan sungguhan, dan bisa dihapus dari menu ingatannya.

### Subtitle

Terjemahannya tampil di balon di atas kepala Tsumii. Pada tampilan `"jendela"`, saat halamannya tertutup aplikasi lain, terjemahannya melayang di bagian bawah layar. Kliknya tembus dan tidak merebut fokus. Kamu tetap bicara atau menulis dalam bahasa Indonesia. Kalau ingin Tsumii berbicara bahasa Indonesia, ubah `bahasa_suara` menjadi `"id"`.

### Suara

Dipakai berurutan; yang tidak tersedia dilewati.

1. **ElevenLabs**: isi `ELEVENLABS_API_KEY` di `.env` dan `suara_elevenlabs` di `setelan.json`.
2. **[AivisSpeech](https://github.com/Aivis-Project/AivisSpeech-Engine)**, berjalan di laptop tanpa jatah. Pasang mesinnya beserta suara [花音](https://hub.aivis-project.com/aivm-models/a670e6b8-0852-45b2-8704-1bc9862f2fe6). Tsumii menyalakannya saat jatah ElevenLabs menipis dan mematikannya saat ditutup. Kalau mesinnya mati mendadak, dia menyalakannya lagi dan menunggu, supaya suaranya tidak berganti orang di tengah obrolan. Mesinnya butuh sekitar 30 detik untuk menyala, atau lebih dari satu menit kalau RAM hampir penuh; sapaan pertamanya memakai rekaman, kalimat sesudahnya tampil dulu tanpa suara, dan dia memberi tahu begitu suaranya siap. Suara dan letaknya diatur lewat `suara_aivis` dan `aivis_exe`.
3. **Microsoft Edge**, tanpa pemasangan. Hanya dipakai kalau 花音 belum terpasang. Begitu dia ada, suaranya selalu satu orang: kalimat yang tidak bisa dia ucapkan tampil sebagai subtitle saja.

Kalau AivisSpeech butuh lebih dari 5 detik per kalimat, ia mungkin memakai grafis bawaan. Pilih kinerja tinggi untuk `run.exe` di Setelan Windows > Tampilan > Grafis.

Kredit suara: AivisSpeech: 花音. Lagu: VOICEVOX:四国めたん, VOICEVOX:波音リツ.

## Privasi

| Data | Ke mana |
|---|---|
| Nama program, judul jendela, lama kegiatan | Claude, hanya saat Tsumii bicara |
| Teks jawaban Tsumii | ElevenLabs atau layanan suara Microsoft Edge; tidak ke mana-mana saat memakai AivisSpeech |
| Suaramu, kalau mik dipakai | Tetap di laptop; hanya teksnya yang ke Claude. Tampilan `"jendela"` memakai pengenal suara milik browser |
| Suara dari speaker, selama mik menyala | Tetap di memori laptop, hanya untuk membuang gema |
| Lama tiap jenis kegiatan | Claude, saat dirangkum dan saat Tsumii merenung |
| Catatan tentangmu dan 20 baris obrolan terakhir | Claude, saat mengobrol, saat Tsumii merenung, dan saat dia memikirkanmu |

Ketikan tidak pernah dibaca, dan isi layar hanya dilihat kalau kamu memintanya. Untuk rangkuman harian, Tsumii menyimpan jenis kegiatan dan lamanya di `.harian.json` selama 14 hari, tanpa nama program atau judul jendela; hapus lewat klik kanan, **Ingatan dan pengingat**. Buku hariannya juga bisa dihapus di sana. Judul dari aplikasi chat, email, dan pengelola sandi dibuang di laptop, begitu juga judul yang memuat kata seperti bank, login, atau InPrivate. Pantauan bisa dijeda kapan saja. Server hanya menerima sambungan dari laptop itu sendiri dan menolak situs lain.

Saringan ini berbasis daftar, jadi tidak sempurna. Tambahkan kata milikmu di `setelan.json`.

## Batasan

- Tsumii hanya tahu judul jendela, bukan isinya, kecuali kamu memintanya melihat.
- Dia tidak bisa naik ke jendela yang dimaksimalkan, karena di atasnya tidak ada tempat.
- Tidak bisa dipakai tanpa internet.
- `edge-tts` memakai layanan Microsoft secara tidak resmi. Kalau layanan itu berubah, Tsumii memakai suara browser.

## Uji

```
.venv\Scripts\python -m unittest uji.test_saga
```

## Chibi untuk halaman web

`web/chibi.js` adalah gerak chibi yang sama, ditulis ulang untuk browser. Tidak perlu server maupun Claude: kalimatnya sudah direkam di `web/suara` (dibuat `alat/suara_web.py`, suara AivisSpeech 花音).

`web/dunia.html?demo` membuka dunia 3D-nya tanpa aplikasi, tanpa server, dan tanpa Claude (`&lang=en` untuk bahasa Inggris). `web/dunia/demo.js` menggantikan server: dia menggambar lima rancangan di `web/dunia/contoh.json`, yang dikarang Claude saat pengujian, dan bicara lewat rekaman (`python -m alat.suara_web dunia`). Pengunjung bisa menaruh enam benda dari `web/dunia/katalog.json`, yang lalu dia hapus atau pindahkan, dan menyembunyikan barangnya. Di demo ini jeda jahilnya dipercepat dan tidak ada yang disimpan. Bisa dicoba di [web porto](https://radithia.netlify.app/id/projects/tsumii-desktop-companion/#world).

```js
import { pasangChibi } from "./chibi.js";
const tsumii = await pasangChibi({ dasar: "/tsumii/", bahasa: "id", pijakan: () => document.querySelectorAll(".kotak") });
```

`pijakan` berisi elemen yang boleh dia naiki. Salin `chibi.js`, `chibi.webp`, `chibi.json`, dan folder `suara` ke folder `dasar`. Kalau gerak di `saga/chibi.py` diubah, ubah juga `web/chibi.js`; uji `KembarUji` membandingkan keduanya memakai Node.


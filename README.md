# Analisis BFS Food Delivery Time

Data dibaca dari file lokal `data_asli/Food_Time new.csv`. Semua program (Python, Go, dan notebook) membaca file tersebut dan tidak mengunduh apa pun dari internet. File ini salinan utuh dataset [Food Delivery Time di Kaggle](https://www.kaggle.com/datasets/willianoliveiragibin/food-delivery-time); link tersebut hanya dicantumkan sebagai referensi asal data. File CSV tidak diubah. Program Python hanya membutuhkan Python 3.9 atau lebih baru; tidak ada paket tambahan.

## Menjalankan

Di terminal dari direktori ini:

```powershell
python delivery_graph.py
```

Perintah tersebut memilih contoh restoran yang memiliki tujuan tambahan melalui beberapa langkah BFS. Untuk restoran tertentu:

```powershell
python delivery_graph.py --restaurant CHENRES12
```

Untuk memeriksa pengujian:

```powershell
python -m unittest -v
```

## Cara kerja

1. Baca CSV dan identifikasi restoran dari awalan `Delivery_person_ID`, misalnya `CHENRES12DEL01` menjadi `CHENRES12`. Kode restoran ini merupakan inferensi dari format ID, bukan kolom restoran tersendiri.
2. Perbaiki format koordinat seperti `12.972.793` menjadi `12.972793`. Koordinat negatif dikoreksi tanda hanya jika hasilnya masuk rentang India dan lolos pemeriksaan kota. Koordinat restoran `0,0` dianggap kosong. Titik tujuan di luar radius 100 km dari median koordinat restoran di kota dengan awalan ID yang sama dikeluarkan. Semua baris yang dikeluarkan tercatat di `excluded_rows.csv`.
3. Bangun graf tidak berarah: simpul restoran `R:<ID>` dihubungkan dengan simpul tujuan `D:<kota>:<lat>,<lon>` jika ada baris pesanan yang memuat keduanya. Tujuan yang sama berarti pasangan koordinat yang sama setelah pembulatan enam desimal dan dalam kota yang sama. Pesanan berulang pada pasangan yang sama menjadi satu sisi dengan hitungan pesanan.
4. Jalankan BFS untuk menemukan semua simpul yang terjangkau dari restoran pilihan. Jalankan BFS lagi dari setiap simpul yang belum dikunjungi untuk menghitung seluruh komponen keterhubungan.

Hasil berada di folder `outputs`:

- `cleaning_report.json`: jumlah baris, koreksi koordinat, dan alasan pengecualian.
- `cleaned_deliveries.csv`: baris yang dipakai membangun graf.
- `excluded_rows.csv`: baris yang tidak dipakai beserta alasannya.
- `graph_edges.csv`: sisi unik dan jumlah pesanan yang mendukungnya.
- `graph_summary.json`: ukuran graf serta hasil BFS restoran pilihan.
- `components.csv`: ukuran masing-masing komponen.
- `restaurant_reachability.csv`: jumlah tujuan langsung dan terjangkau untuk setiap restoran.
- `reachable_deliveries.csv`: daftar seluruh tujuan dari restoran pilihan dan jumlah langkah BFS.

## Interpretasi dan kompleksitas

"Terjangkau" berarti tersambung melalui hubungan restoran dan tujuan yang pernah muncul dalam data. Ini tidak menunjukkan jalur jalan atau bahwa kurir pasti bisa menempuhnya. `Distance (km)` dan `TARGET` tidak menentukan sisi karena banyak nilai tidak tersedia atau rusak. Langkah BFS adalah jumlah sisi graf, bukan kilometer atau menit. Karena data hanya mencatat pesanan yang teramati, tujuan yang tidak muncul dalam data tidak dapat disimpulkan tidak terjangkau secara fisik.

Dengan adjacency list, satu BFS memerlukan waktu `O(V + E)` dan penyimpanan graf `O(V + E)`. Menjalankan BFS untuk semua komponen tetap `O(V + E)`, karena setiap simpul dan sisi hanya dikunjungi sekali dalam pencarian komponen.

## Aplikasi Go: BFS iteratif vs rekursif

Folder `go/` berisi aplikasi terminal (Go 1.25.1 atau lebih baru karena `go.work` memintanya; tanpa paket tambahan) untuk tugas besar Analisis Kompleksitas Algoritma.

Dari folder utama `TUBES`:

```powershell
go run ./go
```

Atau dari dalam folder `go`: `cd go` lalu `go run .`.

Jangan memakai `go run go\main.go`. Perintah itu hanya mengompilasi `main.go`, sehingga fungsi di `data.go`, `graph.go`, `benchmark.go`, dan `svg.go` tidak ikut terbaca dan muncul error `undefined: BacaDataset`. File `go.work` di folder utama yang membuat `go run ./go` bisa dijalankan dari sini.

Menu utama:

1. **Jalankan BFS Iteratif**: pilih input size *n* (banyak baris pesanan) dan ID restoran, lalu tampilkan tujuan yang terjangkau beserta langkah BFS dan running time.
2. **Jalankan BFS Rekursif**: sama seperti menu 1, dengan versi rekursif.
3. **Bandingkan running time**: pilih skenario (data asli, graf bintang = kasus terbaik rekursi, graf rantai = kasus terburuk rekursi, atau semuanya) dan daftar input size, misalnya `1,10,20,50` atau `10-1000:10`. Hasilnya berupa tabel iteratif vs rekursif, grafik batang di terminal, `outputs/go/running_time_<skenario>.csv`, dan grafik garis `outputs/go/grafik_<skenario>.svg` yang bisa dibuka di browser.
4. **Info dataset dan graf**.

Pengujian: `go test ./go/...` (dari folder utama). Tes memastikan hasil pembersihan dan graf sama dengan versi Python (9199 baris, V = 3824, E = 3439, 388 komponen) dan kedua BFS menghasilkan jarak yang identik.

Catatan pengukuran: resolusi `time.Now()` di Windows sekitar 0,5 ms. Karena itu setiap sampel mengulang penelusuran minimal 20 ms lalu dibagi banyak ulangan, dan yang dilaporkan adalah median dari 5 sampel.

## Versi web

`web/index.html` adalah versi web dari program Go dalam satu berkas HTML, tanpa instalasi dan tanpa koneksi internet. Buka di browser, lalu pilih `data_asli/Food_Time new.csv`. Berkas dibaca langsung di browser. Keempat menunya sama dengan aplikasi Go; tanpa CSV hanya graf bintang dan graf rantai yang tersedia.

Running time di browser berbeda dari angka Go di laporan karena bahasa dan mesinnya berbeda. Pada graf rantai yang panjang, versi rekursif dapat memenuhi call stack browser; batasnya bergantung pada browser, dan program menampilkan peringatan.

## Notebook

`bfs_iteratif_vs_rekursif.ipynb` berisi studi kasus, kedua algoritma dalam Python, analisis kompleksitas (termasuk relasi rekurens versi rekursif), uji kebenaran, pengukuran running time, tabel, grafik, analisis perbandingan, dan referensi. Grafiknya disimpan ke `outputs/grafik/`:

- `running_time_python.png`: running time iteratif vs rekursif untuk tiga skenario.
- `waktu_per_ve_python.png`: waktu per (V + E); garis yang mendatar menunjukkan kompleksitas linear.
- `running_time_go.png`: grafik dari CSV hasil program Go.

Membuka dan menjalankan ulang notebook memerlukan `pandas`, `matplotlib`, `numpy`, dan kernel Jupyter (`pip install ipykernel`).

## Poster

`poster/index.html` adalah poster ringkasan tugas besar dalam satu berkas HTML. Buka di browser; untuk dicetak, pilih Print dengan ukuran A1 (sudah diatur lewat `@page`). Angka grafiknya diambil dari `outputs/go/running_time_*.csv`.

## Laporan dan analisis kompleksitas (LaTeX)

Folder `laporan/` berisi dua versi laporan dan satu dokumen pendamping:

- `tubes_AKA.tex` → `tubes_AKA.pdf`: laporan tugas besar lengkap (versi 2). Isinya sampul, kata pengantar, abstrak, daftar isi, daftar gambar, daftar tabel, enam bab (Pendahuluan, Landasan Teori, Studi Kasus dan Metodologi, Analisis Kompleksitas, Hasil dan Pembahasan, Kesimpulan dan Saran), daftar pustaka, dan dua lampiran (data pengukuran Python dan pembagian tugas anggota). Seluruh isinya ada dalam satu berkas ini; gambar diambil dari `laporan/gambar/`.
- `ex.tex` → `ex.pdf`: dokumen pendamping *Penjelasan dan Penurunan Rumus*. Setiap rumus pada laporan diturunkan langkah demi langkah, lengkap dengan contoh angka dari data.
- `analisis_kompleksitas.tex` → `analisis_kompleksitas.pdf`: versi 1 (analisis matematis saja), disimpan sebagai arsip. Nama anggotanya masih placeholder di baris `\author{...}`.

Identitas kelompok pada versi 2 (nama, NIM, kelas, kelompok, dosen, program studi, fakultas, universitas, kota) cukup diubah di blok `IDENTITAS KELOMPOK` pada awal `tubes_AKA.tex`. Isian yang dikosongkan (misalnya kelompok atau dosen) otomatis tidak ditampilkan. Logo kampus bersifat opsional: simpan sebagai `laporan/gambar/logo.png`; tanpa berkas itu sampul tampil tanpa logo.

Semua gambar laporan dibuat ulang dari berkas data dengan perintah berikut (dari folder utama):

```powershell
python laporan/buat_gambar.py
```

Skrip ini hanya membaca berkas di `outputs/` lalu menulis `laporan/gambar/<nama>.pdf` (untuk LaTeX) dan `<nama>.png` (pratinjau). Isi dan angka kunci setiap gambar dijelaskan di `laporan/DAFTAR_GAMBAR.md`. Grafik lama `outputs/grafik/running_time_go.png` berasal dari pengukuran yang lebih lama sehingga tidak dipakai di laporan.

Folder `laporan/gambar/` tidak disimpan di GitHub. Jalankan skrip di atas sekali sebelum kompilasi; tanpa itu, laporan tetap terkompilasi tetapi gambarnya diganti kotak "belum tersedia".

Kompilasi dari folder `laporan` (laporan dijalankan tiga kali agar daftar isi, daftar gambar/tabel, dan rujukan silang terisi; dokumen pendamping cukup dua kali):

```powershell
cd laporan
pdflatex tubes_AKA.tex
pdflatex tubes_AKA.tex
pdflatex tubes_AKA.tex
pdflatex ex.tex
pdflatex ex.tex
```

Semua paket yang dipakai sudah terpasang di MiKTeX komputer ini, sehingga tidak muncul dialog instalasi paket. Kompilasi dilakukan dari folder `laporan/` karena gambar dirujuk dari `gambar/`. Angka pengukuran di Bab V dan Lampiran A diambil dari `outputs/go/running_time_*.csv` dan `outputs/running_time_python.csv`. Jika program Go atau notebook dijalankan ulang, perbarui tabelnya, lalu buat ulang gambar dengan skrip di atas. Versi 1 tetap dapat dikompilasi dengan `pdflatex analisis_kompleksitas.tex` (dua kali).

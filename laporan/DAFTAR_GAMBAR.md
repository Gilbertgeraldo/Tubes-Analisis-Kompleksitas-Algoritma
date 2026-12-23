# Daftar gambar laporan

Semua gambar dibuat ulang dengan:

```powershell
python laporan/buat_gambar.py
```

Skrip hanya membaca berkas lokal (`outputs/`, `output/pdf/graf/label_simpul_agrres07.csv`). Angka struktur graf (V, E, q, dan komponen AGRRES07) diperiksa dengan `assert`. Hasil skrip ditulis ke `laporan/gambar/`, yang dibuat otomatis dan tidak disimpan di git: `<nama>.pdf` (vektor, untuk LaTeX) dan `<nama>.png` (pratinjau 170 dpi).

**Ukuran:** semua gambar dibuat selebar 6,3 in (16 cm = lebar teks A4 dengan margin 2,5 cm). Masukkan dengan `\includegraphics[width=\linewidth]{gambar/<nama>}` di luar minipage. Gambar tidak perlu diskalakan ulang. Font gambar adalah Segoe UI dan sudah tertanam di PDF. Warna yang dipakai konsisten di semua gambar:

| Unsur | Warna dan penanda |
|---|---|
| BFS iteratif | biru, lingkaran, garis utuh |
| BFS rekursif | oranye, kotak, garis putus-putus |
| Skenario data asli | aqua, lingkaran |
| Skenario graf bintang | ungu, segitiga |
| Skenario graf rantai | merah, kotak |
| Restoran | simpul kotak |
| Titik tujuan | simpul lingkaran |
| Level BFS 0–3 | biru tua ke biru muda |

---

## 1. `alur_penelitian`
- **Isi:** diagram alir penelitian. Dataset (10000 baris) → pembersihan (9199 dipakai, 801 dikeluarkan) → pembentukan graf (V = 3824, E = 3439, q = 388) → BFS iteratif dan rekursif. Dari sana ada dua jalur. Jalur empiris: uji kebenaran (jarak identik pada 39 dari 39 kasus) → pengukuran running time (3 skenario × 13 ukuran n, Go dan Python). Jalur teoretis: analisis kompleksitas. Kedua jalur bertemu di perbandingan teori vs empiris → kesimpulan.
- **Usulan caption:** Alur penelitian. Jalur teoretis menurunkan kompleksitas dari pseudocode, jalur empiris menguji kebenaran dan mengukur running time, lalu keduanya dibandingkan. `\label{fig:alur_penelitian}`

## 2. `pembersihan_data`
- **Isi:** (a) Dari 10000 baris, 9199 dipakai (92,0%) dan 801 dikeluarkan (8,0%). Semua baris yang dikeluarkan memiliki koordinat restoran 0,0 dan koordinat tujuan tidak valid (misalnya 0,11; 0,11). (b) Status tiap kolom koordinat:

  | Kolom | Koreksi titik desimal | Asli | Koreksi tanda + desimal | Tidak valid |
  |---|---|---|---|---|
  | Lintang restoran | 9026 (90,3%) | 63 | 110 | 801 |
  | Bujur restoran | 9128 (91,3%) | 30 | 41 | 801 |
  | Lintang tujuan | 9136 (91,4%) | 63 | – | 801 |
  | Bujur tujuan | 9169 (91,7%) | 30 | – | 801 |

- **Catatan angka:** di `cleaning_report.json` alasan pengecualian hanya `invalid_delivery_coordinate = 801`. Ke-801 baris itu juga baris yang koordinat restorannya 0,0 (sudah dicek ke CSV mentah).
- **Usulan caption:** Hasil pembersihan data. (a) Banyak baris yang dipakai dan dikeluarkan. (b) Status koordinat setelah rekonstruksi; lebih dari 90% nilai koordinat perlu perbaikan letak titik desimal. `\label{fig:pembersihan_data}`

## 3. `sebaran_data`
- **Isi:** (a) Banyak baris pesanan per kota untuk 22 kota. Terbanyak JAP (Jaipur, 755), tersedikit AGR (Agra, 109). (b) Sebaran titik tujuan (aqua) dan restoran (kotak abu-abu) menurut bujur dan lintang. Inset memperbesar Agra; titik kuning adalah komponen AGRRES07–AGRRES08.
- **Catatan:** kode kota diambil dari awalan ID restoran. Nama kota adalah inferensi, dicocokkan dengan median koordinat tiap kode.
- **Usulan caption:** Sebaran data setelah pembersihan. (a) Banyak pesanan per kota. (b) Lokasi titik tujuan dan restoran; tiap kota membentuk klaster terpisah, dan inset memperbesar Agra dengan komponen AGRRES07–AGRRES08 berwarna kuning. `\label{fig:sebaran_data}`

## 4. `model_graf`
- **Isi:** contoh nyata pembentukan graf. Kiri: 17 baris pesanan AGRRES07 (8 baris) dan AGRRES08 (9 baris) beserta nomor baris CSV-nya. Kanan: graf bipartit dengan 10 simpul dan 10 sisi. Pesanan berulang ke pasangan yang sama menjadi satu sisi:

  | Sisi | Banyak pesanan |
  |---|---|
  | R07–D1 | 3 |
  | R07–D3 | 3 |
  | R08–D5 | 3 |
  | R08–D6 | 2 |
  | 6 sisi lainnya | 1 |

  Titik tujuan bersama D2 dan D3 (kuning) menghubungkan kedua restoran.
- **Usulan caption:** Pembentukan graf dari baris pesanan AGRRES07 dan AGRRES08. Setiap pasangan (restoran, titik tujuan) yang unik menjadi satu sisi, dan titik tujuan bersama D2 dan D3 menghubungkan kedua restoran. `\label{fig:model_graf}`

## 5. `bfs_level_agrres07`
- **Isi:** level BFS dari R07.
  - $F_0$ = {R07}
  - $F_1$ = {D1, D2, D3, D4}
  - $F_2$ = {R08}
  - $F_3$ = {D5, D6, D7, D8}

  Artinya |F_k| = 1, 4, 1, 4 dan perbandingan per level d_k = 4, 6, 6, 4, sehingga Σ = 20 = 2|E_s|. Sisi D3–R08 adalah sisi non-pohon (garis putus-putus) yang membentuk siklus R07–D2–R08–D3. Hasilnya: 4 tujuan langsung + 4 tujuan lewat R08 = 8 tujuan terjangkau. Angka ini sama dengan `outputs/reachable_deliveries.csv`.
- **Usulan caption:** Level BFS dari restoran AGRRES07 (R07). Frontier $F_0$–$F_3$ berukuran 1, 4, 1, 4 dengan perbandingan $d_k$ = 4, 6, 6, 4. Empat tujuan langsung bertambah menjadi delapan tujuan terjangkau melalui R08. `\label{fig:bfs_level_agrres07}`

## 6. `jejak_antrean`
- **Isi:** jejak BFS-Iteratif dari R07, dengan adjacency diurutkan menurut label D1..D8.
  - Ada 10 iterasi while. Perbandingan per iterasi = 4, 1, 2, 2, 1, 6, 1, 1, 1, 1, totalnya 20 = 2|E_s|.
  - |Q| berkembang 1 → 5 → 5 → 6 → 6 → 6 → 10 → 10 → 10 → 10 → 10.
  - R08 masuk antrean dari D2 (iterasi 3). D5–D8 masuk dari R08 (iterasi 6).
  - Pemeriksaan while ke-11 (kepala = 10 = |Q|) menghentikan loop.
- **Usulan caption:** Jejak antrean BFS-Iteratif dari R07. Kepala antrean maju satu sel per iterasi, setiap simpul masuk antrean tepat sekali, dan total perbandingan $4+1+2+2+1+6+1+1+1+1 = 20 = 2|E_s|$. `\label{fig:jejak_antrean}`

## 7. `tumpukan_rekursi`
- **Isi:** tumpukan pemanggilan BFS-Rekursif dari R07. Ada 5 panggilan BFS-Level dengan mulai = 0, 1, 5, 6, 10:

  | Panggilan | Frontier | Perbandingan d_k |
  |---|---|---|
  | 1 | F0 = U[0..0] | 4 |
  | 2 | F1 = U[1..4] | 6 |
  | 3 | F2 = U[5..5] | 6 |
  | 4 | F3 = U[6..9] | 4 |
  | 5 | basis (frontier kosong) | 0 |

  Totalnya K = L + 1 = 5 = ecc(R07) + 2 dan Σ d_k = 20.
- **Usulan caption:** Tumpukan pemanggilan BFS-Rekursif dari R07. Setiap level memicu satu pemanggilan BFS-Level pada segmen frontier U[mulai..akhir−1], ditambah satu pemanggilan basis, sehingga $K = L + 1 = 5$. `\label{fig:tumpukan_rekursi}`

## 8. `bintang_rantai`
- **Isi:** graf bintang dan graf rantai dengan n = 6 sisi, plus tumpukan pemanggilan masing-masing.

  | Graf | V | E | L | K | Perbandingan |
  |---|---|---|---|---|---|
  | Bintang | 7 | 6 | 2 | 3 | 2E = 12 |
  | Rantai | 7 | 6 | 7 | 8 | 2E = 12 |

  Simbol K = banyak panggilan BFS-Level termasuk basis.
- **Usulan caption:** Graf bintang (kasus terbaik rekursi) dan graf rantai (kasus terburuk rekursi) dengan $V = 7$ dan $E = 6$. Kerjanya sama, $2E = 12$ perbandingan, tetapi kedalaman rekursinya $K = 3$ dan $K = 8$. `\label{fig:bintang_rantai}`

## 9. `komponen_terhubung`
- **Isi:** tiga komponen utuh dari data.
  - (a) AGRRES07 & AGRRES08: V = 10, E = 10, memuat siklus.
  - (b) AGRRES05: V = 5, E = 4, bintang.
  - (c) AURGRES010: V = 4, E = 3, bintang.
- **Usulan caption:** Tiga dari 388 komponen terhubung. Tidak ada sisi antarkomponen, sehingga BFS dari satu restoran hanya menelusuri komponennya sendiri. `\label{fig:komponen_terhubung}`

## 10. `distribusi_komponen`
- **Isi:** banyak komponen menurut ukuran |V_i| = 3..13.
  - 386 komponen berisi 1 restoran (bintang).
  - 2 komponen berisi 2 restoran: AGRRES07 & AGRRES08 (|V| = 10) dan AGRRES010 & AGRRES11 (|V| = 11).
  - Ukuran paling sering 12 simpul (153 komponen).
  - Rata-rata |V_i| = 9,86. Komponen terbesar 13 simpul dan 12 sisi.
- **Usulan caption:** Distribusi ukuran 388 komponen terhubung. Hampir semua komponen berbentuk bintang dengan satu restoran; hanya dua komponen yang menghubungkan dua restoran. `\label{fig:distribusi_komponen}`

## 11. `jangkauan_restoran`
- **Isi:** tujuan langsung vs tujuan terjangkau BFS untuk 390 restoran. 386 restoran berada di garis diagonal (153 di antaranya punya 11 tujuan). Empat restoran berada di atas garis:
  - AGRRES07: 4 → 8
  - AGRRES08: 6 → 8
  - AGRRES010 dan AGRRES11: 6 → 9 (berimpit pada satu titik)
- **Usulan caption:** Banyak titik tujuan langsung dibandingkan banyak titik tujuan yang terjangkau BFS untuk 390 restoran. Hanya empat restoran yang jangkauannya bertambah melalui restoran lain. `\label{fig:jangkauan_restoran}`

## 12. `operasi_dasar`
- **Isi:** (a) Banyak perbandingan C = V + 2E pada n baris pertama data asli (13 nilai n, log–log). Pembanding: batas terbaik 4, batas terburuk 4n, dan graf sintetis 3n + 1. Pada n = 9199, C = 10702. (b) C/n turun dari 4,00 (n ≤ 10) menjadi 1,16 (n = 9199). Pembanding: garis 4 dan garis 3 + 1/n.
- **Usulan caption:** Banyak operasi dasar penelusuran seluruh graf pada data asli. (a) $C = V + 2E$ selalu berada di antara batas terbaik dan terburuk. (b) Perbandingan per baris turun dari 4,00 ke 1,16 karena pesanan berulang ke restoran dan titik tujuan yang sama. `\label{fig:operasi_dasar}`

## 13. `pertumbuhan_fungsi`
- **Isi:** (a) Kelas 1, log n, n, n log n, n² (log–log), dengan dua kurva laporan yang disorot: 3n + 1 dan n(n + 1)/2. Pada n = 9199 nilainya 27598 vs 42315400, kira-kira 1533 kali lebih banyak. (b) Skala linear n ≤ 40; kedua kurva berpotongan di n ≈ 5,37.
- **Usulan caption:** Kelas efisiensi dasar. Desain BFS per level tumbuh linear ($3n+1$), sedangkan varian rekursif naif tumbuh kuadratik ($n(n+1)/2$) dan sudah lebih mahal sejak $n \ge 6$. `\label{fig:pertumbuhan_fungsi}`

## 14. `kedalaman_rekursi`
- **Isi:** kedalaman rekursi K terhadap V (log–log). Garis teoretis:
  - bintang: K = 3, Θ(1)
  - pohon biner seimbang: K = log₂(V + 1) + 1, Θ(log V)
  - rantai: K = V + 1, Θ(V); bernilai 9201 pada V = 9200

  Titik terukur dari CSV Go: rantai dan bintang tepat di garisnya. Data asli bernilai K = 3 (n ≤ 1000) atau K = 5 (n ≥ 2000). Kolom ini adalah kedalaman maksimum dari simpul awal yang dipilih `Telusuri-Semua` menurut urutan indeks, bukan dari sembarang simpul (dari sembarang simpul maksimumnya 6).
- **Usulan caption:** Kedalaman rekursi BFS-Rekursif terhadap banyak simpul. Kedalaman ditentukan oleh bentuk graf: konstan pada bintang, logaritmik pada pohon seimbang, dan linear pada rantai. Titik adalah hasil pengukuran program Go. `\label{fig:kedalaman_rekursi}`

## 15. `running_time_go`
- **Isi:** running time Go (µs) terhadap n untuk tiga skenario, dibuat ulang dari CSV terbaru. PNG lama di `outputs/grafik/running_time_go.png` sudah basi dan tidak dipakai. Nilai pada n = 9199 (iteratif / rekursif):

  | Skenario | Iteratif | Rekursif |
  |---|---|---|
  | Data asli | 255,8 | 240,3 |
  | Graf bintang | 283,9 | 290,4 |
  | Graf rantai | 247,6 | 435,0 |

  Nilai ini sama dengan Tabel 9 laporan lama.
- **Usulan caption:** Running time BFS iteratif dan BFS rekursif pada program Go (median lima sampel, satu penelusuran seluruh graf). Kedua algoritma tumbuh linear; selisih terbesar terjadi pada graf rantai. `\label{fig:running_time_go}`

## 16. `waktu_per_ve_go`
- **Isi:** waktu per (V + E) dalam ns (sumbu n log). Nilai pada n = 9199 (iteratif / rekursif):

  | Skenario | Iteratif | Rekursif |
  |---|---|---|
  | Data asli | 35,2 ns | 33,1 ns |
  | Graf bintang | 15,4 ns | 15,8 ns |
  | Graf rantai | 13,5 ns | 23,6 ns |

  Titik pada n kecil berisik; bintang n = 100 iteratif sekitar 78 ns.
- **Catatan angka:** kontrak menyebut "~14–15 ns pada graf sintetis". Itu benar untuk iteratif (13,5 dan 15,4) dan rekursif bintang (15,8), tetapi rekursif rantai 23,6 ns.
- **Usulan caption:** Waktu per unit $(V+E)$ pada program Go. Kurva yang mendatar untuk $n \ge 1000$ menunjukkan pertumbuhan linear. Data asli sekitar 35 ns per unit karena biaya tetap per komponen ($q = 388$), sedangkan graf sintetis sekitar 14–16 ns. `\label{fig:waktu_per_ve_go}`

## 17. `loglog_go`
- **Isi:** log T vs log(V + E). Regresi kuadrat terkecil hanya untuk n ≥ 1000 (titik n < 1000 dipudarkan). Kemiringan iteratif / rekursif:

  | Skenario | Iteratif | Rekursif |
  |---|---|---|
  | Data asli | 0,83 | 0,75 |
  | Graf bintang | 1,05 | 1,08 |
  | Graf rantai | 1,00 | 1,05 |

  Ada garis acuan kemiringan 1 (utuh) dan 2 (putus-putus) yang melalui titik iteratif n = 1000.
- **Usulan caption:** Plot log–log running time terhadap $V+E$. Kemiringan regresi untuk $n \ge 1000$ dekat dengan 1 (linear) dan jauh dari 2 (kuadratik). Kemiringan data asli lebih kecil karena suku biaya per komponen $Dq$. `\label{fig:loglog_go}`

## 18. `rasio_rek_iter`
- **Isi:** rasio T_rek/T_it terhadap n untuk tiga skenario, semua 13 titik apa adanya. Panel (a) Go, panel (b) Python.
  - **Go, rantai, n ≥ 1000:** 1,32; 1,36; 1,52; 1,15; 1,37; 1,76. Turun di n = 6000, jadi tidak monoton.
  - **Go, n = 9199:** data asli 0,94; bintang 1,02; rantai 1,76.
  - **Python, n = 9199:** data asli 0,99; bintang 0,85; rantai 2,01.
  - **Python, rantai, n ≥ 1000:** 1,56; 1,85; 1,80; 2,26; 2,18; 2,01.
  - **Titik ekstrem Go:** bintang n = 100 bernilai 0,42 (derau), data asli n = 6000 bernilai 1,50.
- **Usulan caption:** Rasio running time BFS rekursif terhadap BFS iteratif pada (a) Go dan (b) Python. Rasio pada graf rantai konsisten di atas 1 tetapi tidak naik monoton, sedangkan pada bintang dan data asli rasio berfluktuasi di sekitar 1. `\label{fig:rasio_rek_iter}`

## 19. `python_vs_go`
- **Isi:** running time Python (penanda kosong, garis putus) vs Go (penanda penuh, garis utuh), log–log, untuk tiga skenario. Faktor Python ÷ Go pada n = 9199 (iteratif / rekursif):

  | Skenario | Iteratif | Rekursif |
  |---|---|---|
  | Data asli | 10,3× | 10,8× |
  | Graf bintang | 18,3× | 15,2× |
  | Graf rantai | 21,2× | 24,3× |

  Kemiringan Python untuk n ≥ 1000 (dihitung skrip, tidak tercetak di gambar):

  | Skenario | Iteratif | Rekursif |
  |---|---|---|
  | Data asli | 0,92 | 0,68 |
  | Graf bintang | 1,00 | 0,84 |
  | Graf rantai | 0,89 | 1,03 |

- **Usulan caption:** Running time implementasi Python dan Go. Kedua bahasa menunjukkan kemiringan yang sama (kelas kompleksitas sama), tetapi Python sekitar 10–24 kali lebih lambat karena faktor konstan interpreter. `\label{fig:python_vs_go}`

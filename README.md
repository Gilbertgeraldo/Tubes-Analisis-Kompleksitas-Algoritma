# Analisis Kompleksitas BFS Iteratif dan BFS Rekursif

Tugas Besar Analisis Kompleksitas Algoritma, Kelompok 14.
Studi kasus: jangkauan restoran pada dataset Food Delivery Time.

Anggota:

- Gilbert Geraldo (103052500054)
- Bennedictus Naruna Damba Prabawa (103052500065)

## Isi repo

- `laporan/`: laporan dalam format Word dan PDF
- `laporan/gambar/`: gambar pendukung laporan
- `go/`: program BFS iteratif dan rekursif beserta pengukuran running time
- `delivery_graph.py`: pembersihan data dan pembuatan graf
- `bfs_iteratif_vs_rekursif.ipynb`: percobaan versi Python
- `web/presentasi.html`: halaman presentasi, cukup dibuka di browser
- `Food_Time new.csv`: dataset dari [Kaggle](https://www.kaggle.com/datasets/willianoliveiragibin/food-delivery-time)

## Menjalankan

Jalankan dari folder utama repo. Program Go membutuhkan Go 1.25.1 atau lebih baru.

```
go run ./go
go test ./go/...
```

Program Python membutuhkan Python 3.9 atau lebih baru.

```
python delivery_graph.py
python -m unittest -v
```

Notebook membutuhkan `pandas`, `numpy`, `matplotlib`, dan `ipykernel`. Hasil program disimpan di folder `outputs/`.

// Program terminal untuk membandingkan BFS iteratif dan BFS rekursif pada
// graf restoran-tujuan. Data dibaca dari file lokal "data_asli/Food_Time new.csv"
// (salinan dataset Kaggle "Food Delivery Time").
package main

import (
	"bufio"
	"flag"
	"fmt"
	"os"
	"path/filepath"
	"sort"
	"strconv"
	"strings"
	"time"
)

type aplikasi struct {
	ds      *Dataset
	outDir  string
	masukan *bufio.Scanner
}

func main() {
	pathData := flag.String("data", "", "lokasi Food_Time new.csv (bawaan: dicari di data_asli/ pada folder ini dan folder induk)")
	outDir := flag.String("out", "", "folder hasil CSV/SVG (bawaan: outputs/go di samping dataset)")
	flag.Parse()

	path, err := cariDataset(*pathData)
	if err != nil {
		fmt.Fprintln(os.Stderr, "Gagal:", err)
		os.Exit(1)
	}
	ds, err := BacaDataset(path)
	if err != nil {
		fmt.Fprintln(os.Stderr, "Gagal membaca dataset:", err)
		os.Exit(1)
	}
	if len(ds.Pesanan) == 0 {
		fmt.Fprintln(os.Stderr, "Tidak ada baris yang lolos pembersihan.")
		os.Exit(1)
	}
	if *outDir == "" {
		*outDir = filepath.Join(filepath.Dir(path), "outputs", "go")
	}

	app := &aplikasi{ds: ds, outDir: *outDir, masukan: bufio.NewScanner(os.Stdin)}
	app.jalankan()
}

func cariDataset(diminta string) (string, error) {
	kandidat := []string{diminta}
	if diminta == "" {
		kandidat = []string{
			filepath.Join("data_asli", "Food_Time new.csv"),
			filepath.Join("..", "data_asli", "Food_Time new.csv"),
		}
	}
	for _, k := range kandidat {
		if _, err := os.Stat(k); err == nil {
			return filepath.Abs(k)
		}
	}
	return "", fmt.Errorf("dataset tidak ditemukan (%s); pakai -data <path>", strings.Join(kandidat, ", "))
}

func (a *aplikasi) jalankan() {
	for {
		fmt.Println()
		fmt.Println("╔══════════════════════════════════════════════════════════════╗")
		fmt.Println("║   ANALISIS KOMPLEKSITAS: BFS ITERATIF vs BFS REKURSIF        ║")
		fmt.Println("║   Studi kasus: jangkauan restoran - Food Delivery Time       ║")
		fmt.Println("╚══════════════════════════════════════════════════════════════╝")
		fmt.Printf("  Dataset: %d baris bersih dari %d (%d dikeluarkan)\n\n",
			len(a.ds.Pesanan), a.ds.TotalBaris, a.ds.JumlahDikeluarkan())
		fmt.Println("  1. Jalankan BFS Iteratif")
		fmt.Println("  2. Jalankan BFS Rekursif")
		fmt.Println("  3. Bandingkan running time (tabel + grafik)")
		fmt.Println("  4. Info dataset dan graf")
		fmt.Println("  0. Keluar")
		pilihan, ok := a.tanya("\nPilih menu [0-4]: ")
		if !ok {
			return
		}
		switch pilihan {
		case "1":
			a.jalankanSatu("Iteratif", BFSIteratif)
		case "2":
			a.jalankanSatu("Rekursif", BFSRekursif)
		case "3":
			a.bandingkan()
		case "4":
			a.info()
		case "0":
			fmt.Println("Selesai.")
			return
		default:
			fmt.Println("Pilihan tidak dikenal.")
		}
	}
}

// tanya membaca satu baris; false jika input habis (EOF).
func (a *aplikasi) tanya(prompt string) (string, bool) {
	fmt.Print(prompt)
	if !a.masukan.Scan() {
		fmt.Println()
		return "", false
	}
	return strings.TrimSpace(a.masukan.Text()), true
}

// tanyaUkuran meminta input size n (banyak baris pesanan yang dipakai).
func (a *aplikasi) tanyaUkuran() (int, bool) {
	maks := len(a.ds.Pesanan)
	for {
		teks, ok := a.tanya(fmt.Sprintf("Input size n (1-%d, Enter = semua): ", maks))
		if !ok {
			return 0, false
		}
		if teks == "" {
			return maks, true
		}
		n, err := strconv.Atoi(teks)
		if err == nil && n >= 1 && n <= maks {
			return n, true
		}
		fmt.Printf("  n harus bilangan bulat 1-%d.\n", maks)
	}
}

func (a *aplikasi) jalankanSatu(nama string, bfs FungsiBFS) {
	n, ok := a.tanyaUkuran()
	if !ok {
		return
	}
	g := BangunGraf(a.ds.Pesanan[:n])
	komp := HitungKomponen(g, bfs)

	// Restoran bawaan sama dengan delivery_graph.py: yang paling banyak
	// menjangkau tujuan tambahan lewat restoran lain, lalu yang jangkauannya
	// terbesar, lalu ID terkecil.
	var restoran []string
	for _, label := range g.Label {
		if strings.HasPrefix(label, "R:") {
			restoran = append(restoran, label)
		}
	}
	sort.Strings(restoran)
	skor := func(label string) (tambahan, jangkauan int) {
		i, _ := g.Indeks(label)
		jangkauan = komp.TujuanPer[komp.Anggota[i]]
		return jangkauan - len(g.Adj[i]), jangkauan
	}
	pilihan := restoran[0]
	for _, r := range restoran[1:] {
		tr, jr := skor(r)
		tp, jp := skor(pilihan)
		if tr > tp || (tr == tp && jr > jp) {
			pilihan = r
		}
	}
	for {
		teks, ok := a.tanya(fmt.Sprintf("ID restoran (contoh CHENRES12, Enter = %s): ", strings.TrimPrefix(pilihan, "R:")))
		if !ok {
			return
		}
		if teks == "" {
			break
		}
		kandidat := "R:" + strings.ToUpper(strings.TrimPrefix(teks, "R:"))
		if _, ada := g.Indeks(kandidat); ada {
			pilihan = kandidat
			break
		}
		fmt.Printf("  %s tidak ada di %d baris pertama.\n", teks, n)
	}
	awal, _ := g.Indeks(pilihan)

	jarak := JarakKosong(g)
	urutan := bfs(g, awal, jarak)
	waktuSatu := ukurRataRata(func() int { return len(bfs(g, awal, JarakKosong(g))) })
	waktuSemua := ukurRataRata(func() int { return telusuriSemua(g, bfs) })

	type tujuan struct {
		label string
		hop   int
	}
	var daftar []tujuan
	langsung := 0
	for _, v := range urutan {
		if strings.HasPrefix(g.Label[v], "D:") {
			daftar = append(daftar, tujuan{g.Label[v], jarak[v]})
			if jarak[v] == 1 {
				langsung++
			}
		}
	}

	fmt.Printf("\n== BFS %s dari %s (n = %d, V = %d, E = %d) ==\n", nama, strings.TrimPrefix(pilihan, "R:"), n, g.JumlahSimpul(), g.JumlahSisi)
	fmt.Printf("%-4s %-40s %s\n", "No", "Titik tujuan (kota:lat,lon)", "Langkah BFS")
	for i, t := range daftar {
		if i == 20 {
			fmt.Printf("     ... %d tujuan lain\n", len(daftar)-20)
			break
		}
		fmt.Printf("%-4d %-40s %d\n", i+1, strings.TrimPrefix(t.label, "D:"), t.hop)
	}
	fmt.Printf("\nTujuan langsung (1 langkah): %d\n", langsung)
	fmt.Printf("Tujuan terjangkau total     : %d (lewat tujuan bersama dan restoran lain)\n", len(daftar))
	fmt.Printf("Running time BFS dari restoran ini : %s\n", formatWaktu(waktuSatu))
	fmt.Printf("Running time telusuri seluruh graf : %s (%d komponen)\n", formatWaktu(waktuSemua), komp.Jumlah)
	a.tanya("\nTekan Enter untuk kembali ke menu...")
}

func (a *aplikasi) bandingkan() {
	skenario := daftarSkenario(a.ds)
	fmt.Println("\nSkenario graf:")
	for i, s := range skenario {
		fmt.Printf("  %d. %s - %s\n", i+1, s.Nama, s.Catatan)
	}
	fmt.Println("  4. Semua skenario")
	teks, ok := a.tanya("Pilih skenario [1-4, Enter = 1]: ")
	if !ok {
		return
	}
	var dipilih []Skenario
	switch teks {
	case "", "1":
		dipilih = skenario[:1]
	case "2", "3":
		i, _ := strconv.Atoi(teks)
		dipilih = skenario[i-1 : i]
	case "4":
		dipilih = skenario
	default:
		fmt.Println("Pilihan tidak dikenal.")
		return
	}

	var ukuran []int
	for {
		teks, ok := a.tanya(fmt.Sprintf("Daftar input size (contoh 1,10,20,50 atau 10-1000:10; Enter = %s): ", gabung(ukuranBawaan)))
		if !ok {
			return
		}
		var err error
		if ukuran, err = UraiUkuran(teks); err == nil {
			break
		}
		fmt.Println(" ", err)
	}

	for _, s := range dipilih {
		fmt.Printf("\n### %s\n", s.Nama)
		if s.Kode == "data" && ukuran[len(ukuran)-1] > len(a.ds.Pesanan) {
			fmt.Printf("  (ukuran di atas %d dibatasi ke jumlah baris data)\n", len(a.ds.Pesanan))
		}
		mulai := time.Now()
		hasil := Bandingkan(s, ukuran, os.Stdout)
		CetakTabel(os.Stdout, hasil)
		CetakGrafik(os.Stdout, s.Nama, hasil)

		csvPath := filepath.Join(a.outDir, "running_time_"+s.Kode+".csv")
		svgPath := filepath.Join(a.outDir, "grafik_"+s.Kode+".svg")
		if err := SimpanCSV(csvPath, s, hasil); err != nil {
			fmt.Println("  Gagal menyimpan CSV:", err)
		}
		if err := SimpanSVG(svgPath, s, hasil); err != nil {
			fmt.Println("  Gagal menyimpan grafik:", err)
		}
		fmt.Printf("\nTersimpan: %s\n           %s  (buka di browser)\n", csvPath, svgPath)
		fmt.Printf("Lama pengukuran: %s\n", time.Since(mulai).Round(time.Millisecond))
	}
	a.tanya("\nTekan Enter untuk kembali ke menu...")
}

func (a *aplikasi) info() {
	g := BangunGraf(a.ds.Pesanan)
	komp := HitungKomponen(g, BFSIteratif)
	restoran := 0
	for _, label := range g.Label {
		if strings.HasPrefix(label, "R:") {
			restoran++
		}
	}
	fmt.Println("\n== Info dataset dan graf ==")
	fmt.Printf("Baris CSV              : %d\n", a.ds.TotalBaris)
	fmt.Printf("Baris dipakai          : %d\n", len(a.ds.Pesanan))
	for alasan, jml := range a.ds.Dikeluarkan {
		fmt.Printf("Dikeluarkan (%s): %d\n", alasan, jml)
	}
	fmt.Printf("Simpul (V)             : %d (%d restoran, %d titik tujuan)\n", g.JumlahSimpul(), restoran, g.JumlahSimpul()-restoran)
	fmt.Printf("Sisi unik (E)          : %d\n", g.JumlahSisi)
	fmt.Printf("Komponen terhubung     : %d, terbesar %d simpul\n", komp.Jumlah, komp.Terbesar)
	fmt.Println("Kompleksitas           : BFS iteratif O(V+E); BFS rekursif O(V+E) + O(L) pemanggilan, L = banyak level")
	a.tanya("\nTekan Enter untuk kembali ke menu...")
}

func gabung(xs []int) string {
	s := make([]string, len(xs))
	for i, x := range xs {
		s[i] = strconv.Itoa(x)
	}
	return strings.Join(s, ",")
}

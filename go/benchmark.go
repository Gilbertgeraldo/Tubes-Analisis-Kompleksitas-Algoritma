package main

import (
	"encoding/csv"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"slices"
	"strconv"
	"strings"
	"time"
)

const (
	putaranUkur = 5 // pengukuran per algoritma; diambil median
	// Lama minimum satu batch. Resolusi time.Now() di Windows sekitar 0,5 ms,
	// jadi batch 20 ms menjaga galat pembulatan timer di bawah ~2,5%.
	targetBatch = 20 * time.Millisecond
	lebarBatang = 46
)

// Skenario menentukan bentuk graf untuk input size n.
type Skenario struct {
	Kode    string
	Nama    string
	Catatan string
	Bangun  func(n int) (*Graf, int) // mengembalikan graf dan n yang benar-benar dipakai
}

// HasilUkur adalah satu baris tabel perbandingan.
type HasilUkur struct {
	N, V, E  int
	Level    int // kedalaman rekursi BFS rekursif = banyak level terdalam + 1
	Iteratif time.Duration
	Rekursif time.Duration
	Sama     bool
}

var ukuranBawaan = []int{1, 10, 20, 50, 100, 200, 500, 1000, 2000, 4000, 6000, 8000, 9199}

// Wadah hasil agar kompilator tidak membuang pemanggilan yang diukur.
var wadah int

func daftarSkenario(ds *Dataset) []Skenario {
	return []Skenario{
		{
			Kode: "data", Nama: "Data asli (kasus rata-rata)",
			Catatan: "n = banyak baris pesanan pertama yang dipakai",
			Bangun: func(n int) (*Graf, int) {
				n = min(n, len(ds.Pesanan))
				return BangunGraf(ds.Pesanan[:n]), n
			},
		},
		{
			Kode: "bintang", Nama: "Graf bintang (kasus terbaik rekursi)",
			Catatan: "1 restoran ke n tujuan; kedalaman rekursi 3",
			Bangun:  func(n int) (*Graf, int) { return GrafBintang(n), n },
		},
		{
			Kode: "rantai", Nama: "Graf rantai (kasus terburuk rekursi)",
			Catatan: "n sisi berurutan; kedalaman rekursi n+2",
			Bangun:  func(n int) (*Graf, int) { return GrafRantai(n), n },
		},
	}
}

// ukurRataRata mengembalikan median waktu satu kali kerja().
// Ukuran batch dikalibrasi supaya satu batch berlangsung >= targetBatch.
func ukurRataRata(kerja func() int) time.Duration {
	batch := 1
	for {
		mulai := time.Now()
		for i := 0; i < batch; i++ {
			wadah += kerja()
		}
		if time.Since(mulai) >= targetBatch || batch >= 1<<24 {
			break
		}
		batch *= 2
	}
	sampel := make([]time.Duration, putaranUkur)
	for p := range sampel {
		mulai := time.Now()
		for i := 0; i < batch; i++ {
			wadah += kerja()
		}
		sampel[p] = time.Since(mulai) / time.Duration(batch)
	}
	slices.Sort(sampel)
	return sampel[len(sampel)/2]
}

// kedalamanRekursi menghitung berapa kali bfsLevel dipanggil bertumpuk pada
// komponen terdalam.
func kedalamanRekursi(g *Graf) int {
	jarak := JarakKosong(g)
	terdalam := 0
	for v := range g.Adj {
		if jarak[v] < 0 {
			for _, u := range BFSIteratif(g, v, jarak) {
				terdalam = max(terdalam, jarak[u])
			}
		}
	}
	return terdalam + 2 // level 0..terdalam, ditambah panggilan basis
}

// hasilSama memastikan kedua algoritma memberi jarak yang identik.
func hasilSama(g *Graf) bool {
	a, b := JarakKosong(g), JarakKosong(g)
	for v := range g.Adj {
		if a[v] < 0 {
			BFSIteratif(g, v, a)
			BFSRekursif(g, v, b)
		}
	}
	return slices.Equal(a, b)
}

// Bandingkan mengukur kedua algoritma untuk setiap input size.
func Bandingkan(s Skenario, ukuran []int, progres io.Writer) []HasilUkur {
	var hasil []HasilUkur
	sudah := map[int]bool{}
	for _, n := range ukuran {
		g, nNyata := s.Bangun(n)
		if sudah[nNyata] {
			continue
		}
		sudah[nNyata] = true
		fmt.Fprintf(progres, "\r  mengukur n = %-8d", nNyata)
		// Selang-seling urutan agar efek cache/GC tidak selalu merugikan satu pihak.
		iter := func() int { return telusuriSemua(g, BFSIteratif) }
		reku := func() int { return telusuriSemua(g, BFSRekursif) }
		var it, rek time.Duration
		if len(hasil)%2 == 0 {
			it, rek = ukurRataRata(iter), ukurRataRata(reku)
		} else {
			rek, it = ukurRataRata(reku), ukurRataRata(iter)
		}
		hasil = append(hasil, HasilUkur{
			N: nNyata, V: g.JumlahSimpul(), E: g.JumlahSisi,
			Level: kedalamanRekursi(g), Iteratif: it, Rekursif: rek, Sama: hasilSama(g),
		})
	}
	fmt.Fprintf(progres, "\r%30s\r", "")
	return hasil
}

func mikrodetik(d time.Duration) float64 { return float64(d.Nanoseconds()) / 1e3 }

func formatWaktu(d time.Duration) string {
	us := mikrodetik(d)
	switch {
	case us >= 1000:
		return fmt.Sprintf("%.3f ms", us/1000)
	case us >= 10:
		return fmt.Sprintf("%.1f µs", us)
	default:
		return fmt.Sprintf("%.3f µs", us)
	}
}

// CetakTabel menampilkan tabel perbandingan running time.
func CetakTabel(w io.Writer, hasil []HasilUkur) {
	garis := strings.Repeat("─", 94)
	fmt.Fprintln(w, garis)
	fmt.Fprintf(w, "%8s %8s %8s %11s │ %14s %14s │ %9s  %s\n",
		"n", "V", "E", "Kedalaman", "Iteratif", "Rekursif", "Rek/Iter", "Hasil")
	fmt.Fprintln(w, garis)
	for _, h := range hasil {
		sama := "sama"
		if !h.Sama {
			sama = "BERBEDA!"
		}
		fmt.Fprintf(w, "%8d %8d %8d %11d │ %14s %14s │ %8.2fx  %s\n",
			h.N, h.V, h.E, h.Level, formatWaktu(h.Iteratif), formatWaktu(h.Rekursif),
			float64(h.Rekursif)/float64(h.Iteratif), sama)
	}
	fmt.Fprintln(w, garis)
	fmt.Fprintln(w, "Waktu = median satu penelusuran seluruh graf. Kedalaman = pemanggilan bfsLevel yang bertumpuk.")
}

// CetakGrafik menggambar grafik batang horizontal di terminal.
func CetakGrafik(w io.Writer, judul string, hasil []HasilUkur) {
	var terbesar time.Duration
	for _, h := range hasil {
		terbesar = max(terbesar, h.Iteratif, h.Rekursif)
	}
	if terbesar == 0 {
		return
	}
	batang := func(d time.Duration, isi string) string {
		panjang := int(float64(d) / float64(terbesar) * lebarBatang)
		if d > 0 && panjang == 0 {
			return "▏"
		}
		return strings.Repeat(isi, panjang)
	}
	fmt.Fprintf(w, "\nGrafik running time - %s\n", judul)
	fmt.Fprintln(w, "  █ iteratif   ░ rekursif   (panjang batang sebanding dengan waktu)")
	for _, h := range hasil {
		fmt.Fprintf(w, "%8d │%s %s\n", h.N, batang(h.Iteratif, "█"), formatWaktu(h.Iteratif))
		fmt.Fprintf(w, "%8s │%s %s\n", "", batang(h.Rekursif, "░"), formatWaktu(h.Rekursif))
	}
	fmt.Fprintf(w, "%8s └%s\n", "n", strings.Repeat("─", lebarBatang+12))
}

// SimpanCSV menulis hasil pengukuran agar bisa dipakai notebook atau laporan.
func SimpanCSV(path string, s Skenario, hasil []HasilUkur) error {
	if err := os.MkdirAll(filepath.Dir(path), 0o755); err != nil {
		return err
	}
	f, err := os.Create(path)
	if err != nil {
		return err
	}
	defer f.Close()
	w := csv.NewWriter(f)
	w.Write([]string{"skenario", "n", "V", "E", "kedalaman_rekursi", "iteratif_us", "rekursif_us", "rasio_rek_iter", "hasil_sama"})
	for _, h := range hasil {
		w.Write([]string{
			s.Kode, strconv.Itoa(h.N), strconv.Itoa(h.V), strconv.Itoa(h.E), strconv.Itoa(h.Level),
			strconv.FormatFloat(mikrodetik(h.Iteratif), 'f', 4, 64),
			strconv.FormatFloat(mikrodetik(h.Rekursif), 'f', 4, 64),
			strconv.FormatFloat(float64(h.Rekursif)/float64(h.Iteratif), 'f', 4, 64),
			strconv.FormatBool(h.Sama),
		})
	}
	w.Flush()
	return w.Error()
}

// UraiUkuran membaca daftar input size seperti "1,10,100" atau "10-100:10".
func UraiUkuran(teks string) ([]int, error) {
	teks = strings.TrimSpace(teks)
	if teks == "" {
		return slices.Clone(ukuranBawaan), nil
	}
	var hasil []int
	for _, bagian := range strings.Split(teks, ",") {
		bagian = strings.TrimSpace(bagian)
		if bagian == "" {
			continue
		}
		if dari, sisa, rentang := strings.Cut(bagian, "-"); rentang {
			sampai, langkahTeks, adaLangkah := strings.Cut(sisa, ":")
			a, err1 := strconv.Atoi(strings.TrimSpace(dari))
			b, err2 := strconv.Atoi(strings.TrimSpace(sampai))
			langkah := 1
			var err3 error
			if adaLangkah {
				langkah, err3 = strconv.Atoi(strings.TrimSpace(langkahTeks))
			}
			if err1 != nil || err2 != nil || err3 != nil || a < 1 || b < a || langkah < 1 {
				return nil, fmt.Errorf("rentang %q tidak valid (contoh: 10-100:10)", bagian)
			}
			for n := a; n <= b; n += langkah {
				hasil = append(hasil, n)
			}
			continue
		}
		n, err := strconv.Atoi(bagian)
		if err != nil || n < 1 {
			return nil, fmt.Errorf("ukuran %q harus bilangan bulat >= 1", bagian)
		}
		hasil = append(hasil, n)
	}
	if len(hasil) == 0 {
		return nil, fmt.Errorf("tidak ada ukuran input")
	}
	slices.Sort(hasil)
	return slices.Compact(hasil), nil
}

package main

import (
	"fmt"
	"strings"
)

// Graf tidak berarah dengan adjacency list. Simpul restoran berlabel
// "R:<ID>", simpul tujuan berlabel "D:<kota>:<lat>,<lon>".
type Graf struct {
	Label      []string
	Adj        [][]int
	JumlahSisi int
	indeks     map[string]int
}

// FungsiBFS adalah bentuk umum BFSIteratif dan BFSRekursif sehingga keduanya
// bisa ditukar saat pengukuran.
type FungsiBFS func(g *Graf, awal int, jarak []int) []int

func grafBaru() *Graf { return &Graf{indeks: map[string]int{}} }

func (g *Graf) simpul(label string) int {
	if i, ada := g.indeks[label]; ada {
		return i
	}
	g.indeks[label] = len(g.Label)
	g.Label = append(g.Label, label)
	g.Adj = append(g.Adj, nil)
	return len(g.Label) - 1
}

func (g *Graf) sisi(a, b int) {
	g.Adj[a] = append(g.Adj[a], b)
	g.Adj[b] = append(g.Adj[b], a)
	g.JumlahSisi++
}

// Indeks mengembalikan nomor simpul untuk sebuah label.
func (g *Graf) Indeks(label string) (int, bool) {
	i, ada := g.indeks[label]
	return i, ada
}

// JumlahSimpul mengembalikan V.
func (g *Graf) JumlahSimpul() int { return len(g.Label) }

// BangunGraf menghubungkan restoran dengan setiap titik tujuan yang pernah
// dikirimi. Pesanan berulang pada pasangan yang sama menjadi satu sisi.
func BangunGraf(pesanan []Pesanan) *Graf {
	g := grafBaru()
	sudah := map[[2]int]bool{}
	for _, p := range pesanan {
		r := g.simpul("R:" + p.Restoran)
		d := g.simpul(fmt.Sprintf("D:%s:%.6f,%.6f", p.Kota, p.TujuanLat, p.TujuanLon))
		if !sudah[[2]int{r, d}] {
			sudah[[2]int{r, d}] = true
			g.sisi(r, d)
		}
	}
	return g
}

// GrafBintang: satu restoran mengirim ke n tujuan berbeda. Semua tujuan
// berjarak 1 langkah, jadi BFS rekursif hanya turun 2 level (kasus terbaik).
func GrafBintang(n int) *Graf {
	g := grafBaru()
	pusat := g.simpul("R:PUSAT")
	for i := 0; i < n; i++ {
		g.sisi(pusat, g.simpul(fmt.Sprintf("D:%d", i)))
	}
	return g
}

// GrafRantai: restoran dan tujuan tersambung berselang-seling dalam satu
// lintasan dengan n sisi. Setiap level hanya berisi satu simpul, jadi BFS
// rekursif turun n+1 level (kasus terburuk).
func GrafRantai(n int) *Graf {
	g := grafBaru()
	prev := g.simpul("R:0")
	for i := 1; i <= n; i++ {
		jenis := "D"
		if i%2 == 0 {
			jenis = "R"
		}
		cur := g.simpul(fmt.Sprintf("%s:%d", jenis, i))
		g.sisi(prev, cur)
		prev = cur
	}
	return g
}

// BFSIteratif menelusuri graf dari simpul awal memakai antrean eksplisit.
// jarak[v] < 0 berarti v belum dikunjungi; setelah selesai jarak[v] berisi
// jumlah langkah dari awal. Mengembalikan simpul dalam urutan kunjungan.
//
// Setiap simpul masuk antrean sekali dan setiap adjacency list dibaca sekali:
// T(V, E) = O(V + E).
func BFSIteratif(g *Graf, awal int, jarak []int) []int {
	jarak[awal] = 0
	antrean := []int{awal}
	for kepala := 0; kepala < len(antrean); kepala++ {
		u := antrean[kepala]
		for _, v := range g.Adj[u] {
			if jarak[v] < 0 {
				jarak[v] = jarak[u] + 1
				antrean = append(antrean, v)
			}
		}
	}
	return antrean
}

// BFSRekursif menghasilkan jarak dan urutan kunjungan yang sama dengan
// BFSIteratif, tetapi setiap level BFS diproses oleh satu pemanggilan rekursif.
func BFSRekursif(g *Graf, awal int, jarak []int) []int {
	jarak[awal] = 0
	urutan := []int{awal}
	return bfsLevel(g, urutan, 0, jarak)
}

// bfsLevel memproses frontier urutan[mulai:] lalu memanggil dirinya sendiri
// untuk level berikutnya. Basis: frontier kosong.
//
// T(F_k) = Σ deg(u) untuk u di F_k + T(F_{k+1}), dengan F_k level ke-k.
// Karena setiap simpul hanya muncul di satu level, jumlahnya O(V + E),
// ditambah O(L) pemanggilan dengan L = banyak level (≤ V).
func bfsLevel(g *Graf, urutan []int, mulai int, jarak []int) []int {
	akhir := len(urutan)
	if mulai == akhir {
		return urutan
	}
	for _, u := range urutan[mulai:akhir] {
		for _, v := range g.Adj[u] {
			if jarak[v] < 0 {
				jarak[v] = jarak[u] + 1
				urutan = append(urutan, v)
			}
		}
	}
	return bfsLevel(g, urutan, akhir, jarak)
}

// JarakKosong membuat larik jarak berisi -1 untuk seluruh simpul.
func JarakKosong(g *Graf) []int {
	jarak := make([]int, g.JumlahSimpul())
	for i := range jarak {
		jarak[i] = -1
	}
	return jarak
}

// Komponen berisi hasil penelusuran seluruh graf.
type Komponen struct {
	Jumlah    int
	Anggota   []int // Anggota[v] = nomor komponen simpul v (mulai 1)
	TujuanPer []int // TujuanPer[k] = banyak simpul tujuan di komponen k
	Terbesar  int   // ukuran komponen terbesar (simpul)
}

// HitungKomponen menjalankan BFS dari setiap simpul yang belum dikunjungi,
// sehingga seluruh graf tertelusuri tepat sekali: O(V + E).
func HitungKomponen(g *Graf, bfs FungsiBFS) Komponen {
	jarak := JarakKosong(g)
	k := Komponen{Anggota: make([]int, g.JumlahSimpul()), TujuanPer: []int{0}}
	for v := range g.Adj {
		if jarak[v] >= 0 {
			continue
		}
		k.Jumlah++
		tujuan := 0
		terjangkau := bfs(g, v, jarak)
		for _, u := range terjangkau {
			k.Anggota[u] = k.Jumlah
			if strings.HasPrefix(g.Label[u], "D:") {
				tujuan++
			}
		}
		k.TujuanPer = append(k.TujuanPer, tujuan)
		k.Terbesar = max(k.Terbesar, len(terjangkau))
	}
	return k
}

// telusuriSemua adalah inti yang diukur saat benchmark: penelusuran seluruh
// graf tanpa pembukuan tambahan, agar yang terukur hanya algoritmanya.
func telusuriSemua(g *Graf, bfs FungsiBFS) int {
	jarak := JarakKosong(g)
	komponen := 0
	for v := range g.Adj {
		if jarak[v] < 0 {
			bfs(g, v, jarak)
			komponen++
		}
	}
	return komponen
}

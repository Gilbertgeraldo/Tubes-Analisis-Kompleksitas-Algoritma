package main

import (
	"math"
	"slices"
	"testing"
)

func TestParseKoordinat(t *testing.T) {
	kasus := []struct {
		mentah  string
		lintang bool
		harap   float64
	}{
		{"12.972.793", true, 12.972793},
		{"1.856.245", true, 18.56245},
		{"8.533.982", false, 85.33982},
		{"758.934", false, 75.8934},
		{"-12.913.041", true, 12.913041},
	}
	for _, k := range kasus {
		got, ok := parseKoordinat(k.mentah, k.lintang)
		if !ok || math.Abs(got-k.harap) > 1e-9 {
			t.Errorf("parseKoordinat(%q) = %v, %v; ingin %v", k.mentah, got, ok, k.harap)
		}
	}
	for _, mentah := range []string{"0", "N/A", "55.555.555"} {
		if _, ok := parseKoordinat(mentah, true); ok {
			t.Errorf("parseKoordinat(%q) seharusnya tidak valid", mentah)
		}
	}
}

func TestTujuanBersamaMenyambungkanRestoran(t *testing.T) {
	g := BangunGraf([]Pesanan{
		{Restoran: "CHENRES01", Kota: "CHEN", TujuanLat: 13.0, TujuanLon: 80.0},
		{Restoran: "CHENRES02", Kota: "CHEN", TujuanLat: 13.0, TujuanLon: 80.0},
		{Restoran: "CHENRES02", Kota: "CHEN", TujuanLat: 13.1, TujuanLon: 80.1},
		{Restoran: "CHENRES02", Kota: "CHEN", TujuanLat: 13.1, TujuanLon: 80.1}, // pesanan berulang
		{Restoran: "MUMRES01", Kota: "MUM", TujuanLat: 19.1, TujuanLon: 72.8},
	})
	if g.JumlahSisi != 4 {
		t.Fatalf("E = %d, ingin 4", g.JumlahSisi)
	}
	for _, bfs := range []FungsiBFS{BFSIteratif, BFSRekursif} {
		awal, _ := g.Indeks("R:CHENRES01")
		jarak := JarakKosong(g)
		bfs(g, awal, jarak)
		jauh, _ := g.Indeks("D:CHEN:13.100000,80.100000")
		if jarak[jauh] != 3 {
			t.Errorf("jarak ke tujuan kedua = %d, ingin 3", jarak[jauh])
		}
		if k := HitungKomponen(g, bfs); k.Jumlah != 2 {
			t.Errorf("komponen = %d, ingin 2", k.Jumlah)
		}
	}
}

func TestIteratifDanRekursifIdentik(t *testing.T) {
	ds, err := BacaDataset("../data_asli/Food_Time new.csv")
	if err != nil {
		t.Skip("dataset tidak tersedia:", err)
	}
	// Angka acuan dari delivery_graph.py.
	if len(ds.Pesanan) != 9199 || ds.JumlahDikeluarkan() != 801 {
		t.Fatalf("pembersihan: %d dipakai, %d dikeluarkan; ingin 9199 dan 801", len(ds.Pesanan), ds.JumlahDikeluarkan())
	}
	grafs := map[string]*Graf{
		"data":    BangunGraf(ds.Pesanan),
		"bintang": GrafBintang(500),
		"rantai":  GrafRantai(500),
	}
	for nama, g := range grafs {
		a, b := JarakKosong(g), JarakKosong(g)
		for v := range g.Adj {
			if a[v] < 0 {
				ua, ub := BFSIteratif(g, v, a), BFSRekursif(g, v, b)
				if !slices.Equal(ua, ub) {
					t.Fatalf("%s: urutan kunjungan berbeda dari simpul %d", nama, v)
				}
			}
		}
		if !slices.Equal(a, b) {
			t.Errorf("%s: jarak berbeda", nama)
		}
	}
	g := grafs["data"]
	if g.JumlahSimpul() != 3824 || g.JumlahSisi != 3439 {
		t.Errorf("V=%d E=%d; ingin 3824 dan 3439", g.JumlahSimpul(), g.JumlahSisi)
	}
	if k := HitungKomponen(g, BFSRekursif); k.Jumlah != 388 || k.Terbesar != 13 {
		t.Errorf("komponen=%d terbesar=%d; ingin 388 dan 13", k.Jumlah, k.Terbesar)
	}
	if k := HitungKomponen(grafs["rantai"], BFSRekursif); k.Jumlah != 1 || kedalamanRekursi(grafs["rantai"]) != 502 {
		t.Errorf("rantai: komponen=%d kedalaman=%d", k.Jumlah, kedalamanRekursi(grafs["rantai"]))
	}
}

func TestUraiUkuran(t *testing.T) {
	got, err := UraiUkuran("100, 1-30:10, 10")
	if err != nil || !slices.Equal(got, []int{1, 10, 11, 21, 100}) {
		t.Errorf("UraiUkuran = %v, %v", got, err)
	}
	for _, salah := range []string{"0", "abc", "50-10"} {
		if _, err := UraiUkuran(salah); err == nil {
			t.Errorf("UraiUkuran(%q) seharusnya gagal", salah)
		}
	}
}

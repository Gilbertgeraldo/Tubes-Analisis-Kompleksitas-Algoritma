package main

import (
	"encoding/csv"
	"fmt"
	"io"
	"math"
	"os"
	"regexp"
	"sort"
	"strconv"
	"strings"
)

// Radius validasi: titik tujuan yang lebih jauh dari ini terhadap pusat kota dianggap rusak.
const radiusKotaKM = 100.0

var (
	polaIDKurir     = regexp.MustCompile(`^([A-Z]+)(RES\d+)DEL\d+$`)
	polaKoordinat   = regexp.MustCompile(`^-?\d+(?:\.\d+)*$`)
	batasLintang    = [2]float64{6, 38}  // rentang lintang India
	batasBujur      = [2]float64{68, 98} // rentang bujur India
	posisiLintang   = []int{1, 2}
	posisiBujur     = []int{2}
	kolomDibutuhkan = []string{
		"Delivery_person_ID",
		"Restaurant_latitude", "Restaurant_longitude",
		"Delivery_location_latitude", "Delivery_location_longitude",
	}
)

// Pesanan adalah satu baris CSV yang lolos pembersihan.
type Pesanan struct {
	Baris     int
	Restoran  string
	Kota      string
	TujuanLat float64
	TujuanLon float64
}

// Dataset menyimpan hasil pembersihan beserta ringkasannya.
type Dataset struct {
	Pesanan     []Pesanan
	TotalBaris  int
	Dikeluarkan map[string]int
}

// parseKoordinat memulihkan titik desimal pada koordinat yang rusak, misalnya
// "12.972.793" menjadi 12.972793. Tanda negatif dibuang bila hasilnya masuk
// rentang India. Nilai "0" dianggap kosong.
func parseKoordinat(mentah string, lintang bool) (float64, bool) {
	nilai := strings.TrimSpace(mentah)
	if nilai == "" || !polaKoordinat.MatchString(nilai) {
		return 0, false
	}
	tanpaTanda := strings.TrimLeft(nilai, "-")
	if tanpaTanda == "0" {
		return 0, false
	}

	batas, posisi := batasBujur, posisiBujur
	if lintang {
		batas, posisi = batasLintang, posisiLintang
	}
	dalamBatas := func(x float64) bool { return batas[0] <= x && x <= batas[1] }

	if strings.Count(tanpaTanda, ".") <= 1 {
		if x, err := strconv.ParseFloat(tanpaTanda, 64); err == nil && dalamBatas(x) {
			return x, true
		}
	}

	digit := strings.ReplaceAll(tanpaTanda, ".", "")
	var kandidat []float64
	for _, p := range posisi {
		if len(digit) <= p {
			continue
		}
		x, err := strconv.ParseFloat(digit[:p]+"."+digit[p:], 64)
		if err == nil && dalamBatas(x) {
			kandidat = append(kandidat, x)
		}
	}
	if len(kandidat) != 1 {
		return 0, false
	}
	return kandidat[0], true
}

func haversineKM(lat1, lon1, lat2, lon2 float64) float64 {
	rad := math.Pi / 180
	dLat, dLon := (lat2-lat1)*rad, (lon2-lon1)*rad
	a := math.Pow(math.Sin(dLat/2), 2) + math.Cos(lat1*rad)*math.Cos(lat2*rad)*math.Pow(math.Sin(dLon/2), 2)
	return 6371.0 * 2 * math.Asin(math.Sqrt(a))
}

func median(xs []float64) float64 {
	s := append([]float64(nil), xs...)
	sort.Float64s(s)
	n := len(s)
	if n%2 == 1 {
		return s[n/2]
	}
	return (s[n/2-1] + s[n/2]) / 2
}

func bulat6(x float64) float64 { return math.Round(x*1e6) / 1e6 }

// BacaDataset membaca file CSV lokal (Food_Time new.csv) dan membersihkannya dengan aturan yang sama
// seperti delivery_graph.py.
func BacaDataset(path string) (*Dataset, error) {
	f, err := os.Open(path)
	if err != nil {
		return nil, err
	}
	defer f.Close()

	r := csv.NewReader(f)
	header, err := r.Read()
	if err != nil {
		return nil, fmt.Errorf("header CSV tidak terbaca: %w", err)
	}
	kolom := map[string]int{}
	for i, nama := range header {
		kolom[strings.TrimPrefix(nama, "\uFEFF")] = i
	}
	for _, nama := range kolomDibutuhkan {
		if _, ada := kolom[nama]; !ada {
			return nil, fmt.Errorf("kolom %q tidak ditemukan", nama)
		}
	}

	type baris struct {
		nomor                int
		kota, restoran       string
		tujuanLat, tujuanLon float64
		tujuanValid          bool
	}
	var semua []baris
	restoranPerKota := map[string][][2]float64{}
	for nomor := 2; ; nomor++ {
		rec, err := r.Read()
		if err == io.EOF {
			break
		}
		if err != nil {
			return nil, fmt.Errorf("baris %d: %w", nomor, err)
		}
		b := baris{nomor: nomor}
		if m := polaIDKurir.FindStringSubmatch(strings.TrimSpace(rec[kolom["Delivery_person_ID"]])); m != nil {
			b.kota, b.restoran = m[1], m[1]+m[2]
		}
		rLat, okRLat := parseKoordinat(rec[kolom["Restaurant_latitude"]], true)
		rLon, okRLon := parseKoordinat(rec[kolom["Restaurant_longitude"]], false)
		tLat, okTLat := parseKoordinat(rec[kolom["Delivery_location_latitude"]], true)
		tLon, okTLon := parseKoordinat(rec[kolom["Delivery_location_longitude"]], false)
		b.tujuanLat, b.tujuanLon, b.tujuanValid = tLat, tLon, okTLat && okTLon
		if b.kota != "" && okRLat && okRLon {
			restoranPerKota[b.kota] = append(restoranPerKota[b.kota], [2]float64{rLat, rLon})
		}
		semua = append(semua, b)
	}

	pusatKota := map[string][2]float64{}
	for kota, titik := range restoranPerKota {
		lats, lons := make([]float64, len(titik)), make([]float64, len(titik))
		for i, t := range titik {
			lats[i], lons[i] = t[0], t[1]
		}
		pusatKota[kota] = [2]float64{median(lats), median(lons)}
	}

	ds := &Dataset{TotalBaris: len(semua), Dikeluarkan: map[string]int{}}
	for _, b := range semua {
		pusat, adaPusat := pusatKota[b.kota]
		switch {
		case b.restoran == "":
			ds.Dikeluarkan["id_restoran_tidak_valid"]++
		case !b.tujuanValid:
			ds.Dikeluarkan["koordinat_tujuan_tidak_valid"]++
		case !adaPusat:
			ds.Dikeluarkan["kota_tanpa_koordinat_acuan"]++
		case haversineKM(pusat[0], pusat[1], b.tujuanLat, b.tujuanLon) > radiusKotaKM:
			ds.Dikeluarkan["tujuan_jauh_dari_kota"]++
		default:
			ds.Pesanan = append(ds.Pesanan, Pesanan{
				Baris:     b.nomor,
				Restoran:  b.restoran,
				Kota:      b.kota,
				TujuanLat: bulat6(b.tujuanLat),
				TujuanLon: bulat6(b.tujuanLon),
			})
		}
	}
	return ds, nil
}

// JumlahDikeluarkan menjumlahkan semua baris yang tidak dipakai.
func (d *Dataset) JumlahDikeluarkan() int {
	total := 0
	for _, n := range d.Dikeluarkan {
		total += n
	}
	return total
}

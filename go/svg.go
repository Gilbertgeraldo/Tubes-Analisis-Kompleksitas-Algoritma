package main

import (
	"fmt"
	"html"
	"math"
	"os"
	"path/filepath"
	"strings"
)

// Warna mengikuti palet kategorikal yang aman untuk buta warna:
// slot 1 (biru) untuk iteratif, slot 2 (oranye) untuk rekursif.
const (
	warnaIteratif  = "#2a78d6"
	warnaRekursif  = "#eb6834"
	warnaPermukaan = "#fcfcfb"
	warnaTeks      = "#0b0b0b"
	warnaTeks2     = "#52514e"
	warnaGrid      = "#e4e3de"
)

// langkahRapi memilih jarak tick 1, 2, 2.5 atau 5 × 10^k.
func langkahRapi(rentang float64, target int) float64 {
	if rentang <= 0 {
		return 1
	}
	kasar := rentang / float64(target)
	pangkat := math.Pow(10, math.Floor(math.Log10(kasar)))
	for _, m := range []float64{1, 2, 2.5, 5, 10} {
		if m*pangkat >= kasar {
			return m * pangkat
		}
	}
	return 10 * pangkat
}

func angkaRingkas(x float64) string {
	switch {
	case x == 0:
		return "0"
	case math.Abs(x) >= 1000 && math.Mod(x, 1000) == 0:
		return fmt.Sprintf("%.0fk", x/1000)
	case math.Abs(x) >= 1000:
		return fmt.Sprintf("%.1fk", x/1000)
	case x == math.Trunc(x):
		return fmt.Sprintf("%.0f", x)
	case math.Abs(x) >= 1:
		return strings.TrimRight(strings.TrimRight(fmt.Sprintf("%.2f", x), "0"), ".")
	default:
		return strings.TrimRight(strings.TrimRight(fmt.Sprintf("%.3f", x), "0"), ".")
	}
}

// SimpanSVG menggambar grafik garis running time iteratif vs rekursif.
func SimpanSVG(path string, s Skenario, hasil []HasilUkur) error {
	if len(hasil) == 0 {
		return fmt.Errorf("tidak ada data untuk digambar")
	}
	const (
		lebar, tinggi            = 820, 480
		kiri, kanan, atas, bawah = 78, 118, 92, 62
	)
	plotW, plotH := float64(lebar-kiri-kanan), float64(tinggi-atas-bawah)

	maxN, maxY := 0.0, 0.0
	for _, h := range hasil {
		maxN = math.Max(maxN, float64(h.N))
		maxY = math.Max(maxY, math.Max(mikrodetik(h.Iteratif), mikrodetik(h.Rekursif)))
	}
	stepX := langkahRapi(maxN, 6)
	stepY := langkahRapi(maxY, 5)
	batasX := math.Max(stepX, math.Ceil(maxN/stepX)*stepX)
	batasY := math.Max(stepY, math.Ceil(maxY/stepY)*stepY)
	px := func(n float64) float64 { return float64(kiri) + n/batasX*plotW }
	py := func(y float64) float64 { return float64(atas) + plotH - y/batasY*plotH }

	var b strings.Builder
	fmt.Fprintf(&b, `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" font-family="Segoe UI, Helvetica, Arial, sans-serif">`+"\n", lebar, tinggi, lebar, tinggi)
	fmt.Fprintf(&b, `<rect width="100%%" height="100%%" fill="%s"/>`+"\n", warnaPermukaan)
	fmt.Fprintf(&b, `<text x="%d" y="34" font-size="18" font-weight="600" fill="%s">Running time BFS iteratif vs rekursif</text>`+"\n", kiri, warnaTeks)
	fmt.Fprintf(&b, `<text x="%d" y="56" font-size="13" fill="%s">%s · %s</text>`+"\n", kiri, warnaTeks2, html.EscapeString(s.Nama), html.EscapeString(s.Catatan))

	// Legenda
	lx := float64(kiri)
	for _, seri := range []struct{ nama, warna string }{{"Iteratif (antrean)", warnaIteratif}, {"Rekursif (per level)", warnaRekursif}} {
		fmt.Fprintf(&b, `<line x1="%.1f" y1="74" x2="%.1f" y2="74" stroke="%s" stroke-width="2"/><circle cx="%.1f" cy="74" r="4" fill="%s"/>`, lx, lx+22, seri.warna, lx+11, seri.warna)
		fmt.Fprintf(&b, `<text x="%.1f" y="78" font-size="12" fill="%s">%s</text>`+"\n", lx+30, warnaTeks2, seri.nama)
		lx += 170
	}

	// Grid & sumbu
	for y := 0.0; y <= batasY+stepY/2; y += stepY {
		yy := py(y)
		fmt.Fprintf(&b, `<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="%s" stroke-width="1"/>`, kiri, yy, lebar-kanan, yy, warnaGrid)
		fmt.Fprintf(&b, `<text x="%d" y="%.1f" font-size="11" fill="%s" text-anchor="end">%s</text>`+"\n", kiri-8, yy+4, warnaTeks2, angkaRingkas(y))
	}
	for x := 0.0; x <= batasX+stepX/2; x += stepX {
		xx := px(x)
		fmt.Fprintf(&b, `<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="%s"/>`, xx, tinggi-bawah, xx, tinggi-bawah+5, warnaTeks2)
		fmt.Fprintf(&b, `<text x="%.1f" y="%d" font-size="11" fill="%s" text-anchor="middle">%s</text>`+"\n", xx, tinggi-bawah+19, warnaTeks2, angkaRingkas(x))
	}
	fmt.Fprintf(&b, `<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s"/>`+"\n", kiri, tinggi-bawah, lebar-kanan, tinggi-bawah, warnaTeks2)
	fmt.Fprintf(&b, `<text x="%.1f" y="%d" font-size="12" fill="%s" text-anchor="middle">Input size n</text>`+"\n", float64(kiri)+plotW/2, tinggi-18, warnaTeks2)
	fmt.Fprintf(&b, `<text transform="translate(22 %.1f) rotate(-90)" font-size="12" fill="%s" text-anchor="middle">Running time (µs)</text>`+"\n", float64(atas)+plotH/2, warnaTeks2)

	// Garis dan titik. Tooltip memakai <title> bawaan SVG.
	type titik struct{ x, y float64 }
	ujung := map[string]titik{}
	for _, seri := range []struct {
		nama, warna string
		ambil       func(HasilUkur) float64
	}{
		{"Iteratif", warnaIteratif, func(h HasilUkur) float64 { return mikrodetik(h.Iteratif) }},
		{"Rekursif", warnaRekursif, func(h HasilUkur) float64 { return mikrodetik(h.Rekursif) }},
	} {
		var poin []string
		for _, h := range hasil {
			poin = append(poin, fmt.Sprintf("%.1f,%.1f", px(float64(h.N)), py(seri.ambil(h))))
		}
		fmt.Fprintf(&b, `<polyline points="%s" fill="none" stroke="%s" stroke-width="2" stroke-linejoin="round"/>`+"\n", strings.Join(poin, " "), seri.warna)
		for _, h := range hasil {
			x, y := px(float64(h.N)), py(seri.ambil(h))
			fmt.Fprintf(&b, `<circle cx="%.1f" cy="%.1f" r="4" fill="%s" stroke="%s" stroke-width="2"><title>%s · n = %d (V=%d, E=%d): %s µs</title></circle>`+"\n",
				x, y, seri.warna, warnaPermukaan, seri.nama, h.N, h.V, h.E, angkaRingkas(seri.ambil(h)))
		}
		akhir := hasil[len(hasil)-1]
		ujung[seri.nama] = titik{px(float64(akhir.N)), py(seri.ambil(akhir))}
	}

	// Label langsung di ujung garis, didorong agar tidak bertumpuk.
	yi, yr := ujung["Iteratif"].y, ujung["Rekursif"].y
	if math.Abs(yi-yr) < 16 {
		tengah := (yi + yr) / 2
		if yi <= yr {
			yi, yr = tengah-8, tengah+8
		} else {
			yi, yr = tengah+8, tengah-8
		}
	}
	for _, l := range []struct {
		nama string
		y    float64
	}{{"Iteratif", yi}, {"Rekursif", yr}} {
		fmt.Fprintf(&b, `<text x="%.1f" y="%.1f" font-size="12" font-weight="600" fill="%s">%s</text>`+"\n", ujung[l.nama].x+10, l.y+4, warnaTeks, l.nama)
	}
	b.WriteString("</svg>\n")

	if err := os.MkdirAll(filepath.Dir(path), 0o755); err != nil {
		return err
	}
	return os.WriteFile(path, []byte(b.String()), 0o644)
}

#!/usr/bin/env python3
"""Membuat semua gambar laporan TUBES "Analisis Kompleksitas BFS Iteratif vs BFS Rekursif".

Jalankan dari folder TUBES:

    python laporan/buat_gambar.py

Setiap gambar disimpan dua kali di folder ``laporan/gambar``:

* ``<nama>.pdf`` -- vektor, dipakai LaTeX dengan ``width=\\linewidth``;
* ``<nama>.png`` -- pratinjau 170 dpi.

Semua gambar didesain pada ukuran cetak akhir (lebar 6,3 in = 16 cm), jadi
tidak boleh diskalakan lagi di LaTeX. Skrip hanya membaca berkas lokal hasil
program (``outputs/``, ``output/pdf/graf/``) dan memeriksa angka kunci
(V, E, q, jumlah baris, dst.) dengan ``assert`` supaya gambar selalu cocok
dengan data.
"""

from __future__ import annotations

import csv
import json
import math
from collections import Counter, defaultdict, deque
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Patch, Rectangle  # noqa: E402
from matplotlib.ticker import FixedLocator, FuncFormatter, LogLocator, NullFormatter  # noqa: E402

HERE = Path(__file__).resolve().parent / "gambar"  # dibuat otomatis, tidak disimpan di git
ROOT = HERE.parent.parent

# ----------------------------------------------------------------------------
# Gaya
# ----------------------------------------------------------------------------
LEBAR = 6.3  # in, lebar teks penuh (16 cm)

# Palet kategorikal (mode terang) -- urutan tetap.
BIRU, ORANYE, AQUA, KUNING = "#2a78d6", "#eb6834", "#1baf7a", "#eda100"
MAGENTA, HIJAU, UNGU, MERAH = "#e87ba4", "#008300", "#6250d6", "#e34948"
# Krom
INK, INK2, MUTED = "#0b0b0b", "#52514e", "#898781"
GARIS_GRID, GARIS_DASAR, ABU_MUDA = "#e1e0d9", "#c3c2b7", "#f0efec"
# Level BFS (kategori berurutan -> satu hue biru, gelap ke terang)
LEVEL = ["#0d366b", "#256abf", "#3987e5", "#6da7ec"]
TEKS_LEVEL = ["white", "white", "white", INK]

ALG = {
    "iteratif": dict(color=BIRU, marker="o", ls="-", label="BFS iteratif"),
    "rekursif": dict(color=ORANYE, marker="s", ls=(0, (4.5, 1.8)), label="BFS rekursif"),
}
SKEN = {
    "data": dict(color=AQUA, marker="o", label="data asli", judul="(a) Data asli"),
    "bintang": dict(color=UNGU, marker="^", label="graf bintang", judul="(b) Graf bintang"),
    "rantai": dict(color=MERAH, marker="s", label="graf rantai", judul="(c) Graf rantai"),
}
URUT_SKEN = ("data", "bintang", "rantai")

NAMA_KOTA = {
    "JAP": "Jaipur", "CHEN": "Chennai", "COIMB": "Coimbatore", "PUNE": "Pune",
    "BANG": "Bengaluru", "SUR": "Surat", "INDO": "Indore", "HYD": "Hyderabad",
    "MYS": "Mysuru", "MUM": "Mumbai", "RANCHI": "Ranchi", "VAD": "Vadodara",
    "KOL": "Kolkata", "KOC": "Kochi", "KNP": "Kanpur", "LUDH": "Ludhiana",
    "AURG": "Aurangabad", "GOA": "Goa", "BHP": "Bhopal", "ALH": "Allahabad",
    "DEH": "Dehradun", "AGR": "Agra",
}

plt.rcParams.update({
    "font.family": ["Segoe UI", "DejaVu Sans"],
    "font.size": 9,
    "axes.titlesize": 9, "axes.titleweight": "bold", "axes.titlecolor": INK,
    "axes.titlelocation": "left", "axes.titlepad": 5,
    "axes.labelsize": 8.5, "axes.labelcolor": INK2,
    "xtick.labelsize": 8, "ytick.labelsize": 8,
    "xtick.color": GARIS_DASAR, "ytick.color": GARIS_DASAR,
    "xtick.labelcolor": INK2, "ytick.labelcolor": INK2,
    "xtick.major.size": 3, "ytick.major.size": 3, "xtick.minor.size": 1.6, "ytick.minor.size": 1.6,
    "legend.fontsize": 8, "legend.frameon": False, "legend.handlelength": 2.4,
    "legend.borderaxespad": 0.2, "legend.columnspacing": 1.4,
    "axes.prop_cycle": plt.cycler(color=[BIRU, ORANYE, AQUA, KUNING, MAGENTA, HIJAU, UNGU, MERAH]),
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": GARIS_DASAR, "axes.linewidth": 0.8,
    "axes.grid": True, "axes.grid.axis": "y", "axes.axisbelow": True,
    "grid.color": GARIS_GRID, "grid.linewidth": 0.6, "grid.linestyle": "-",
    "lines.linewidth": 1.5, "lines.markersize": 4.6,
    "lines.solid_joinstyle": "round", "lines.solid_capstyle": "round",
    "lines.dash_joinstyle": "round", "lines.dash_capstyle": "round",
    "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white",
    "text.color": INK,
    "pdf.fonttype": 42, "ps.fonttype": 42,
    "mathtext.fontset": "custom", "mathtext.rm": "Segoe UI",
    "mathtext.it": "Segoe UI:italic", "mathtext.bf": "Segoe UI:bold",
    "mathtext.fallback": "stixsans",
    "hatch.color": "white", "hatch.linewidth": 0.8,
})

DIBUAT: list[str] = []


# ----------------------------------------------------------------------------
# Utilitas umum
# ----------------------------------------------------------------------------
def koma(x: float, d: int = 1) -> str:
    """Format angka dengan koma desimal (gaya Indonesia), tanpa pemisah ribuan."""
    return f"{x:.{d}f}".replace(".", ",")


def _fmt_tick(x, pos=None):
    if x == 0:
        return "0"
    if abs(x - round(x)) < 1e-9 * max(1.0, abs(x)):
        return str(int(round(x)))
    return f"{x:.6g}".replace(".", ",")


FMT = FuncFormatter(_fmt_tick)


def log_sumbu(ax, sumbu: str = "x", xmaks: float | None = None) -> None:
    """Sumbu log basis 10 dengan label angka biasa (1, 10, 100, ...).

    ``xmaks`` membatasi tick mayor sumbu x (mis. 10000) supaya ruang kanan
    yang dipakai label ujung tidak diberi tick kosong.
    """
    if "x" in sumbu:
        ax.set_xscale("log")
        if xmaks is None:
            ax.xaxis.set_major_locator(LogLocator(base=10, numticks=12))
        else:
            ax.xaxis.set_major_locator(FixedLocator([10 ** k for k in range(0, int(math.log10(xmaks)) + 1)]))
        ax.xaxis.set_major_formatter(FMT)
        ax.xaxis.set_minor_formatter(NullFormatter())
    if "y" in sumbu:
        ax.set_yscale("log")
        ax.yaxis.set_major_locator(LogLocator(base=10, numticks=12))
        ax.yaxis.set_major_formatter(FMT)
        ax.yaxis.set_minor_formatter(NullFormatter())


def arsir_barh(ax, y, w, left, height):
    """Arsiran putih di atas batang (hatch mengikuti warna tepi; tepi diberi lebar 0)."""
    ax.barh(y, w, left=left, height=height, color="none", edgecolor="white", linewidth=0, hatch="////")


def arsir_bar(ax, x, h, bottom, width):
    ax.bar(x, h, bottom=bottom, width=width, color="none", edgecolor="white", linewidth=0, hatch="////")


def lebar_teks(ax, teks: str, fs: float, bobot: str = "normal") -> float:
    """Lebar teks dalam satuan data (inci) untuk kanvas diagram."""
    fig = ax.figure
    t = ax.text(0, 0, teks, fontsize=fs, fontweight=bobot)
    bb = t.get_window_extent(renderer=fig.canvas.get_renderer())
    t.remove()
    return bb.width / fig.dpi


def legenda_diagram(ax, x, y, item, fs=6.8, sela=0.28):
    """Legenda satu baris untuk kanvas diagram. item: (fc, ec, hatch, teks)."""
    for fc, ec, hatch, teks in item:
        ax.add_patch(Rectangle((x, y - 0.065), 0.2, 0.13, fc=fc, ec=ec, lw=0.6 if ec != "none" else 0))
        if hatch:
            ax.add_patch(Rectangle((x, y - 0.065), 0.2, 0.13, fc="none", ec="white", lw=0, hatch=hatch))
        ax.text(x + 0.26, y, teks, ha="left", va="center", fontsize=fs, color=INK2)
        x += 0.26 + lebar_teks(ax, teks, fs) + sela
    return x


def simpan(fig, nama: str) -> None:
    fig.savefig(HERE / f"{nama}.pdf", dpi=300)
    fig.savefig(HERE / f"{nama}.png", dpi=170)
    plt.close(fig)
    DIBUAT.append(nama)
    print(f"  ok  {nama}")


def label_ujung(ax, item, dx=5.0, jarak_min=9.0, fs=7.5, warna=INK):
    """Label di kanan titik ujung; digeser vertikal (dalam point) supaya tidak bertumpuk."""
    fig = ax.figure
    fig.canvas.draw()
    skala = fig.dpi / 72.0
    ys = [ax.transData.transform((it["x"], it["y"]))[1] / skala for it in item]
    urut = sorted(range(len(item)), key=lambda i: ys[i])
    pos = [ys[i] for i in urut]
    for k in range(1, len(pos)):
        if pos[k] - pos[k - 1] < jarak_min:
            pos[k] = pos[k - 1] + jarak_min
    geser = (sum(ys[i] for i in urut) - sum(pos)) / len(pos)
    pos = [p + geser for p in pos]
    for k, i in enumerate(urut):
        it = item[i]
        ax.annotate(it["teks"], xy=(it["x"], it["y"]), xytext=(dx, pos[k] - ys[i]),
                    textcoords="offset points", ha="left", va="center", fontsize=fs,
                    color=warna, annotation_clip=False,
                    fontweight=it.get("bobot", "normal"))


def kanvas(w: float, h: float):
    """Gambar diagram dengan sistem koordinat dalam inci."""
    fig = plt.figure(figsize=(w, h))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.set_aspect("equal")
    ax.axis("off")
    return fig, ax


def panah(ax, p0, p1, warna=INK2, lw=0.9, gaya="-|>", ms=8, z=2):
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle=gaya, mutation_scale=ms, lw=lw,
                                 color=warna, shrinkA=0, shrinkB=0, zorder=z,
                                 capstyle="round", joinstyle="round"))


def garis(ax, pts, warna=INK2, lw=0.9, ls="-", z=2):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=warna, lw=lw, ls=ls, zorder=z, solid_capstyle="round",
            solid_joinstyle="round", dash_capstyle="round")


def simpul(ax, x, y, teks, jenis, fc, tc=INK, ec="none", r=0.13, fs=7.0, lw=0.9, z=4):
    """jenis 'R' = restoran (kotak), 'D' = titik tujuan (lingkaran)."""
    if jenis == "R":
        s = 2 * r * 0.95
        ax.add_patch(FancyBboxPatch((x - s / 2, y - s / 2), s, s,
                                    boxstyle="round,pad=0,rounding_size=0.025",
                                    fc=fc, ec=ec, lw=lw, zorder=z))
    else:
        ax.add_patch(Circle((x, y), r, fc=fc, ec=ec, lw=lw, zorder=z))
    if teks:
        ax.text(x, y, teks, ha="center", va="center", fontsize=fs, color=tc,
                fontweight="bold", zorder=z + 1)


def kotak_teks(ax, x, y, w, h, judul, detail="", fc="white", ec=INK2, tj=INK, td=INK2,
               fj=8.0, fd=7.0, lw=0.9, z=3):
    """Kotak bersudut bulat dengan judul tebal dan detail; blok teks dipusatkan."""
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h,
                                boxstyle="round,pad=0,rounding_size=0.06",
                                fc=fc, ec=ec, lw=lw, zorder=z))
    nj = judul.count("\n") + 1
    nd = detail.count("\n") + 1 if detail else 0
    tj_h = nj * fj * 1.22 / 72
    td_h = nd * fd * 1.22 / 72
    sela = 0.045 if detail else 0
    atas = y + (tj_h + sela + td_h) / 2
    ax.text(x, atas, judul, ha="center", va="top", fontsize=fj, fontweight="bold",
            color=tj, linespacing=1.1, zorder=z + 1)
    if detail:
        ax.text(x, atas - tj_h - sela, detail, ha="center", va="top", fontsize=fd,
                color=td, linespacing=1.2, zorder=z + 1)
    return dict(x=x, y=y, w=w, h=h)


# ----------------------------------------------------------------------------
# Data
# ----------------------------------------------------------------------------
def baca_csv(rel: str):
    with (ROOT / rel).open(newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def _ringkas_ukur(rows):
    return {
        "n": np.array([int(r["n"]) for r in rows]),
        "V": np.array([int(r["V"]) for r in rows]),
        "E": np.array([int(r["E"]) for r in rows]),
        "K": np.array([int(r["kedalaman_rekursi"]) for r in rows]),
        "iteratif": np.array([float(r["iteratif_us"]) for r in rows]),
        "rekursif": np.array([float(r["rekursif_us"]) for r in rows]),
    }


def muat_go():
    hasil = {}
    for sk in URUT_SKEN:
        rows = baca_csv(f"outputs/go/running_time_{sk}.csv")
        d = _ringkas_ukur(rows)
        d["sama"] = [r["hasil_sama"] == "true" for r in rows]
        hasil[sk] = d
    return hasil


def muat_python():
    rows = baca_csv("outputs/running_time_python.csv")
    return {sk: _ringkas_ukur([r for r in rows if r["skenario"] == sk]) for sk in URUT_SKEN}


def komponen_dari(adj, s):
    lihat = {s}
    antre = deque([s])
    urutan = [s]
    while antre:
        u = antre.popleft()
        for w in adj[u]:
            if w not in lihat:
                lihat.add(w)
                antre.append(w)
                urutan.append(w)
    return urutan


def muat_graf():
    adj = defaultdict(list)
    bobot = {}
    for r in baca_csv("outputs/graph_edges.csv"):
        a, b = "R:" + r["restaurant_id"], r["delivery_vertex"]
        adj[a].append(b)
        adj[b].append(a)
        bobot[(a, b)] = int(r["observed_orders"])
    lihat, komps = set(), []
    for v in adj:
        if v not in lihat:
            k = komponen_dari(adj, v)
            lihat.update(k)
            komps.append(k)
    V, E, q = len(adj), len(bobot), len(komps)
    assert (V, E, q) == (3824, 3439, 388), (V, E, q)
    return adj, bobot, komps


def urut_label(v: str):
    return (v[0], int(v[1:]))


def muat_agrres07(adj, bobot):
    """Komponen AGRRES07-AGRRES08 dengan label gambar R07, R08, D1..D8."""
    lab, lev = {}, {}
    for r in baca_csv("output/pdf/graf/label_simpul_agrres07.csv"):
        lab[r["simpul_asli"]] = r["label_gambar"]
        lev[r["label_gambar"]] = int(r["level_bfs"])
    komp = komponen_dari(adj, "R:AGRRES07")
    assert set(komp) == set(lab), "label AGRRES07 tidak cocok dengan graf"
    adj_l = {lab[v]: sorted((lab[w] for w in adj[v]), key=urut_label) for v in komp}
    bobot_l = {(lab[a], lab[b]): w for (a, b), w in bobot.items() if a in lab}
    jarak = {"R07": 0}
    antre = deque(["R07"])
    while antre:
        u = antre.popleft()
        for w in adj_l[u]:
            if w not in jarak:
                jarak[w] = jarak[u] + 1
                antre.append(w)
    assert jarak == lev, (jarak, lev)
    assert len(adj_l) == 10 and len(bobot_l) == 10
    reach = baca_csv("outputs/reachable_deliveries.csv")
    hops = {lab[r["delivery_vertex"]]: int(r["bfs_hops"]) for r in reach}
    assert hops == {k: v for k, v in jarak.items() if k.startswith("D")}
    return adj_l, bobot_l, jarak, lab


def jejak_iteratif(adj_l, s="R07"):
    jarak, induk = {s: 0}, {}
    Q, kepala, langkah = [s], 0, []
    while kepala < len(Q):
        u = Q[kepala]
        kepala += 1
        baru = []
        for v in adj_l[u]:
            if v not in jarak:
                jarak[v] = jarak[u] + 1
                induk[v] = u
                Q.append(v)
                baru.append(v)
        langkah.append(dict(u=u, idx=kepala - 1, banding=len(adj_l[u]), baru=baru, Q=list(Q)))
    return langkah, induk


def jejak_rekursif(adj_l, s="R07"):
    jarak = {s: 0}
    U, mulai, frame = [s], 0, []
    while True:
        akhir = len(U)
        if mulai == akhir:
            frame.append(dict(mulai=mulai, akhir=akhir, F=[], baru=[], d=0, U=list(U), basis=True))
            break
        baru, d = [], 0
        for i in range(mulai, akhir):
            u = U[i]
            for v in adj_l[u]:
                d += 1
                if v not in jarak:
                    jarak[v] = jarak[u] + 1
                    U.append(v)
                    baru.append(v)
        frame.append(dict(mulai=mulai, akhir=akhir, F=U[mulai:akhir], baru=baru, d=d,
                          U=list(U), basis=False))
        mulai = akhir
    return frame


def kemiringan(x, y):
    b, a = np.polyfit(np.log10(x), np.log10(y), 1)
    return b, a


# ----------------------------------------------------------------------------
# 1. Alur penelitian
# ----------------------------------------------------------------------------
def gambar_alur_penelitian(go):
    kasus_sama = sum(sum(d["sama"]) for d in go.values())
    kasus = sum(len(d["sama"]) for d in go.values())
    assert kasus_sama == kasus == 39
    W, H = LEBAR, 3.3
    fig, ax = kanvas(W, H)
    bw, bh = 1.40, 0.74
    cx = [0.77, 2.37, 3.95, 5.53]
    ry = [2.86, 1.70, 0.48]

    b1 = kotak_teks(ax, cx[0], ry[0], bw, bh, "Dataset", "Food Delivery Time\n10000 baris pesanan")
    b2 = kotak_teks(ax, cx[1], ry[0], bw, bh, "Pembersihan data", "9199 baris dipakai\n801 baris dikeluarkan")
    b3 = kotak_teks(ax, cx[2], ry[0], bw, bh, "Pembentukan graf", "V = 3824, E = 3439\nq = 388 komponen")
    b4 = kotak_teks(ax, cx[3], ry[0], bw, bh, "BFS iteratif &\nBFS rekursif",
                    "antrean eksplisit vs\nsatu panggilan per level")
    b5 = kotak_teks(ax, cx[3], ry[1], bw, bh, "Uji kebenaran",
                    f"jarak kedua BFS identik\n({kasus_sama} dari {kasus} kasus)")
    b6 = kotak_teks(ax, cx[2], ry[1], bw, bh, "Pengukuran\nrunning time",
                    "3 skenario × 13 ukuran n\nGo dan Python")
    w7 = cx[1] - cx[0] + bw
    b7 = kotak_teks(ax, (cx[0] + cx[1]) / 2, ry[1], w7, bh, "Analisis kompleksitas teoretis",
                    "operasi dasar, notasi asimtotik, kasus terbaik/terburuk/rata-rata;\n"
                    "relasi rekurens: substitusi, homogen, non-homogen,\nperubahan peubah")
    w8 = 2.0
    x8 = (cx[1] + cx[2]) / 2
    b8 = kotak_teks(ax, x8, ry[2], w8, bh, "Perbandingan teori vs empiris",
                    "kemiringan log–log, waktu per (V + E),\nrasio rekursif / iteratif")
    b9 = kotak_teks(ax, cx[3], ry[2], bw, bh, "Kesimpulan", "keduanya Θ(V + E);\niteratif lebih aman",
                    fc=LEVEL[0], ec=LEVEL[0], tj="white", td="white")

    def kanan(b):
        return b["x"] + b["w"] / 2

    def kiri(b):
        return b["x"] - b["w"] / 2

    def atas(b):
        return b["y"] + b["h"] / 2

    def bawah(b):
        return b["y"] - b["h"] / 2

    for a, b in ((b1, b2), (b2, b3), (b3, b4)):
        panah(ax, (kanan(a), a["y"]), (kiri(b), b["y"]))
    # BFS -> uji kebenaran (jalur empiris)
    xe = b4["x"] + 0.32
    panah(ax, (xe, bawah(b4)), (xe, atas(b5)))
    panah(ax, (kiri(b5), b5["y"]), (kanan(b6), b6["y"]))
    # BFS -> analisis teoretis (siku)
    xt = b4["x"] - 0.32
    ym = (bawah(b4) + atas(b5)) / 2
    garis(ax, [(xt, bawah(b4)), (xt, ym), (b7["x"] + 0.45, ym)])
    panah(ax, (b7["x"] + 0.45, ym), (b7["x"] + 0.45, atas(b7)))
    ax.text((xt + b7["x"] + 0.45) / 2, ym + 0.035, "pseudocode dianalisis secara matematis",
            ha="center", va="bottom", fontsize=6.5, color=MUTED, style="italic")
    # ke perbandingan
    x68 = 3.62
    panah(ax, (x68, bawah(b6)), (x68, atas(b8)))
    x78 = 2.55
    panah(ax, (x78, bawah(b7)), (x78, atas(b8)), gaya="<|-|>")
    panah(ax, (kanan(b8), b8["y"]), (kiri(b9), b9["y"]))
    # label jalur
    yl = (bawah(b7) + atas(b8)) / 2
    ax.text(0.08, yl, "jalur teoretis", ha="left", va="center", fontsize=7, color=MUTED, style="italic")
    ax.text(W - 0.08, yl, "jalur empiris", ha="right", va="center", fontsize=7, color=MUTED,
            style="italic")
    simpan(fig, "alur_penelitian")


# ----------------------------------------------------------------------------
# 2. Pembersihan data
# ----------------------------------------------------------------------------
def gambar_pembersihan_data():
    lap = json.loads((ROOT / "outputs/cleaning_report.json").read_text(encoding="utf-8"))
    total, pakai, keluar = lap["input_rows"], lap["retained_rows"], lap["excluded_rows"]
    assert (total, pakai, keluar) == (10000, 9199, 801)
    assert lap["exclusion_reasons"] == {"invalid_delivery_coordinate": 801}
    st = lap["coordinate_statuses"]

    fig = plt.figure(figsize=(LEBAR, 3.15), layout="constrained")
    gs = fig.add_gridspec(2, 1, height_ratios=[1.0, 2.15])
    axa, axb = fig.add_subplot(gs[0]), fig.add_subplot(gs[1])

    # (a) baris input -> dipakai + dikeluarkan
    axa.barh(0, pakai, height=0.62, color=AQUA, edgecolor="none")
    axa.barh(0, keluar, left=pakai, height=0.62, color=GARIS_DASAR, edgecolor="none")
    arsir_barh(axa, 0, keluar, pakai, 0.62)
    axa.set_xlim(0, 13000)
    axa.set_ylim(-0.75, 1.15)
    axa.set_yticks([])
    axa.grid(axis="x")
    axa.grid(axis="y", visible=False)
    axa.spines["left"].set_visible(False)
    axa.spines["bottom"].set_bounds(0, total)
    axa.set_xticks(range(0, 10001, 2000))
    axa.xaxis.set_major_formatter(FMT)
    axa.text(pakai / 2, 0, f"{pakai} baris dipakai ({koma(100 * pakai / total)}%)", ha="center",
             va="center", color="white", fontweight="bold", fontsize=8)
    axa.text(total + 150, 0.0, f"{keluar} baris dikeluarkan ({koma(100 * keluar / total)}%):\n"
             "koordinat restoran 0,0 dan\nkoordinat tujuan tidak valid", ha="left", va="center",
             fontsize=7, color=INK2, linespacing=1.15)
    axa.set_title(f"(a) {total} baris input")

    # (b) status koordinat per kolom
    kolom = [("restaurant_lat", "Lintang restoran"), ("restaurant_lon", "Bujur restoran"),
             ("delivery_lat", "Lintang tujuan"), ("delivery_lon", "Bujur tujuan")]
    kategori = [
        ("asli (tanpa perubahan)", ("original",), INK2, None),
        ("koreksi titik desimal", ("decimal_corrected",), AQUA, None),
        ("koreksi tanda + desimal", ("sign_and_decimal_corrected",), KUNING, None),
        ("kosong (0,0) / tidak valid", ("missing_zero", "invalid"), GARIS_DASAR, "////"),
    ]
    for i, (k, _) in enumerate(kolom):
        y = len(kolom) - 1 - i
        kiri = 0
        nilai = {}
        for nama, kunci, warna, hatch in kategori:
            v = sum(st.get(f"{k}:{kk}", 0) for kk in kunci)
            nilai[nama] = v
            if v:
                axb.barh(y, v, left=kiri, height=0.62, color=warna, edgecolor="none")
                if hatch:
                    arsir_barh(axb, y, v, kiri, 0.62)
            kiri += v
        assert kiri == total, (k, kiri)
        asli = nilai["asli (tanpa perubahan)"]
        dec = nilai["koreksi titik desimal"]
        tanda = nilai["koreksi tanda + desimal"]
        kosong = nilai["kosong (0,0) / tidak valid"]
        axb.text(asli + dec / 2, y, f"{dec} ({koma(100 * dec / total)}%)", ha="center", va="center",
                 color="white", fontweight="bold", fontsize=7.5)
        kecil = f"asli {asli}" + (f" · tanda {tanda}" if tanda else "") + f"\ntidak valid {kosong}"
        axb.text(total + 150, y, kecil, ha="left", va="center", fontsize=7, color=INK2,
                 linespacing=1.15)
    axb.set_xlim(0, 13000)
    axb.spines["bottom"].set_bounds(0, total)
    axb.set_xticks(range(0, 10001, 2000))
    axb.xaxis.set_major_formatter(FMT)
    axb.set_yticks(range(len(kolom)))
    axb.set_yticklabels([n for _, n in kolom][::-1])
    axb.tick_params(axis="y", length=0)
    axb.grid(axis="x")
    axb.grid(axis="y", visible=False)
    axb.set_xlabel("banyak baris")
    axb.set_title("(b) Status koordinat setelah rekonstruksi", pad=16)
    tangan = [Patch(facecolor=w, edgecolor="white" if h else "none", linewidth=0, hatch=h, label=n)
              for n, _, w, h in kategori]
    axb.legend(handles=tangan, loc="lower left", bbox_to_anchor=(0, 1.0), ncol=4, fontsize=7.2,
               handlelength=1.4, columnspacing=1.1)
    simpan(fig, "pembersihan_data")


# ----------------------------------------------------------------------------
# 3. Sebaran data
# ----------------------------------------------------------------------------
def gambar_sebaran_data(lab):
    rows = baca_csv("outputs/cleaned_deliveries.csv")
    assert len(rows) == 9199
    per_kota = Counter(r["city"] for r in rows)
    assert len(per_kota) == 22 and set(per_kota) == set(NAMA_KOTA)

    fig = plt.figure(figsize=(LEBAR, 3.75), layout="constrained")
    gs = fig.add_gridspec(1, 2, width_ratios=[1.0, 1.08])
    axa, axb = fig.add_subplot(gs[0]), fig.add_subplot(gs[1])

    urut = sorted(per_kota.items(), key=lambda kv: (kv[1], kv[0]))
    y = np.arange(len(urut))
    axa.barh(y, [v for _, v in urut], color=AQUA, height=0.66)
    axa.set_yticks(y)
    axa.set_yticklabels([f"{k} · {NAMA_KOTA[k]}" for k, _ in urut], fontsize=7.2)
    for yi, (_, v) in zip(y, urut):
        axa.text(v + 12, yi, str(v), va="center", ha="left", fontsize=6.8, color=INK2)
    axa.set_xlim(0, 900)
    axa.set_ylim(-0.7, len(urut) - 0.3)
    axa.set_xticks([0, 200, 400, 600, 800])
    axa.grid(axis="x")
    axa.grid(axis="y", visible=False)
    axa.tick_params(axis="y", length=0)
    axa.set_xlabel("banyak baris pesanan")
    axa.set_title("(a) Baris pesanan per kota")

    lat = np.array([float(r["delivery_lat"]) for r in rows])
    lon = np.array([float(r["delivery_lon"]) for r in rows])
    resto = {}
    for r in rows:
        if r["restaurant_lat"] and r["restaurant_lon"]:
            resto.setdefault(r["restaurant_id"], (float(r["restaurant_lon"]), float(r["restaurant_lat"])))
    rx, ry_ = zip(*resto.values())
    axb.scatter(rx, ry_, s=3, marker="s", color=INK2, linewidths=0, zorder=2, rasterized=True)
    axb.scatter(lon, lat, s=3.2, color=AQUA, alpha=0.7, linewidths=0, rasterized=True, zorder=3)
    # label kota pada median titik tujuan
    pusat = {}
    for k in per_kota:
        sel = [(float(r["delivery_lon"]), float(r["delivery_lat"])) for r in rows if r["city"] == k]
        pusat[k] = (float(np.median([p[0] for p in sel])), float(np.median([p[1] for p in sel])))
    geser = {  # (dx, dy, ha) dalam derajat
        "JAP": (-0.55, 0, "right"), "AGR": (0, 0.75, "center"), "DEH": (0.5, 0, "left"),
        "LUDH": (-0.5, 0, "right"), "KNP": (0.5, 0, "left"), "ALH": (0.5, -0.1, "left"),
        "RANCHI": (0, 0.75, "center"), "KOL": (-0.2, -0.95, "center"), "BHP": (0.5, 0.25, "left"),
        "INDO": (0, -0.95, "center"), "VAD": (-0.5, 0.3, "right"), "SUR": (-0.5, 0, "right"),
        "MUM": (-0.5, 0.1, "right"), "PUNE": (0.5, -0.3, "left"), "AURG": (0.5, 0.15, "left"),
        "HYD": (0.5, 0, "left"), "GOA": (-0.5, 0, "right"), "CHEN": (0.1, 0.8, "center"),
        "BANG": (-0.1, 0.8, "right"), "MYS": (-0.5, 0.0, "right"), "COIMB": (0.5, -0.1, "left"),
        "KOC": (-0.5, -0.2, "right"),
    }
    for k, (x0, y0) in pusat.items():
        dx, dy, ha = geser[k]
        axb.text(x0 + dx, y0 + dy, k, ha=ha, va="center", fontsize=6.5, color=INK2, zorder=4)
    axb.set_xlim(68.6, 90.2)
    axb.set_ylim(8.4, 32.4)
    axb.set_aspect(1 / math.cos(math.radians(21)))
    axb.set_xticks([70, 75, 80, 85, 90])
    axb.set_yticks([10, 15, 20, 25, 30])
    axb.grid(axis="both")
    axb.set_xlabel("bujur (°BT)")
    axb.set_ylabel("lintang (°LU)")
    axb.set_title("(b) Lokasi titik tujuan dan restoran")
    tangan = [Line2D([], [], ls="none", marker="o", ms=3.5, color=AQUA, label="titik tujuan"),
              Line2D([], [], ls="none", marker="s", ms=3.5, color=INK2, label="restoran")]
    axb.legend(handles=tangan, loc="upper right", fontsize=7, handletextpad=0.3)

    # inset: zoom Agra dan komponen AGRRES07-AGRRES08
    agr = [r for r in rows if r["city"] == "AGR"]
    ins = axb.inset_axes([0.665, 0.03, 0.325, 0.33])
    kunci302 = set(lab)
    lo = [float(r["delivery_lon"]) for r in agr]
    la = [float(r["delivery_lat"]) for r in agr]
    ins.scatter(lo, la, s=7, color=AQUA, linewidths=0, zorder=2)
    sel = [(float(r["delivery_lon"]), float(r["delivery_lat"])) for r in agr
           if f"D:AGR:{r['delivery_lat']},{r['delivery_lon']}" in kunci302]
    ins.scatter([p[0] for p in sel], [p[1] for p in sel], s=16, color=KUNING, edgecolors=INK,
                linewidths=0.5, zorder=3)
    rs = {r["restaurant_id"]: (float(r["restaurant_lon"]), float(r["restaurant_lat"])) for r in agr}
    ins.scatter([p[0] for p in rs.values()], [p[1] for p in rs.values()], s=10, marker="s",
                color=INK2, linewidths=0, zorder=4)
    ins.set_xticks([])
    ins.set_yticks([])
    ins.grid(False)
    for s in ins.spines.values():
        s.set_visible(True)
        s.set_color(INK2)
        s.set_linewidth(0.7)
    ins.set_title("Perbesaran Agra (AGR)\nkuning: AGRRES07–AGRRES08", fontsize=6.2, pad=2, color=INK2,
                  loc="left", fontweight="normal", linespacing=1.1)
    # kotak penanda wilayah Agra pada peta utama
    x_a, y_a = pusat["AGR"]
    axb.add_patch(Rectangle((x_a - 0.45, y_a - 0.45), 0.9, 0.9, fc="none", ec=INK2, lw=0.7, zorder=5))
    simpan(fig, "sebaran_data")


# ----------------------------------------------------------------------------
# 4. Model graf dari baris pesanan
# ----------------------------------------------------------------------------
def gambar_model_graf(lab, bobot_l):
    rows = [r for r in baca_csv("outputs/cleaned_deliveries.csv")
            if r["restaurant_id"] in ("AGRRES07", "AGRRES08")]
    data = []
    for r in rows:
        kunci = f"D:{r['city']}:{r['delivery_lat']},{r['delivery_lon']}"
        assert kunci in lab, kunci
        rl = "R07" if r["restaurant_id"] == "AGRRES07" else "R08"
        data.append(dict(baris=int(r["csv_row"]), resto=r["restaurant_id"], rl=rl, d=lab[kunci],
                         lat=float(r["delivery_lat"]), lon=float(r["delivery_lon"])))
    data.sort(key=lambda t: (t["rl"], urut_label(t["d"]), t["baris"]))
    assert len(data) == 17
    hit = Counter((t["rl"], t["d"]) for t in data)
    assert {k: v for k, v in hit.items()} == {(a, b): w for (a, b), w in bobot_l.items()}

    W, H = LEBAR, 3.62
    fig, ax = kanvas(W, H)
    rh = 0.162
    y0 = H - 0.62  # baris pertama
    kol = dict(baris=0.12, resto=0.62, titik=1.42, sisi=2.62)
    ax.text(0.06, H - 0.14, "Baris pesanan setelah pembersihan (17 baris)", ha="left", va="center",
            fontsize=8, fontweight="bold")
    hy = y0 + rh * 0.95
    for k, teks in (("baris", "baris CSV"), ("resto", "restoran"), ("titik", "titik tujuan (lintang; bujur)"),
                    ("sisi", "sisi")):
        ax.text(kol[k], hy, teks, ha="left", va="center", fontsize=7, color=MUTED)
    ax.plot([0.06, 3.05], [hy - rh * 0.5, hy - rh * 0.5], color=GARIS_DASAR, lw=0.7)
    grup = []
    for i, t in enumerate(data):
        kunci = (t["rl"], t["d"])
        if not grup or grup[-1]["kunci"] != kunci:
            grup.append(dict(kunci=kunci, awal=i, akhir=i))
        else:
            grup[-1]["akhir"] = i
    for g_i, g in enumerate(grup):
        ya = y0 - g["awal"] * rh + rh / 2
        yb = y0 - g["akhir"] * rh - rh / 2
        if g_i % 2 == 0:
            ax.add_patch(Rectangle((0.06, yb), 2.99, ya - yb, fc=ABU_MUDA, ec="none", zorder=1))
        n = g["akhir"] - g["awal"] + 1
        if n > 1:
            xb = 3.12
            ax.plot([xb - 0.04, xb, xb, xb - 0.04], [ya - 0.02, ya - 0.02, yb + 0.02, yb + 0.02],
                    color=INK2, lw=0.8, solid_capstyle="butt")
            ax.text(xb + 0.04, (ya + yb) / 2, f"{n} pesanan\n→ 1 sisi", ha="left", va="center",
                    fontsize=6.2, color=INK2, linespacing=1.05)
    for i, t in enumerate(data):
        y = y0 - i * rh
        bersama = t["d"] in ("D2", "D3")
        ax.text(kol["baris"], y, str(t["baris"]), ha="left", va="center", fontsize=7.2, color=INK2)
        ax.text(kol["resto"], y, t["resto"], ha="left", va="center", fontsize=7.2)
        ax.text(kol["titik"], y, f"{koma(t['lat'], 4)}; {koma(t['lon'], 4)}", ha="left", va="center",
                fontsize=7.2)
        ax.text(kol["sisi"], y, f"{t['rl']}–{t['d']}", ha="left", va="center", fontsize=7.2,
                fontweight="bold" if bersama else "normal")

    # graf bipartit
    xr7, xd, xr8 = 4.12, 5.12, 6.06
    ys = {f"D{i}": 2.98 - (i - 1) * 0.345 for i in range(1, 9)}
    pos = {d: (xd, y) for d, y in ys.items()}
    tetangga = defaultdict(list)
    for (a, b) in bobot_l:
        tetangga[a].append(b)
    pos["R07"] = (xr7, float(np.mean([ys[d] for d in tetangga["R07"]])))
    pos["R08"] = (xr8, float(np.mean([ys[d] for d in tetangga["R08"]])))
    ax.text((xr7 + xr8) / 2, H - 0.14, "Graf yang terbentuk: 10 simpul, 10 sisi", ha="center",
            va="center", fontsize=8, fontweight="bold")
    ax.text((xr7 + xr8) / 2, H - 0.32, "×k = banyak pesanan pada sisi (tebal garis ∝ k)", ha="center",
            va="center", fontsize=6.6, color=MUTED)
    for (a, b), w in bobot_l.items():
        pa, pb = pos[a], pos[b]
        garis(ax, [pa, pb], warna=MUTED, lw=1.0 + 0.45 * (w - 1), z=2)
        t = 0.30
        xm, ym = pb[0] + (pa[0] - pb[0]) * t, pb[1] + (pa[1] - pb[1]) * t
        ax.text(xm, ym, f"×{w}", ha="center", va="center", fontsize=6.2, color=INK2, zorder=3,
                bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none"))
    for v, (x, y) in pos.items():
        if v.startswith("R"):
            simpul(ax, x, y, v, "R", fc=INK2, tc="white", r=0.15, fs=6.8)
        else:
            bersama = v in ("D2", "D3")
            simpul(ax, x, y, v, "D", fc=KUNING if bersama else "white", tc=INK, ec=INK2, r=0.125,
                   fs=6.6, lw=0.8)
    panah(ax, (3.62, 1.55), (3.86, 1.55), ms=9)
    ax.text(3.74, 1.70, "pasangan\nunik", ha="center", va="bottom", fontsize=6.3, color=MUTED,
            linespacing=1.05)
    # legenda
    ly = 0.16
    simpul(ax, 3.72, ly, "", "R", fc=INK2, r=0.07)
    ax.text(3.83, ly, "restoran", ha="left", va="center", fontsize=6.8, color=INK2)
    simpul(ax, 4.45, ly, "", "D", fc="white", ec=INK2, r=0.065, lw=0.7)
    ax.text(4.55, ly, "titik tujuan", ha="left", va="center", fontsize=6.8, color=INK2)
    simpul(ax, 5.28, ly, "", "D", fc=KUNING, ec=INK2, r=0.065, lw=0.7)
    ax.text(5.38, ly, "titik bersama", ha="left", va="center", fontsize=6.8, color=INK2)
    simpan(fig, "model_graf")


# ----------------------------------------------------------------------------
# 5. Level BFS dari AGRRES07
# ----------------------------------------------------------------------------
def gambar_bfs_level(adj_l, bobot_l, jarak):
    _, induk = jejak_iteratif(adj_l)
    level = [[v for v in sorted(jarak, key=urut_label) if jarak[v] == k] for k in range(4)]
    level[0] = ["R07"]
    assert [len(lv) for lv in level] == [1, 4, 1, 4]
    d_k = [sum(len(adj_l[v]) for v in lv) for lv in level]
    assert d_k == [4, 6, 6, 4]

    W, H = LEBAR, 3.3
    fig, ax = kanvas(W, H)
    xs = [0.72, 2.3, 3.88, 5.46]
    y_atas, y_bawah = 2.5, 1.05
    pos = {}
    for k, lv in enumerate(level):
        if len(lv) == 1:
            pos[lv[0]] = (xs[k], (y_atas + y_bawah) / 2)
        else:
            for i, v in enumerate(lv):
                pos[v] = (xs[k], y_atas - i * (y_atas - y_bawah) / (len(lv) - 1))
    for k in range(4):
        ax.text(xs[k], H - 0.17, f"Level {k}", ha="center", va="center", fontsize=8.5, fontweight="bold")
        ax.text(xs[k], H - 0.36, f"jarak = {k} langkah", ha="center", va="center", fontsize=7, color=INK2)
    for (a, b) in bobot_l:
        pohon = induk.get(b) == a or induk.get(a) == b
        if pohon:
            garis(ax, [pos[a], pos[b]], warna=INK2, lw=1.2, z=2)
        else:
            garis(ax, [pos[a], pos[b]], warna=MUTED, lw=1.0, ls=(0, (3, 2)), z=2)
            xm = (pos[a][0] + pos[b][0]) / 2
            ym = (pos[a][1] + pos[b][1]) / 2
            ax.text(xm + 0.05, ym - 0.12, "sisi non-pohon\n(siklus R07–D2–R08–D3)", ha="left",
                    va="top", fontsize=6.2, color=MUTED, linespacing=1.05)
    for v, (x, y) in pos.items():
        k = jarak[v]
        if v.startswith("R"):
            simpul(ax, x, y, v, "R", fc=LEVEL[k], tc=TEKS_LEVEL[k], r=0.17, fs=7.2)
        else:
            simpul(ax, x, y, v, "D", fc=LEVEL[k], tc=TEKS_LEVEL[k], r=0.15, fs=7.2)
    nama_f = ["$F_0$", "$F_1$", "$F_2$", "$F_3$"]
    for k, lv in enumerate(level):
        isi = ", ".join(lv)
        ax.text(xs[k], 0.68, f"{nama_f[k]} = {{{isi}}}", ha="center", va="center", fontsize=7.2)
        ax.text(xs[k], 0.47, f"perbandingan $d_{k}$ = {d_k[k]}", ha="center", va="center", fontsize=6.8,
                color=INK2)
    ax.plot([0.15, W - 0.15], [0.3, 0.3], color=GARIS_GRID, lw=0.7)
    ax.text(W / 2, 0.13,
            "4 tujuan langsung (level 1) + 4 tujuan lewat R08 (level 3) = 8 tujuan terjangkau"
            "   ·   Σ $d_k$ = 20 = 2|$E_s$|   ·   garis putus-putus = sisi non-pohon",
            ha="center", va="center", fontsize=6.8, color=INK2)
    simpan(fig, "bfs_level_agrres07")


# ----------------------------------------------------------------------------
# 6. Jejak antrean BFS iteratif
# ----------------------------------------------------------------------------
def gambar_jejak_antrean(adj_l):
    langkah, _ = jejak_iteratif(adj_l)
    total = sum(s["banding"] for s in langkah)
    assert len(langkah) == 10 and total == 20
    nV = 10
    W, H = LEBAR, 3.7
    fig, ax = kanvas(W, H)
    x0, cw, ch, rh = 0.78, 0.352, 0.188, 0.236
    y_head = H - 0.2
    xu, xb, xq = x0 + nV * cw + 0.32, x0 + nV * cw + 0.92, x0 + nV * cw + 1.5
    ax.text(0.08, y_head, "iterasi", ha="left", va="center", fontsize=7, color=MUTED)
    for j in range(nV):
        ax.text(x0 + j * cw + cw / 2, y_head, f"Q[{j}]", ha="center", va="center", fontsize=6.6, color=MUTED)
    ax.text(xu, y_head, "u = Q[kepala]", ha="center", va="center", fontsize=6.6, color=MUTED)
    ax.text(xb, y_head, "perbandingan", ha="center", va="center", fontsize=6.6, color=MUTED)
    ax.text(xq, y_head, "|Q|", ha="center", va="center", fontsize=6.6, color=MUTED)

    baris = [dict(nama="awal", Q=["R07"], cur=None, baru={0}, u="–", b="–")]
    for k, s in enumerate(langkah, start=1):
        sebelum = len(s["Q"]) - len(s["baru"])
        baris.append(dict(nama=str(k), Q=s["Q"], cur=s["idx"],
                          baru=set(range(sebelum, len(s["Q"]))), u=s["u"], b=str(s["banding"])))
    warna = dict(cur=(BIRU, "white"), baru=(KUNING, INK), tunggu=("white", INK), selesai=(GARIS_GRID, INK2))
    for r_i, bar in enumerate(baris):
        y = y_head - 0.3 - r_i * rh
        ax.text(0.08, y, bar["nama"], ha="left", va="center", fontsize=7.2, color=INK)
        for j in range(nV):
            x = x0 + j * cw
            if j < len(bar["Q"]):
                if bar["cur"] is not None and j == bar["cur"]:
                    st = "cur"
                elif j in bar["baru"] and r_i > 0:
                    st = "baru"
                elif bar["cur"] is not None and j < bar["cur"]:
                    st = "selesai"
                else:
                    st = "tunggu"
                fc, tc = warna[st]
                ax.add_patch(Rectangle((x + 0.012, y - ch / 2), cw - 0.024, ch, fc=fc,
                                       ec=INK2 if st == "tunggu" else "none", lw=0.6, zorder=2))
                ax.text(x + cw / 2, y, bar["Q"][j], ha="center", va="center", fontsize=6.8, color=tc,
                        fontweight="bold" if st in ("cur", "baru") else "normal", zorder=4)
            else:
                ax.add_patch(Rectangle((x + 0.012, y - ch / 2), cw - 0.024, ch, fc="none",
                                       ec=GARIS_GRID, lw=0.6, zorder=2))
        ax.text(xu, y, bar["u"], ha="center", va="center", fontsize=7.2,
                fontweight="bold" if bar["u"] != "–" else "normal")
        ax.text(xb, y, bar["b"], ha="center", va="center", fontsize=7.2)
        ax.text(xq, y, str(len(bar["Q"])), ha="center", va="center", fontsize=7.2)
    y_tot = y_head - 0.3 - len(baris) * rh - 0.03
    ax.plot([xb - 0.42, xb + 0.42], [y_tot + rh * 0.55, y_tot + rh * 0.55], color=INK2, lw=0.7)
    rincian = " + ".join(str(s["banding"]) for s in langkah)
    ax.text(xb, y_tot, f"Σ = {total}", ha="center", va="center", fontsize=7.4, fontweight="bold")
    ax.text(x0, y_tot, f"Total perbandingan = {rincian} = {total} = 2|$E_s$|", ha="left", va="center",
            fontsize=7.0, color=INK)
    ax.text(x0, y_tot - 0.2, "Pemeriksaan while ke-11: kepala = 10 = |Q|, sehingga loop berhenti; "
            "setiap simpul masuk antrean tepat sekali.", ha="left", va="center", fontsize=6.8, color=INK2)
    legenda_diagram(ax, x0, 0.16, [
        (BIRU, "none", None, "sedang diproses (Q[kepala])"),
        (KUNING, "none", None, "baru masuk antrean"),
        ("white", INK2, None, "menunggu di antrean"),
        (GARIS_GRID, "none", None, "selesai diproses"),
    ])
    simpan(fig, "jejak_antrean")


# ----------------------------------------------------------------------------
# 7. Tumpukan rekursi BFS-Level
# ----------------------------------------------------------------------------
def gambar_tumpukan_rekursi(adj_l):
    frame = jejak_rekursif(adj_l)
    assert len(frame) == 5 and frame[-1]["basis"]
    assert [f["d"] for f in frame] == [4, 6, 6, 4, 0]
    W, H = LEBAR, 4.0
    fig, ax = kanvas(W, H)
    fh, gap, ind = 0.52, 0.14, 0.13
    x_kanan = W - 0.55
    cw, ch = 0.205, 0.2
    y_top = H - 0.2
    pusat = []
    for k, f in enumerate(frame):
        xa = 0.1 + k * ind
        yt = y_top - k * (fh + gap)
        yb = yt - fh
        kotak = FancyBboxPatch((xa, yb), x_kanan - xa, fh, boxstyle="round,pad=0,rounding_size=0.05",
                               fc="white", ec=INK2, lw=0.8, zorder=2)
        ax.add_patch(kotak)
        strip = Rectangle((xa, yb), 0.07, fh, fc=LEVEL[k] if k < 4 else GARIS_DASAR, ec="none", zorder=3)
        ax.add_patch(strip)
        strip.set_clip_path(kotak)
        judul = f"Panggilan {k + 1}:  BFS-Level(U, mulai = {f['mulai']})"
        ax.text(xa + 0.16, yt - 0.13, judul, ha="left", va="center", fontsize=7.4, fontweight="bold")
        if f["basis"]:
            isi = f"akhir = {f['akhir']} = mulai → frontier kosong: basis, kembali"
        else:
            isi = (f"frontier $F_{k}$ = U[{f['mulai']}..{f['akhir'] - 1}] = {{{', '.join(f['F'])}}};"
                   f"  $d_{k}$ = {f['d']}")
        ax.text(xa + 0.16, yt - 0.36, isi, ha="left", va="center", fontsize=6.7, color=INK2)
        # larik U
        xu0 = x_kanan - 0.08 - 10 * cw
        yc = (yt + yb) / 2
        for j in range(10):
            x = xu0 + j * cw
            if j < len(f["U"]):
                if not f["basis"] and f["mulai"] <= j < f["akhir"]:
                    fcj, tcj, ecj, h = ORANYE, "white", "none", None
                elif j in range(f["akhir"], len(f["U"])) and not f["basis"]:
                    fcj, tcj, ecj, h = KUNING, INK, "none", None
                else:
                    fcj, tcj, ecj, h = GARIS_GRID, INK2, "none", None
                ax.add_patch(Rectangle((x + 0.01, yc - ch / 2 - 0.02), cw - 0.02, ch, fc=fcj, ec=ecj, lw=0.5,
                                       zorder=3))
                ax.text(x + cw / 2, yc - 0.02, f["U"][j], ha="center", va="center", fontsize=5.6, color=tcj,
                        zorder=4, fontweight="bold" if fcj != GARIS_GRID else "normal")
            else:
                ax.add_patch(Rectangle((x + 0.01, yc - ch / 2 - 0.02), cw - 0.02, ch, fc="none",
                                       ec=GARIS_DASAR, lw=0.5, zorder=3))
        if k == 0:
            for j in range(10):
                ax.text(xu0 + j * cw + cw / 2, yt + 0.045, str(j), ha="center", va="bottom", fontsize=5.4,
                        color=MUTED)
        pusat.append((xa, yt, yb))
    # panah memanggil (kiri) dan kembali (kanan)
    for k in range(len(frame) - 1):
        xa, yt, yb = pusat[k]
        xa2, yt2, _ = pusat[k + 1]
        xp = xa2 + 0.3
        panah(ax, (xp, yb), (xp, yt2), warna=ORANYE, lw=1.0, ms=7)
        ax.text(xp + 0.06, (yb + yt2) / 2, "memanggil", ha="left", va="center", fontsize=6, color=INK2,
                style="italic")
        xr = x_kanan + 0.16 + 0.0
        panah(ax, (xr, yt2 - 0.12), (xr, yb + 0.12), warna=MUTED, lw=0.9, ms=7)
        ax.text(xr + 0.06, (yb + yt2) / 2, "kembali", ha="left", va="center", fontsize=6, color=INK2,
                style="italic", rotation=90)
    # ringkasan + legenda
    _, _, yb_akhir = pusat[-1]
    ax.text(0.12, yb_akhir - 0.2, "Kedalaman rekursi K = L + 1 = 4 + 1 = 5 = ecc(R07) + 2;   "
            "total perbandingan Σ $d_k$ = 4 + 6 + 6 + 4 + 0 = 20 = 2|$E_s$|", ha="left", va="center",
            fontsize=7.2, fontweight="bold")
    legenda_diagram(ax, 0.12, 0.14, [
        (ORANYE, "none", None, "frontier yang sedang diproses"),
        (KUNING, "none", None, "ditambahkan (frontier berikutnya)"),
        (GARIS_GRID, "none", None, "sudah ditemukan"),
        ("white", GARIS_DASAR, None, "belum terisi"),
    ], fs=6.6)
    simpan(fig, "tumpukan_rekursi")


# ----------------------------------------------------------------------------
# 8. Graf bintang vs rantai
# ----------------------------------------------------------------------------
def gambar_bintang_rantai():
    n = 6
    W, H = LEBAR, 2.75
    fig, ax = kanvas(W, H)
    # (a) bintang
    cx, cy, rad = 1.05, 1.55, 0.62
    ax.text(0.08, H - 0.14, "(a) Graf bintang: kasus terbaik rekursi", ha="left", va="center", fontsize=8.5,
            fontweight="bold")
    daun = [(cx + rad * math.cos(2 * math.pi * i / n + math.pi / 2),
             cy + rad * math.sin(2 * math.pi * i / n + math.pi / 2)) for i in range(n)]
    for p in daun:
        garis(ax, [(cx, cy), p], warna=MUTED, lw=1.1)
    simpul(ax, cx, cy, "S", "R", fc=LEVEL[0], tc="white", r=0.15, fs=7.5)
    for i, (x, y) in enumerate(daun):
        simpul(ax, x, y, f"D{i + 1}", "D", fc="white", ec=INK2, tc=INK, r=0.125, fs=6.4, lw=0.8)
    # tumpukan K=3
    def tumpukan(x, y_bawah, label):
        hb, gb = 0.115, 0.025
        for i, t in enumerate(label):
            yb = y_bawah + (len(label) - 1 - i) * (hb + gb)
            basis = t == "basis"
            ax.add_patch(FancyBboxPatch((x, yb), 0.42, hb, boxstyle="round,pad=0,rounding_size=0.02",
                                        fc=GARIS_DASAR if basis else ORANYE, ec="none", zorder=3))
            ax.text(x + 0.21, yb + hb / 2, t, ha="center", va="center", fontsize=5.8,
                    color=INK if basis else "white", fontweight="bold", zorder=4)
        return y_bawah + len(label) * (hb + gb)
    lb = ["$F_0$", "$F_1$", "basis"]
    atas_b = tumpukan(2.05, 1.0, lb)
    ax.text(2.26, atas_b + 0.06, "tumpukan\nK = 3", ha="center", va="bottom", fontsize=6.6, color=INK2,
            linespacing=1.05)
    ax.text(1.35, 0.52, "V = 7,  E = 6,  L = 2 level,  K = 3 panggilan", ha="center", va="center",
            fontsize=7.4)
    ax.text(1.35, 0.30, "perbandingan = 2E = 12", ha="center", va="center", fontsize=7.4, color=INK2)
    ax.text(1.35, 0.10, "level: S di L0, D1–D6 di L1", ha="center", va="center", fontsize=6.6, color=MUTED)
    # (b) rantai
    x_awal, dx, yc = 2.95, 0.4, 1.55
    ax.text(2.88, H - 0.14, "(b) Graf rantai: kasus terburuk rekursi", ha="left", va="center", fontsize=8.5,
            fontweight="bold")
    xs = [x_awal + i * dx for i in range(n + 1)]
    garis(ax, [(xs[0], yc), (xs[-1], yc)], warna=MUTED, lw=1.1)
    for i, x in enumerate(xs):
        if i == 0:
            simpul(ax, x, yc, "S", "R", fc=LEVEL[0], tc="white", r=0.15, fs=7.5)
        elif i % 2 == 0:
            simpul(ax, x, yc, str(i), "R", fc=INK2, tc="white", r=0.13, fs=6.8)
        else:
            simpul(ax, x, yc, str(i), "D", fc="white", ec=INK2, tc=INK, r=0.125, fs=6.8, lw=0.8)
        ax.text(x, yc - 0.27, f"L{i}", ha="center", va="center", fontsize=6.6, color=INK2)
    lr = ["$F_0$", "$F_1$", "$F_2$", "$F_3$", "$F_4$", "$F_5$", "$F_6$", "basis"]
    atas_r = tumpukan(5.72, 0.98, lr)
    ax.text(5.93, atas_r + 0.06, "tumpukan\nK = 8", ha="center", va="bottom", fontsize=6.6, color=INK2,
            linespacing=1.05)
    ax.text(4.15, 0.52, "V = 7,  E = 6,  L = 7 level,  K = 8 panggilan", ha="center", va="center",
            fontsize=7.4)
    ax.text(4.15, 0.30, "perbandingan = 2E = 12", ha="center", va="center", fontsize=7.4, color=INK2)
    ax.text(4.15, 0.10, "kerja sama besar, kedalaman rekursi berbeda", ha="center", va="center",
            fontsize=6.6, color=MUTED)
    ax.plot([2.72, 2.72], [0.1, H - 0.3], color=GARIS_GRID, lw=0.8)
    simpan(fig, "bintang_rantai")


# ----------------------------------------------------------------------------
# 9. Tiga komponen terhubung
# ----------------------------------------------------------------------------
def gambar_komponen_terhubung(adj, bobot, lab, bobot_l):
    akar = ["R:AGRRES07", "R:AGRRES05", "R:AURGRES010"]
    komps = [komponen_dari(adj, a) for a in akar]
    ukuran = [(len(k), sum(len(adj[v]) for v in k) // 2) for k in komps]
    assert ukuran == [(10, 10), (5, 4), (4, 3)], ukuran
    W, H = LEBAR, 2.6
    fig, ax = kanvas(W, H)
    # (a) komponen AGRRES07-AGRRES08, tata letak sama dengan model_graf
    xr7, xd, xr8 = 0.35, 1.25, 2.15
    ys = {f"D{i}": 1.98 - (i - 1) * 0.235 for i in range(1, 9)}
    pos = {d: (xd, y) for d, y in ys.items()}
    tetangga = defaultdict(list)
    for (a, b) in bobot_l:
        tetangga[a].append(b)
    pos["R07"] = (xr7, float(np.mean([ys[d] for d in tetangga["R07"]])))
    pos["R08"] = (xr8, float(np.mean([ys[d] for d in tetangga["R08"]])))
    for (a, b) in bobot_l:
        garis(ax, [pos[a], pos[b]], warna=MUTED, lw=0.9)
    for v, (x, y) in pos.items():
        if v.startswith("R"):
            simpul(ax, x, y, v, "R", fc=INK2, tc="white", r=0.13, fs=6.2)
        else:
            simpul(ax, x, y, v, "D", fc="white", ec=INK2, tc=INK, r=0.095, fs=5.6, lw=0.7)
    ax.text(1.25, H - 0.13, "(a) AGRRES07 & AGRRES08", ha="center", va="center", fontsize=8,
            fontweight="bold")
    ax.text(1.25, H - 0.3, "V = 10, E = 10, memuat siklus", ha="center", va="center", fontsize=7,
            color=INK2)

    def bintang(cx, cy, k, judul, nama_r):
        d = [v for v in k if v.startswith("D:")]
        m = len(d)
        rad = 0.5
        for i in range(m):
            sudut = math.pi / 2 + 2 * math.pi * i / m
            p = (cx + rad * math.cos(sudut), cy + rad * math.sin(sudut))
            garis(ax, [(cx, cy), p], warna=MUTED, lw=0.9)
            simpul(ax, p[0], p[1], "", "D", fc="white", ec=INK2, r=0.095, lw=0.7)
        simpul(ax, cx, cy, nama_r, "R", fc=INK2, tc="white", r=0.15, fs=5.6)
        ax.text(cx, H - 0.13, judul, ha="center", va="center", fontsize=8, fontweight="bold")
        ax.text(cx, H - 0.3, f"V = {len(k)}, E = {m}, bintang", ha="center", va="center", fontsize=7,
                color=INK2)

    bintang(3.55, 1.1, komps[1], "(b) AGRRES05", "R05")
    bintang(5.3, 1.1, komps[2], "(c) AURGRES010", "R010")
    for x in (2.6, 4.45):
        ax.plot([x, x], [0.25, H - 0.1], color=GARIS_GRID, lw=0.8)
    ax.text(W / 2, 0.1, "3 dari 388 komponen; tidak ada sisi antarkomponen, sehingga BFS dari satu restoran "
            "hanya menelusuri komponennya sendiri.", ha="center", va="center", fontsize=6.8, color=INK2)
    simpan(fig, "komponen_terhubung")


# ----------------------------------------------------------------------------
# 10. Distribusi ukuran komponen
# ----------------------------------------------------------------------------
def gambar_distribusi_komponen():
    rows = baca_csv("outputs/components.csv")
    assert len(rows) == 388
    satu = Counter(int(r["vertices"]) for r in rows if int(r["restaurants"]) == 1)
    dua = Counter(int(r["vertices"]) for r in rows if int(r["restaurants"]) == 2)
    assert sum(satu.values()) == 386 and sum(dua.values()) == 2
    assert all(int(r["restaurants"]) in (1, 2) for r in rows)
    xs = list(range(min(satu | dua), max(satu | dua) + 1))
    fig, ax = plt.subplots(figsize=(LEBAR, 2.55), layout="constrained")
    a = [satu.get(x, 0) for x in xs]
    b = [dua.get(x, 0) for x in xs]
    ax.bar(xs, a, width=0.62, color=AQUA, label="1 restoran (bintang): 386 komponen", zorder=2)
    ax.bar(xs, b, width=0.62, bottom=a, color=KUNING, label="2 restoran: 2 komponen", zorder=2)
    for x, va, vb in zip(xs, a, b):
        ax.text(x, va + vb + 3, str(va + vb), ha="center", va="bottom", fontsize=7, color=INK2)
    # komponen dua restoran: identifikasi dari data
    reach = baca_csv("outputs/restaurant_reachability.csv")
    nama_komp = defaultdict(list)
    for r in reach:
        if int(r["component_restaurants"]) == 2:
            nama_komp[r["component_id"]].append(r["restaurant_id"])
    ukuran_komp = {r["component_id"]: int(r["vertices"]) for r in rows}
    geser_y = {10: 62, 11: 95}
    for cid, nama in sorted(nama_komp.items(), key=lambda kv: ukuran_komp[kv[0]]):
        x = ukuran_komp[cid]
        ytop = satu.get(x, 0) + dua.get(x, 0)
        ax.annotate(f"{' & '.join(sorted(nama))}\n(1 komponen, 2 restoran)", xy=(x, ytop - 0.5),
                    xytext=(x - 1.0, geser_y.get(x, 80)), textcoords="data", ha="right", va="center",
                    fontsize=6.6, color=INK, linespacing=1.1,
                    arrowprops=dict(arrowstyle="-", color=INK2, lw=0.6, shrinkA=1, shrinkB=1,
                                    connectionstyle="angle,angleA=0,angleB=90,rad=0"))
    ax.set_xticks(xs)
    ax.set_xlabel("banyak simpul komponen |$V_i$|  (restoran + titik tujuannya)")
    ax.set_ylabel("banyak komponen")
    ax.set_ylim(0, 172)
    ax.set_xlim(xs[0] - 0.6, xs[-1] + 0.6)
    ax.legend(loc="upper left")
    rata = sum(int(r["vertices"]) for r in rows) / len(rows)
    ax.text(0.47, 0.96, f"q = 388 komponen\nrata-rata |$V_i$| = {koma(rata, 2)} simpul\n"
            "terbesar: 13 simpul, 12 sisi", transform=ax.transAxes, ha="left", va="top",
            fontsize=7.0, color=INK2, linespacing=1.25)
    simpan(fig, "distribusi_komponen")
    return rata


# ----------------------------------------------------------------------------
# 11. Jangkauan restoran
# ----------------------------------------------------------------------------
def gambar_jangkauan_restoran():
    rows = baca_csv("outputs/restaurant_reachability.csv")
    assert len(rows) == 390
    titik = Counter((int(r["direct_delivery_points"]), int(r["reachable_delivery_points"])) for r in rows)
    lebih = [r for r in rows if int(r["reachable_delivery_points"]) > int(r["direct_delivery_points"])]
    assert len(lebih) == 4
    fig, ax = plt.subplots(figsize=(LEBAR, 2.85), layout="constrained")
    ax.grid(axis="both")
    ax.plot([1, 13], [1, 13], color=GARIS_DASAR, lw=1.0, zorder=1)
    for (x, y), c in titik.items():
        atas = y > x
        ax.scatter([x], [y], s=22 + 2.0 * c, color=KUNING if atas else AQUA,
                   edgecolors=INK2 if atas else "white", linewidths=0.6 if atas else 0.8, zorder=3)
    # label untuk titik di atas garis
    grup = defaultdict(list)
    for r in lebih:
        grup[(int(r["direct_delivery_points"]), int(r["reachable_delivery_points"]))].append(r["restaurant_id"])
    for (x, y), nama in grup.items():
        ax.annotate(" & ".join(sorted(nama)) + f"  ({x} → {y})", xy=(x, y), xytext=(-8, 8),
                    textcoords="offset points", ha="right", va="bottom", fontsize=7, color=INK,
                    arrowprops=dict(arrowstyle="-", color=INK2, lw=0.6, shrinkA=0, shrinkB=3))
    # banyak restoran pada tiap gelembung di garis diagonal
    for (x, y), c in titik.items():
        if y == x:
            r_pt = math.sqrt(22 + 2.0 * c) / 2
            ax.annotate(f"{c}", xy=(x, y), xytext=(r_pt * 0.75 + 2, -(r_pt * 0.75 + 2)),
                        textcoords="offset points", ha="left", va="top", fontsize=6.6, color=INK2)
    ax.set_xlim(1, 13)
    ax.set_ylim(1, 13)
    ax.set_xticks(range(2, 13))
    ax.set_yticks(range(2, 13))
    ax.set_xlabel("banyak titik tujuan langsung restoran")
    ax.set_ylabel("banyak titik tujuan\nterjangkau (BFS)")
    tangan = [Line2D([], [], ls="none", marker="o", ms=7, color=AQUA, label="386 restoran: jangkauan = tujuan langsung"),
              Line2D([], [], ls="none", marker="o", ms=7, color=KUNING, label="4 restoran: jangkauan bertambah lewat restoran lain")]
    ax.legend(handles=tangan, loc="lower right", fontsize=7.2)
    ax.text(1.25, 12.75, "garis diagonal: terjangkau = langsung\n"
            "ukuran gelembung ∝ banyak restoran (angka di sampingnya)",
            ha="left", va="top", fontsize=6.6, color=MUTED, linespacing=1.15)
    simpan(fig, "jangkauan_restoran")


# ----------------------------------------------------------------------------
# 12. Banyak operasi dasar
# ----------------------------------------------------------------------------
def gambar_operasi_dasar(go):
    d = go["data"]
    n = d["n"]
    C = d["V"] + 2 * d["E"]
    assert C[-1] == 10702
    fig, (axa, axb) = plt.subplots(1, 2, figsize=(LEBAR, 2.7), layout="constrained")
    nn = np.logspace(0, math.log10(12000), 200)
    axa.fill_between(nn, 4, 4 * nn, color=ABU_MUDA, zorder=1, lw=0)
    axa.plot(nn, 4 * nn, color=MUTED, lw=1.0, zorder=2)
    axa.plot(nn, np.full_like(nn, 4.0), color=MUTED, lw=1.0, zorder=2)
    axa.plot(nn, 3 * nn + 1, color=INK2, lw=1.2, ls=(0, (4, 2)), zorder=2)
    axa.plot(n, C, color=AQUA, marker="o", mec="white", mew=0.6, zorder=3)
    log_sumbu(axa, "xy")
    axa.set_xlim(0.8, 60000)
    axa.set_ylim(1.5, 1e5)
    axa.grid(axis="both")
    axa.set_xlabel("n (baris pesanan / sisi graf sintetis)")
    axa.set_ylabel("banyak perbandingan C")
    axa.set_title("(a) C = V + 2E terhadap n")
    label_ujung(axa, [
        dict(x=12000, y=4 * 12000, teks="terburuk: 4n"),
        dict(x=12000, y=3 * 12000 + 1, teks="bintang & rantai: 3n + 1"),
        dict(x=n[-1], y=C[-1], teks=f"data asli: {C[-1]}"),
        dict(x=12000, y=4, teks="terbaik: 4"),
    ], fs=6.8, jarak_min=8.5)
    rasio = C / n
    axb.plot(nn, np.full_like(nn, 4.0), color=MUTED, lw=1.0, zorder=1)
    axb.plot(nn, 3 + 1 / nn, color=INK2, lw=1.2, ls=(0, (4, 2)), zorder=1)
    axb.plot(n, rasio, color=AQUA, marker="o", mec="white", mew=0.6, zorder=3)
    log_sumbu(axb, "x")
    axb.set_xlim(0.8, 60000)
    axb.set_ylim(0, 4.6)
    axb.set_xlabel("n (baris pesanan)")
    axb.set_ylabel("C / n")
    axb.set_title("(b) Perbandingan per baris turun")
    axb.yaxis.set_major_formatter(FMT)
    label_ujung(axb, [
        dict(x=12000, y=4.0, teks="terburuk: 4"),
        dict(x=12000, y=3.0, teks="bintang & rantai: ≈ 3"),
        dict(x=n[-1], y=rasio[-1], teks=f"data asli: {koma(rasio[-1], 2)}"),
    ], fs=6.8)
    axb.annotate(f"{koma(rasio[1], 2)} (n ≤ 10: semua baris berbeda)", xy=(n[1], rasio[1]), xytext=(-6, 9),
                 textcoords="offset points", fontsize=6.6, color=INK, ha="left", va="bottom")
    simpan(fig, "operasi_dasar")
    return C, rasio


# ----------------------------------------------------------------------------
# 13. Pertumbuhan fungsi
# ----------------------------------------------------------------------------
def gambar_pertumbuhan_fungsi():
    fig, (axa, axb) = plt.subplots(1, 2, figsize=(LEBAR, 2.75), layout="constrained",
                                   gridspec_kw={"width_ratios": [1.35, 1]})
    n = np.logspace(0, 4, 300)
    n2 = n[n >= 2]
    ref = [
        (n, np.ones_like(n), "1"),
        (n2, np.log2(n2), "log n"),
        (n, n, "n"),
        (n2, n2 * np.log2(n2), "n log n"),
        (n, n ** 2, "n²"),
    ]
    for x, y, _ in ref:
        axa.plot(x, y, color=GARIS_DASAR, lw=1.0, zorder=1)
    axa.plot(n, 3 * n + 1, color=INK, lw=1.7, zorder=3)
    axa.plot(n, n * (n + 1) / 2, color=MAGENTA, lw=1.7, zorder=3)
    log_sumbu(axa, "xy")
    axa.set_xlim(1, 4e4)
    axa.set_ylim(0.5, 3e8)
    axa.yaxis.set_major_locator(LogLocator(base=10, numticks=6))
    axa.grid(axis="both")
    axa.set_xlabel("n")
    axa.set_ylabel("banyak operasi")
    axa.set_title("(a) Kelas efisiensi dasar (log–log)")
    label_ujung(axa, [dict(x=x[-1], y=y[-1], teks=t) for x, y, t in ref] + [
        dict(x=1e4, y=3e4 + 1, teks="3n + 1", bobot="bold"),
        dict(x=1e4, y=1e4 * 10001 / 2, teks="n(n + 1)/2", bobot="bold"),
    ], fs=6.8, jarak_min=8.0)
    N = 9199
    axa.text(0.03, 0.97, f"pada n = {N}:\n3n + 1 = {3 * N + 1}\nn(n + 1)/2 = {N * (N + 1) // 2}\n"
             f"(≈ {round(N * (N + 1) / 2 / (3 * N + 1))} kali lebih banyak)", transform=axa.transAxes,
             fontsize=6.6, color=INK2, ha="left", va="top", linespacing=1.18)
    m = np.arange(0, 41)
    axb.plot(m, 3 * m + 1, color=INK, lw=1.7, label="BFS per level: C(n) = 3n + 1  →  Θ(n)")
    axb.plot(m, m * (m + 1) / 2, color=MAGENTA, lw=1.7, label="rekursif naif: N(n) = n(n + 1)/2  →  Θ(n²)")
    potong = (5 + math.sqrt(33)) / 2
    axb.axvline(potong, color=GARIS_DASAR, lw=0.9, zorder=1)
    axb.text(potong + 0.8, 640, f"berpotongan di\nn ≈ {koma(potong, 2)}", fontsize=6.6, color=INK2, va="top",
             linespacing=1.15)
    axb.set_xlim(0, 40)
    axb.set_ylim(0, 840)
    axb.set_xlabel("n (skala linear)")
    axb.set_title("(b) Desain per level vs naif")
    axb.legend(loc="upper left", fontsize=6.5, handlelength=1.6, bbox_to_anchor=(0, 1.0))
    simpan(fig, "pertumbuhan_fungsi")


# ----------------------------------------------------------------------------
# 14. Kedalaman rekursi
# ----------------------------------------------------------------------------
def gambar_kedalaman_rekursi(go):
    fig, ax = plt.subplots(figsize=(LEBAR, 2.9), layout="constrained")
    vmaks = 2e4
    V = np.logspace(math.log10(2), math.log10(vmaks), 200)
    V3 = V[V >= 3]
    ax.plot(V, V + 1, color=MERAH, lw=1.5, zorder=2)
    ax.plot(V3, np.log2(V3 + 1) + 1, color=HIJAU, lw=1.5, zorder=2)
    ax.plot(V, np.full_like(V, 3.0), color=UNGU, lw=1.5, zorder=2)
    h = np.arange(1, 15)
    Vb = 2 ** (h + 1) - 1
    Vb = Vb[Vb <= vmaks]
    ax.scatter(Vb, np.log2(Vb + 1) + 1, s=14, marker="D", color=HIJAU, edgecolors="white", linewidths=0.6,
               zorder=3)
    for sk in ("rantai", "bintang", "data"):
        d = go[sk]
        g = SKEN[sk]
        ax.scatter(d["V"], d["K"], s=22, marker=g["marker"], color=g["color"], edgecolors="white",
                   linewidths=0.7, zorder=4)
    log_sumbu(ax, "xy", xmaks=1e4)
    ax.set_xlim(1.6, 2.6e4)
    ax.set_ylim(1.5, 4e4)
    ax.grid(axis="both")
    ax.set_xlabel("banyak simpul V")
    ax.set_ylabel("kedalaman rekursi K\n(banyak panggilan BFS-Level)")
    label_ujung(ax, [
        dict(x=vmaks, y=vmaks + 1, teks="rantai: K = V + 1\nΘ(V)"),
        dict(x=vmaks, y=math.log2(vmaks + 1) + 1, teks="pohon biner seimbang:\nK = log₂(V + 1) + 1, Θ(log V)"),
        dict(x=vmaks, y=3.0, teks="bintang: K = 3\nΘ(1)"),
    ], fs=6.8, jarak_min=17)
    d = go["data"]
    tangan = [
        Line2D([], [], ls="none", marker=SKEN["rantai"]["marker"], ms=5, color=MERAH, markeredgecolor="white",
               label="terukur (Go): graf rantai"),
        Line2D([], [], ls="none", marker=SKEN["bintang"]["marker"], ms=5, color=UNGU, markeredgecolor="white",
               label="terukur (Go): graf bintang"),
        Line2D([], [], ls="none", marker=SKEN["data"]["marker"], ms=5, color=AQUA, markeredgecolor="white",
               label=f"terukur (Go): data asli, K = {d['K'].min()} atau {d['K'].max()}"),
        Line2D([], [], ls="none", marker="D", ms=4, color=HIJAU, markeredgecolor="white",
               label="pohon biner lengkap: V = $2^{h+1}$ − 1"),
    ]
    ax.legend(handles=tangan, loc="upper left", fontsize=6.8)
    simpan(fig, "kedalaman_rekursi")


# ----------------------------------------------------------------------------
# 15-19. Grafik pengukuran
# ----------------------------------------------------------------------------
def _tangan_alg():
    return [Line2D([], [], color=ALG[a]["color"], marker=ALG[a]["marker"], ls=ALG[a]["ls"], mec="white",
                   mew=0.6, label=ALG[a]["label"]) for a in ("iteratif", "rekursif")]


def gambar_running_time_go(go):
    fig, axs = plt.subplots(1, 3, figsize=(LEBAR, 2.6), sharey=True, layout="constrained")
    for ax, sk in zip(axs, URUT_SKEN):
        d = go[sk]
        for a in ("iteratif", "rekursif"):
            g = ALG[a]
            ax.plot(d["n"], d[a], color=g["color"], marker=g["marker"], ls=g["ls"], mec="white", mew=0.6,
                    zorder=3)
        ax.set_title(SKEN[sk]["judul"])
        ax.set_xlim(-300, 13200)
        ax.set_xticks([0, 3000, 6000, 9000])
        ax.xaxis.set_major_formatter(FMT)
        ax.spines["bottom"].set_bounds(0, 10000)
        ax.set_xlabel("ukuran input n")
    axs[0].set_ylim(0, 470)
    axs[0].set_ylabel("running time (µs)")
    fig.legend(handles=_tangan_alg(), loc="outside upper center", ncol=2)
    for ax, sk in zip(axs, URUT_SKEN):
        d = go[sk]
        label_ujung(ax, [dict(x=d["n"][-1], y=d[a][-1], teks=koma(d[a][-1])) for a in ("iteratif", "rekursif")],
                    fs=7, jarak_min=8.5)
    simpan(fig, "running_time_go")


def gambar_waktu_per_ve_go(go):
    fig, axs = plt.subplots(1, 3, figsize=(LEBAR, 2.6), sharey=True, layout="constrained")
    for ax, sk in zip(axs, URUT_SKEN):
        d = go[sk]
        ve = d["V"] + d["E"]
        for a in ("iteratif", "rekursif"):
            g = ALG[a]
            ax.plot(d["n"], d[a] * 1000 / ve, color=g["color"], marker=g["marker"], ls=g["ls"], mec="white",
                    mew=0.6, zorder=3)
        log_sumbu(ax, "x", xmaks=1e4)
        ax.set_xlim(0.7, 1.2e5)
        ax.spines["bottom"].set_bounds(1, 1e4)
        ax.set_title(SKEN[sk]["judul"])
        ax.set_xlabel("ukuran input n")
    axs[0].set_ylim(0, 90)
    axs[0].set_ylabel("waktu per (V + E) (ns)")
    fig.legend(handles=_tangan_alg(), loc="outside upper center", ncol=2)
    for ax, sk in zip(axs, URUT_SKEN):
        d = go[sk]
        ve = d["V"][-1] + d["E"][-1]
        label_ujung(ax, [dict(x=d["n"][-1], y=d[a][-1] * 1000 / ve, teks=f"{koma(d[a][-1] * 1000 / ve)} ns")
                         for a in ("iteratif", "rekursif")], fs=7, jarak_min=8.5)
    simpan(fig, "waktu_per_ve_go")


def gambar_loglog_go(go):
    fig, axs = plt.subplots(1, 3, figsize=(LEBAR, 2.75), sharey=True, layout="constrained")
    hasil = {}
    for ax, sk in zip(axs, URUT_SKEN):
        d = go[sk]
        ve = d["V"] + d["E"]
        pilih = d["n"] >= 1000
        tangan = []
        for a in ("iteratif", "rekursif"):
            g = ALG[a]
            b, c = kemiringan(ve[pilih], d[a][pilih])
            hasil[(sk, a)] = b
            ax.scatter(ve[~pilih], d[a][~pilih], s=16, marker=g["marker"], color=g["color"], alpha=0.35,
                       edgecolors="none", zorder=2)
            ax.scatter(ve[pilih], d[a][pilih], s=18, marker=g["marker"], color=g["color"], edgecolors="white",
                       linewidths=0.6, zorder=3)
            xx = np.array([ve[pilih].min(), ve[pilih].max()])
            ax.plot(xx, 10 ** c * xx ** b, color=g["color"], ls=g["ls"], lw=1.5, zorder=3)
            tangan.append(Line2D([], [], color=g["color"], marker=g["marker"], ls=g["ls"], mec="white", mew=0.6,
                                 label=f"{a}: {koma(b, 2)}"))
        # garis acuan melalui titik iteratif n = 1000: kemiringan 1 (linear) dan 2 (kuadratik)
        x0 = ve[pilih].min()
        y0 = d["iteratif"][pilih][0]
        xx = np.logspace(0.3, math.log10(3e4), 60)
        ax.plot(xx, y0 * (xx / x0), color=GARIS_DASAR, lw=1.0, zorder=1)
        ax.plot(xx, y0 * (xx / x0) ** 2, color=GARIS_DASAR, lw=1.0, ls=(0, (2.5, 2)), zorder=1)
        log_sumbu(ax, "xy", xmaks=1e4)
        ax.set_xlim(2, 3e4)
        ax.grid(axis="both")
        ax.set_title(SKEN[sk]["judul"])
        ax.set_xlabel("V + E")
        ax.legend(handles=tangan, loc="lower right", fontsize=6.6, title="kemiringan (n ≥ 1000)",
                  title_fontsize=6.6, handlelength=2.2)
    axs[0].set_ylim(0.03, 8e3)
    axs[0].set_ylabel("running time (µs)")
    acuan = [Line2D([], [], color=GARIS_DASAR, lw=1.0, label="acuan kemiringan 1 (linear)"),
             Line2D([], [], color=GARIS_DASAR, lw=1.0, ls=(0, (2.5, 2)), label="acuan kemiringan 2 (kuadratik)"),
             Line2D([], [], ls="none", marker="o", color=MUTED, alpha=0.4, label="n < 1000 (tidak ikut regresi)")]
    fig.legend(handles=acuan, loc="outside upper center", ncol=3, fontsize=7.2)
    simpan(fig, "loglog_go")
    return hasil


def gambar_rasio_rek_iter(go, py):
    fig, axs = plt.subplots(1, 2, figsize=(LEBAR, 2.7), sharey=True, layout="constrained")
    for ax, (judul, data) in zip(axs, (("(a) Go", go), ("(b) Python", py))):
        ax.axhline(1.0, color=GARIS_DASAR, lw=1.1, zorder=1)
        item = []
        for sk in URUT_SKEN:
            d = data[sk]
            g = SKEN[sk]
            r = d["rekursif"] / d["iteratif"]
            ax.plot(d["n"], r, color=g["color"], marker=g["marker"], mec="white", mew=0.6, zorder=3, lw=1.4)
            item.append(dict(x=d["n"][-1], y=r[-1], teks=f"{g['label']}: {koma(r[-1], 2)}"))
        log_sumbu(ax, "x", xmaks=1e4)
        ax.set_xlim(0.7, 3e5)
        ax.spines["bottom"].set_bounds(1, 1e4)
        ax.set_title(judul)
        ax.set_xlabel("ukuran input n")
        ax.text(0.9, 0.1, "garis abu-abu: rasio 1 (sama cepat);  di atas 1: rekursif lebih lambat",
                fontsize=6.4, color=MUTED, va="bottom", ha="left")
        label_ujung(ax, item, fs=6.8, jarak_min=10)
    axs[0].set_ylim(0, 2.5)
    axs[0].yaxis.set_major_formatter(FMT)
    axs[0].set_ylabel("rasio  $T_{rek}$ / $T_{it}$")
    tangan = [Line2D([], [], color=SKEN[s]["color"], marker=SKEN[s]["marker"], mec="white", mew=0.6,
                     label=SKEN[s]["label"]) for s in URUT_SKEN]
    fig.legend(handles=tangan, loc="outside upper center", ncol=3)
    simpan(fig, "rasio_rek_iter")


def gambar_python_vs_go(go, py):
    fig, axs = plt.subplots(1, 3, figsize=(LEBAR, 2.8), sharey=True, layout="constrained")
    faktor = {}
    for ax, sk in zip(axs, URUT_SKEN):
        for bahasa, data, isi in (("Go", go, True), ("Python", py, False)):
            d = data[sk]
            for a in ("iteratif", "rekursif"):
                g = ALG[a]
                ax.plot(d["n"], d[a], color=g["color"], marker=g["marker"], ls="-" if bahasa == "Go" else (0, (1.5, 1.5)),
                        mfc=g["color"] if isi else "white", mec=g["color"] if not isi else "white", mew=0.8,
                        ms=4.2, zorder=3 if isi else 2, lw=1.4)
        for a in ("iteratif", "rekursif"):
            faktor[(sk, a)] = py[sk][a][-1] / go[sk][a][-1]
        log_sumbu(ax, "xy")
        ax.grid(axis="both")
        ax.set_xlim(0.7, 2e4)
        ax.set_title(SKEN[sk]["judul"])
        ax.set_xlabel("ukuran input n")
        ax.text(0.04, 0.97, f"n = 9199, Python ÷ Go:\niteratif {koma(faktor[(sk, 'iteratif')])}×\n"
                f"rekursif {koma(faktor[(sk, 'rekursif')])}×", transform=ax.transAxes, ha="left", va="top",
                fontsize=6.6, color=INK2, linespacing=1.2)
    axs[0].set_ylim(0.04, 4e4)
    axs[0].set_ylabel("running time (µs)")
    tangan = [
        Line2D([], [], color=BIRU, marker="o", ls="-", mec="white", mew=0.8, label="Go · iteratif"),
        Line2D([], [], color=ORANYE, marker="s", ls="-", mec="white", mew=0.8, label="Go · rekursif"),
        Line2D([], [], color=BIRU, marker="o", ls=(0, (1.5, 1.5)), mfc="white", mec=BIRU, mew=0.8,
               label="Python · iteratif"),
        Line2D([], [], color=ORANYE, marker="s", ls=(0, (1.5, 1.5)), mfc="white", mec=ORANYE, mew=0.8,
               label="Python · rekursif"),
    ]
    fig.legend(handles=tangan, loc="outside upper center", ncol=4, fontsize=7.4)
    simpan(fig, "python_vs_go")
    return faktor


# ----------------------------------------------------------------------------
def main():
    print("Membaca data ...")
    go = muat_go()
    py = muat_python()
    adj, bobot, komps = muat_graf()
    adj_l, bobot_l, jarak, lab = muat_agrres07(adj, bobot)
    HERE.mkdir(exist_ok=True)
    print("Membuat gambar ke", HERE)
    gambar_alur_penelitian(go)
    gambar_pembersihan_data()
    gambar_sebaran_data(lab)
    gambar_model_graf(lab, bobot_l)
    gambar_bfs_level(adj_l, bobot_l, jarak)
    gambar_jejak_antrean(adj_l)
    gambar_tumpukan_rekursi(adj_l)
    gambar_bintang_rantai()
    gambar_komponen_terhubung(adj, bobot, lab, bobot_l)
    rata = gambar_distribusi_komponen()
    gambar_jangkauan_restoran()
    C, rasio = gambar_operasi_dasar(go)
    gambar_pertumbuhan_fungsi()
    gambar_kedalaman_rekursi(go)
    gambar_running_time_go(go)
    gambar_waktu_per_ve_go(go)
    miring = gambar_loglog_go(go)
    gambar_rasio_rek_iter(go, py)
    faktor = gambar_python_vs_go(go, py)

    print("\nAngka kunci:")
    print(f"  rata-rata |V_i| = {rata:.3f};  C(n=9199) = {C[-1]},  C/n = {rasio[-1]:.4f}")
    for sk in URUT_SKEN:
        d = go[sk]
        ve = d["V"][-1] + d["E"][-1]
        print(f"  {sk:8s} n=9199: it={d['iteratif'][-1]:.1f} us, rek={d['rekursif'][-1]:.1f} us, "
              f"ns/(V+E) it={d['iteratif'][-1] * 1000 / ve:.2f} rek={d['rekursif'][-1] * 1000 / ve:.2f}, "
              f"kemiringan it={miring[(sk, 'iteratif')]:.3f} rek={miring[(sk, 'rekursif')]:.3f}, "
              f"Python/Go it={faktor[(sk, 'iteratif')]:.2f} rek={faktor[(sk, 'rekursif')]:.2f}")
        rg = d["rekursif"] / d["iteratif"]
        rp = py[sk]["rekursif"] / py[sk]["iteratif"]
        print(f"           rasio Go  : {' '.join(f'{x:.2f}' for x in rg)}")
        print(f"           rasio Py  : {' '.join(f'{x:.2f}' for x in rp)}")
        pil = py[sk]["n"] >= 1000
        vep = py[sk]["V"] + py[sk]["E"]
        print(f"           kemiringan Python it={kemiringan(vep[pil], py[sk]['iteratif'][pil])[0]:.3f} "
              f"rek={kemiringan(vep[pil], py[sk]['rekursif'][pil])[0]:.3f}")
    print(f"\nSelesai: {len(DIBUAT)} gambar (PDF + PNG).")


if __name__ == "__main__":
    main()

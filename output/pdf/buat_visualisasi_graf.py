"""Render data-verified graph figures for the LaTeX report."""

import csv
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
from matplotlib.lines import Line2D


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
ASSETS = HERE / "graf"
INK = "#202B32"
EDGE = "#78858B"
COLORS = ["#12665F", "#2F79B7", "#E2AF40", "#BA5470"]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11,
                     "text.color": INK, "pdf.fonttype": 42})


def load_graph():
    graph = nx.Graph()
    with (ROOT / "outputs" / "graph_edges.csv").open(newline="", encoding="utf-8-sig") as stream:
        for row in csv.DictReader(stream):
            graph.add_edge("R:" + row["restaurant_id"], row["delivery_vertex"])
    assert (len(graph), graph.number_of_edges(), nx.number_connected_components(graph)) == (3824, 3439, 388)
    return graph


def finish(fig, name):
    fig.savefig(ASSETS / (name + ".png"), dpi=220, facecolor="white")
    fig.savefig(ASSETS / (name + ".pdf"), facecolor="white")
    plt.close(fig)


def draw_graph(ax, graph, pos, labels, color_for, size=1000, fontsize=10):
    nx.draw_networkx_edges(graph, pos, ax=ax, edge_color=EDGE, width=1.7)
    for shape, nodes in (("s", [v for v in graph if str(v).startswith("R:")]),
                         ("o", [v for v in graph if not str(v).startswith("R:")])):
        nx.draw_networkx_nodes(graph, pos, nodelist=nodes, ax=ax,
                               node_shape=shape, node_size=size,
                               node_color=[color_for[v] for v in nodes],
                               edgecolors="white", linewidths=1.5)
    for v, (x, y) in pos.items():
        color = INK if color_for[v] == COLORS[2] else "white"
        ax.text(x, y, labels[v], ha="center", va="center", fontsize=fontsize,
                color=color, fontweight="bold")
    ax.axis("off")


def make_bfs(graph):
    source = "R:AGRRES07"
    component = graph.subgraph(nx.node_connected_component(graph, source)).copy()
    dist = dict(nx.single_source_shortest_path_length(component, source))
    layers = [sorted(v for v in component if dist[v] == k) for k in range(4)]
    assert [len(layer) for layer in layers] == [1, 4, 1, 4]
    assert [sum(component.degree(v) for v in layer) for layer in layers] == [4, 6, 6, 4]
    assert component.number_of_edges() == 10
    pos = {}
    for k, layer in enumerate(layers):
        ys = [0] if len(layer) == 1 else [1.5, .5, -.5, -1.5]
        pos.update({v: (k * 2, y) for v, y in zip(layer, ys)})
    destinations = layers[1] + layers[3]
    labels = {v: "D" + str(i + 1) for i, v in enumerate(destinations)}
    labels.update({source: "R07", "R:AGRRES08": "R08"})
    with (ASSETS / "label_simpul_agrres07.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["label_gambar", "simpul_asli", "level_bfs"])
        writer.writerows((labels[v], v, dist[v]) for layer in layers for v in layer)
    fig, ax = plt.subplots(figsize=(9.4, 4.5))
    fig.subplots_adjust(left=.06, right=.96, top=.92, bottom=.13)
    draw_graph(ax, component, pos, labels, {v: COLORS[dist[v]] for v in component}, size=1250)
    for k, layer in enumerate(layers):
        ax.text(k * 2, 2.2, "Level " + str(k), ha="center", fontweight="bold", fontsize=12)
        ax.text(k * 2, -2.15, f"{len(layer)} simpul", ha="center", fontsize=10)
    ax.set_xlim(-.8, 6.8)
    ax.set_ylim(-2.55, 2.6)
    legend = [Line2D([], [], marker="s", color="none", markerfacecolor=INK,
                     markersize=9, label="Restoran"),
              Line2D([], [], marker="o", color="none", markerfacecolor=INK,
                     markersize=9, label="Tujuan delivery")]
    fig.legend(handles=legend, loc="lower center", ncol=2, frameon=False, fontsize=10)
    finish(fig, "bfs_agrres07")
    return component


def make_shapes():
    n = 6
    star = nx.Graph()
    star.add_edges_from(("R:0", "D:" + str(i)) for i in range(1, n + 1))
    star_pos = {"R:0": (0, 0)}
    star_pos.update({"D:" + str(i): (math.cos(2 * math.pi * (i-1) / n),
                                    math.sin(2 * math.pi * (i-1) / n)) for i in range(1, n + 1)})
    chain_nodes = [("R:" if i % 2 == 0 else "D:") + str(i) for i in range(n + 1)]
    chain = nx.path_graph(chain_nodes)
    chain_pos = {v: (i * .78, 0) for i, v in enumerate(chain_nodes)}
    assert len(star) == len(chain) == 7
    assert star.number_of_edges() == chain.number_of_edges() == n
    assert max(nx.single_source_shortest_path_length(star, "R:0").values()) + 2 == 3
    assert max(nx.single_source_shortest_path_length(chain, "R:0").values()) + 2 == 8
    fig, (left, right) = plt.subplots(1, 2, figsize=(10, 3.6), gridspec_kw={"width_ratios": [1, 1.45]})
    fig.subplots_adjust(left=.04, right=.97, bottom=.22, top=.80, wspace=.14)
    draw_graph(left, star, star_pos, {v: "S" if v == "R:0" else v.replace(":", "") for v in star},
               {v: COLORS[0] if v == "R:0" else COLORS[1] for v in star}, size=720, fontsize=9)
    left.set_xlim(-1.45, 1.45)
    left.set_ylim(-1.3, 1.3)
    left.set_title("BINTANG", fontsize=12, fontweight="bold", pad=15)
    draw_graph(right, chain, chain_pos, {v: "S" if i == 0 else str(i) for i, v in enumerate(chain_nodes)},
               {v: COLORS[0] if i == 0 else COLORS[1] for i, v in enumerate(chain_nodes)}, size=650, fontsize=9)
    right.set_xlim(-.4, 5.1)
    right.set_ylim(-1, 1)
    right.set_title("RANTAI", fontsize=12, fontweight="bold", pad=15)
    for i, v in enumerate(chain_nodes):
        right.text(chain_pos[v][0], -.48, f"L{i}", ha="center", fontsize=9)
    fig.text(.23, .13, "$V=7$, $E=6$, $L=2$, $D=3$", ha="center", fontsize=11)
    fig.text(.72, .13, "$V=7$, $E=6$, $L=7$, $D=8$", ha="center", fontsize=11)
    fig.text(.5, .015, "S = sumber BFS    |    D mencakup satu panggilan kasus dasar (frontier kosong)",
             ha="center", fontsize=9)
    finish(fig, "graf_bintang_rantai")


def make_components(graph):
    roots = ["R:AGRRES07", "R:AGRRES05", "R:AURGRES010"]
    comps = [graph.subgraph(nx.node_connected_component(graph, root)).copy() for root in roots]
    assert [len(c) for c in comps] == [10, 5, 4]
    assert [c.number_of_edges() for c in comps] == [10, 4, 3]
    assert len(set().union(*(set(c) for c in comps))) == sum(map(len, comps))
    fig, axes = plt.subplots(1, 3, figsize=(9.4, 3.25), gridspec_kw={"width_ratios": [1.5, 1, 1]})
    fig.subplots_adjust(left=.04, right=.96, top=.75, bottom=.20, wspace=.25)
    for i, (ax, comp, root) in enumerate(zip(axes, comps, roots)):
        destinations = sorted(v for v in comp if v.startswith("D:"))
        restaurants = sorted(v for v in comp if v.startswith("R:"))
        pos = {}
        for x, vertices in ((0, restaurants), (1, destinations)):
            for j, v in enumerate(vertices):
                pos[v] = (x, 0 if len(vertices) == 1 else 2 - 4*j/(len(vertices)-1))
        nx.draw_networkx_edges(comp, pos, ax=ax, width=1.2, edge_color=EDGE)
        for shape, vertices in (("s", restaurants), ("o", destinations)):
            nx.draw_networkx_nodes(comp, pos, ax=ax, nodelist=vertices,
                                   node_shape=shape, node_color=COLORS[i],
                                   node_size=120, edgecolors="white", linewidths=.8)
        ax.axis("off")
        ax.set_xlim(-.6, 1.6)
        ax.set_ylim(-2.5, 2.5)
        ax.set_title(f"C{i+1}: {root[2:]}\nV = {len(comp)}, E = {comp.number_of_edges()}", fontsize=10, pad=15)
    fig.text(.5, .06, "Tiga komponen utuh yang dipilih dari 388 komponen dataset; tidak ada sisi antarkomponen.",
             ha="center", fontsize=9)
    finish(fig, "komponen_terhubung")


if __name__ == "__main__":
    ASSETS.mkdir(exist_ok=True)
    graph = load_graph()
    make_bfs(graph)
    make_shapes()
    make_components(graph)
    print("Verified dataset graph, BFS levels, synthetic examples, and three complete components.")
    print("Created 3 PNG figures, 3 vector PDF figures, and the node-label CSV in", ASSETS)

"""Reproduce the German BOS software notes' figures from code and saved data."""
from pathlib import Path
import os
import sys

os.environ.setdefault("MPLCONFIGDIR", "/tmp/bos-software-de-matplotlib")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(PROJECT_ROOT / "src"), str(PROJECT_ROOT / "scripts")]
from analyze import to_gray01
from bos.correlation import _ncc_scores
from bos.io import read_frame
from bos.synthetic import make_pair

FIGURES = Path(__file__).resolve().parent / "figures"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9,
    "axes.titlesize": 10, "axes.labelsize": 9,
    "xtick.labelsize": 9, "ytick.labelsize": 9,
    "legend.fontsize": 9, "figure.titlesize": 11,
    "pdf.fonttype": 42, "ps.fonttype": 42,
})


def save(figure, name):
    path = FIGURES / name
    figure.savefig(path, metadata={"Creator": "BOS software documentation / matplotlib"})
    plt.close(figure)
    print(f"Saved {path.relative_to(PROJECT_ROOT)} ({path.stat().st_size} bytes)")


def window_search():
    reference, measurement = make_pair((112, 128), 1.25, -0.2)
    top = left = 24
    window, radius = 40, 4
    template = reference[top:top + window, left:left + window]
    search = measurement[top-radius:top+window+radius, left-radius:left+window+radius]
    scores = _ncc_scores(template.astype(float), search.astype(float))
    peak_y, peak_x = np.unravel_index(np.argmax(scores), scores.shape)
    dx, dy = peak_x - radius, peak_y - radius
    assert template.shape == (40, 40) and search.shape == (48, 48)
    assert scores.shape == (9, 9)

    figure, axes = plt.subplots(1, 3, figsize=(6.6, 3.2), layout="constrained")
    axes[0].imshow(template, cmap="gray", vmin=0, vmax=1, interpolation="nearest")
    axes[0].set_title("Referenz (synthetisch)\n40 × 40 px")
    axes[1].imshow(
        search, cmap="gray", vmin=0, vmax=1, interpolation="nearest",
        extent=(-4.5, 43.5, 43.5, -4.5),
    )
    axes[1].add_patch(Rectangle((-.5, -.5), 40, 40, fill=False,
                               edgecolor="#e69f00", linewidth=1.5, linestyle="--"))
    axes[1].add_patch(Rectangle((dx-.5, dy-.5), 40, 40, fill=False,
                               edgecolor="#c00000", linewidth=1.2))
    axes[1].set_title("Suchbereich\n48 × 48 px; r = 4 px")
    for axis in axes[:2]:
        axis.set_xlabel("lokales x [px]")
        axis.set_ylabel("lokales y [px]")
    heat = axes[2].imshow(
        np.ma.masked_invalid(scores), cmap="viridis", vmin=-1, vmax=1,
        origin="upper", interpolation="nearest", extent=(-4.5, 4.5, 4.5, -4.5),
    )
    axes[2].plot(dx, dy, "rx", ms=9, mew=1.5)
    axes[2].set_title("ZNCC-Karte\n9 × 9 = 81 Positionen")
    axes[2].set_xticks([-4, -2, 0, 2, 4])
    axes[2].set_yticks([-4, -2, 0, 2, 4])
    axes[2].set_xlabel("Kandidat Δx [px]")
    axes[2].set_ylabel("Kandidat Δy [px]")
    figure.colorbar(heat, ax=axes[2], location="bottom", ticks=[-1, 0, 1],
                    label="ZNCC [1]", shrink=.85)
    figure.legend(handles=[
        Line2D([], [], color="#e69f00", ls="--", label="Referenzlage im Suchbereich"),
        Line2D([], [], color="#c00000", label="Bestes ganzzahliges Fenster"),
    ], loc="outside lower center", ncol=1, frameon=False)
    save(figure, "window_search.pdf")
    print(f"Window example: integer maximum u={dx}, v={dy}; peak={scores[peak_y,peak_x]:.6f}")


def subpixel():
    figure, axes = plt.subplots(1, 2, figsize=(6.6, 3.05), layout="constrained")
    figure.suptitle("Didaktisches Zahlenbeispiel: getrennte Parabeln für x und y")
    cases = (
        (axes[0], 1, np.array([.80, .95, .90]), "Horizontal", "u", .25),
        (axes[1], 0, np.array([.89, .95, .81]), "Vertikal", "v", -.20),
    )
    for axis, integer, scores, title, symbol, expected in cases:
        a = (scores[0] - 2*scores[1] + scores[2])/2
        b = (scores[2] - scores[0])/2
        offset = -b/(2*a)
        assert np.isclose(offset, expected)
        offsets = np.linspace(-1, 1, 201)
        axis.plot(integer+offsets, a*offsets**2+b*offsets+scores[1],
                  color="#0072b2", label="Parabel")
        axis.plot(integer+np.array([-1, 0, 1]), scores, "o", color="#222222",
                  label="Drei ZNCC-Werte", zorder=3)
        vertex = a*offset**2+b*offset+scores[1]
        axis.plot(integer+offset, vertex, "*", color="#d55e00", ms=12,
                  label=f"{symbol} = {integer+offset:.2f} px".replace(".", ","), zorder=4)
        axis.axvline(integer, color="#888888", ls="--", lw=.8)
        axis.axvline(integer+offset, color="#d55e00", ls=":", lw=.9)
        for x, value in zip(integer+np.array([-1, 0, 1]), scores):
            axis.annotate(f"{value:.2f}".replace(".", ","), (x,value),
                          xytext=(0, -15), textcoords="offset points", ha="center", fontsize=9)
        axis.set_title(f"{title}: Ganzzahlwert {integer} px")
        axis.set_xlabel(f"Verschiebung {symbol} [px]")
        axis.set_ylabel("ZNCC [1]")
        axis.set_xticks(integer+np.array([-1, 0, 1]))
        axis.set_ylim(.75, .985)
        axis.grid(alpha=.2)
        axis.legend(loc="lower center", framealpha=.95)
    save(figure, "subpixel.pdf")


def result_maps(name, raw_name, title, limit, output):
    image, _ = read_frame(PROJECT_ROOT / "data/raw" / raw_name / "moving")
    measurement = to_gray01(np.ascontiguousarray(np.rot90(image, k=-1)))
    with np.load(PROJECT_ROOT / "results/reference_comparison_2026-12-03" / name /
                 "measurement_field.npz", allow_pickle=False) as archive:
        field = {key: archive[key] for key in archive.files}
    x, y, u, v = (field[key] for key in ("x_px", "y_px", "u_px", "v_px"))
    valid = field["valid"] & np.isfinite(u) & np.isfinite(v)
    dx, dy = x[0, 1]-x[0, 0], y[1, 0]-y[0, 0]
    extent = (x.min()-dx/2, x.max()+dx/2, y.max()+dy/2, y.min()-dy/2)
    figure, axes = plt.subplots(1, 3, figsize=(6.6, 4.25),
                                sharex=True, sharey=True, layout="constrained")
    figure.suptitle(title)
    axes[0].imshow(measurement, cmap="gray", vmin=0, vmax=1,
                   origin="upper", interpolation="nearest")
    axes[0].set_title("Messbild")
    cmap = plt.get_cmap("RdBu_r").with_extremes(bad="#d1d5db")
    norm = Normalize(-limit, limit)
    for axis, values, label in zip(axes[1:], (u,v), ("u: horizontal", "v: vertikal")):
        heat = axis.imshow(np.ma.array(values, mask=~valid), cmap=cmap,
                           norm=norm, origin="upper", interpolation="nearest", extent=extent)
        axis.set_title(label)
    height, width = measurement.shape
    for axis in axes:
        axis.set_xlim(-.5, width-.5)
        axis.set_ylim(height-.5, -.5)
        axis.set_xlabel("x [px]")
        axis.set_xticks([0, 500, 1000])
        axis.set_yticks([0, 400, 800, 1200, 1600])
    axes[0].set_ylabel("y [px]")
    figure.colorbar(heat, ax=list(axes), location="bottom", ticks=[-limit,0,limit],
                    label="Verschiebung u, v [px]; grau = ungültig", shrink=.8, extend="both")
    save(figure, output)
    print(f"{output}: shape={measurement.shape}, valid={valid.sum()}/{valid.size}, limits=±{limit} px")


def timeline():
    times = np.array([.17, .37, .57])
    output_times = np.array([0, .2, .4, .6])
    selected = np.maximum(0, np.searchsorted(times, output_times, side="right")-1)
    np.testing.assert_array_equal(selected, [0,0,1,2])
    colors = ["#0072b2", "#d55e00", "#009e73"]
    figure, axis = plt.subplots(figsize=(6.6, 2.65), layout="constrained")
    axis.set_title("Illustrative Zeitachse: Aufnahmezeit und Ausgabezeit getrennt", pad=14)
    axis.hlines(1.0, 0, .64, color="#888888", lw=1)
    axis.hlines(0.0, 0, .64, color="#888888", lw=1)
    for i, (time, color) in enumerate(zip(times, colors)):
        axis.scatter([time], [1], s=55, color=color, zorder=4)
        axis.annotate(f"M{i}\n{time:.2f} s".replace(".", ","),
                      (time,1), xytext=(0,9), textcoords="offset points", ha="center", fontsize=9)
    for time, index in zip(output_times, selected):
        axis.scatter([time], [0], marker="s", s=55, color=colors[index], zorder=4)
        axis.annotate(f"M{index}", (time,0), xytext=(0,-18),
                      textcoords="offset points", ha="center", color=colors[index], fontsize=10)
        axis.annotate("", xy=(time,.08), xytext=(times[index],.91),
                      arrowprops={"arrowstyle":"->", "color":colors[index], "lw":1.0,
                                  "linestyle":":" if time < times[0] else "-"})
    axis.set_yticks([0,1], ["MP4-Ausgabe\n5 fps", "Messbilder\nmit Zeitstempel"])
    axis.tick_params(axis="y", length=0)
    axis.set_xticks([0,.17,.2,.37,.4,.57,.6])
    axis.set_xticklabels(["0", "0,17", "0,20", "0,37", "0,40", "0,57", "0,60"], rotation=35)
    axis.set_xlabel("Relative Zeit [s]")
    axis.set_xlim(-.02,.65)
    axis.set_ylim(-.55,1.6)
    for spine in ("top","left","right"):
        axis.spines[spine].set_visible(False)
    axis.text(.01, .43, "Vor dem ersten Messzeitpunkt:\nCode zeigt bereits M0.",
              fontsize=9, bbox={"facecolor":"white", "edgecolor":"#cccccc", "alpha":.95})
    save(figure, "timeline.pdf")


def main():
    FIGURES.mkdir(parents=True, exist_ok=True)
    window_search()
    subpixel()
    result_maps("heated_f4_5ms_04", "heated_f4_5ms_04", "Kerzenversuch 04: reale Messung", 1, "candle.pdf")
    result_maps("hairdryer_f4_5ms_01_limit_2px", "hairdryer_f4_5ms_01",
                "Föhn-Einzelaufnahme 01: reale Messung", 2, "hairdryer.pdf")
    timeline()


if __name__ == "__main__":
    main()

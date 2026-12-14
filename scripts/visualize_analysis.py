"""Compare reference self-correlation and measurement BOS results in one figure."""
import argparse
import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import Normalize
from matplotlib.patches import Patch

from analyze import to_gray01
from bos.correlation import estimate_pair
from bos.io import read_frame


def estimate_fields(reference, measurement, window_px=40):
    """Run the same estimator for the self-check and the measurement."""
    fields = []
    for image in (reference, measurement):
        field = estimate_pair(
            reference, image, window_px=window_px, step_px=window_px // 2,
        )
        field["magnitude_px"] = np.hypot(field["u_px"], field["v_px"])
        fields.append(field)
    return tuple(fields)


def plot_analysis(
    reference, measurement, reference_field, measurement_field, *,
    arrow_scale=40, stride=3, limit_px=1, step_px=20, title="BOS analysis",
):
    """Use identical spatial, intensity, displacement and arrow scales in both rows."""
    figure, axes = plt.subplots(
        2, 4, figsize=(18, 13), sharex=True, sharey=True, layout="constrained",
    )
    component_norm = Normalize(-limit_px, limit_px)
    magnitude_norm = Normalize(0, limit_px)
    component_cmap = plt.get_cmap("RdBu_r").with_extremes(bad="#d1d5db")
    magnitude_cmap = plt.get_cmap("Blues").with_extremes(bad="#d1d5db")

    figure.suptitle(
        f"{title}\nReference self-check and measurement | "
        f"arrow lengths ×{arrow_scale:g}", fontsize=15,
    )
    image_titles = (
        "Reference image\nSelf-check: reference → reference",
        "Measurement image\nComparison: reference → measurement",
    )
    column_titles = (
        "Horizontal displacement u (+right)",
        "Vertical displacement v (+down)",
        "Displacement vectors + magnitude",
    )
    for row, (image, field) in enumerate(zip(
        (reference, measurement), (reference_field, measurement_field),
    )):
        image_plot = axes[row, 0].imshow(
            image, cmap="gray", vmin=0, vmax=1, origin="upper",
            interpolation="nearest",
        )
        axes[row, 0].set_title(image_titles[row], fontsize=11)
        x, y, u, v = (field[key] for key in ("x_px", "y_px", "u_px", "v_px"))
        valid = field["valid"] & np.isfinite(u) & np.isfinite(v)
        # Extend grid centres by half a cell; keep the full image coordinates.
        dx = float(x[0, 1] - x[0, 0]) if x.shape[1] > 1 else step_px
        dy = float(y[1, 0] - y[0, 0]) if y.shape[0] > 1 else step_px
        extent = (x.min() - dx / 2, x.max() + dx / 2,
                  y.max() + dy / 2, y.min() - dy / 2)
        for column, component in ((1, u), (2, v)):
            component_plot = axes[row, column].imshow(
                np.ma.array(component, mask=~valid), cmap=component_cmap,
                norm=component_norm, origin="upper", interpolation="nearest",
                extent=extent,
            )

        # Both vector fields use the reference as their coordinate background.
        axes[row, 3].imshow(reference, cmap="gray", vmin=0, vmax=1, origin="upper")
        magnitude_plot = axes[row, 3].imshow(
            np.ma.array(np.hypot(u, v), mask=~valid), cmap=magnitude_cmap,
            norm=magnitude_norm, origin="upper", interpolation="nearest",
            extent=extent, alpha=0.8,
        )
        sampled = np.s_[::stride, ::stride]
        shown = valid[sampled]
        arrows = axes[row, 3].quiver(
            x[sampled][shown], y[sampled][shown],
            u[sampled][shown], v[sampled][shown],
            color="#b45309", angles="xy", scale_units="xy", scale=1 / arrow_scale,
            width=0.004, minlength=0, pivot="tail",
        )
        axes[row, 3].quiverkey(
            arrows, 0.22, 0.05, 1, "1 px displacement",
            labelpos="N", coordinates="axes",
        )
        for column, column_title in enumerate(column_titles, start=1):
            axes[row, column].set_title(column_title, fontsize=11)
        axes[row, 3].text(
            0.98, 0.98, f"Valid: {valid.sum()}/{valid.size} ({valid.mean():.1%})",
            transform=axes[row, 3].transAxes, ha="right", va="top", fontsize=9,
            bbox={"facecolor": "white", "alpha": 0.85, "edgecolor": "none"},
        )
        if not shown.any():
            message = "No valid vectors" if not valid.any() else "No valid vectors at this stride"
            axes[row, 3].text(
                0.5, 0.5, message, transform=axes[row, 3].transAxes, ha="center",
                bbox={"facecolor": "white", "alpha": 0.85, "edgecolor": "none"},
            )

    height, width = reference.shape
    for axis in axes.flat:
        axis.set_xlim(-0.5, width - 0.5)
        axis.set_ylim(height - 0.5, -0.5)
        axis.set_xlabel("x [px]")
        axis.set_ylabel("y [px]")
        axis.tick_params(labelbottom=True, labelleft=True)

    for column, artist, label in (
        (0, image_plot, "Normalized intensity [1]"),
        (1, component_plot, "Horizontal displacement u [px]"),
        (2, component_plot, "Vertical displacement v [px]"),
        (3, magnitude_plot, "Displacement magnitude |d| [px]"),
    ):
        colorbar = figure.colorbar(
            artist, ax=list(axes[:, column]), location="bottom",
            shrink=0.95, label=label,
            extend="neither" if column == 0 else "both" if column < 3 else "max",
        )
        if column in (1, 2):
            colorbar.set_ticks(np.linspace(-limit_px, limit_px, 5))
    figure.legend(
        handles=[Patch(facecolor="#d1d5db", label="Rejected correlation cells")],
        loc="outside lower center", frameon=False,
    )
    return figure


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("measurement", type=Path)
    parser.add_argument("--rotate-cw", type=int, choices=(0, 90, 180, 270), default=0)
    parser.add_argument("--window", type=int, choices=(32, 40, 52), default=40)
    parser.add_argument("--arrow-scale", type=float, default=40)
    parser.add_argument("--stride", type=int, default=3)
    parser.add_argument("--limit-px", type=float, default=1)
    parser.add_argument("--title", default="BOS analysis")
    parser.add_argument(
        "--output-dir", type=Path,
        help="New directory for analysis.png, both fields and analysis.json; otherwise display.",
    )
    args = parser.parse_args()
    if args.stride < 1:
        parser.error("--stride must be at least 1.")
    if not all(np.isfinite(value) and value > 0 for value in (args.arrow_scale, args.limit_px)):
        parser.error("--arrow-scale and --limit-px must be finite and positive.")
    if args.output_dir is not None and args.output_dir.exists():
        parser.error(f"Output directory already exists: {args.output_dir}")

    figure = None
    try:
        images = []
        for folder in (args.reference, args.measurement):
            rgb, _ = read_frame(folder)
            rotated = np.ascontiguousarray(np.rot90(rgb, k=-(args.rotate_cw // 90)))
            images.append(to_gray01(rotated))
        reference_field, measurement_field = estimate_fields(*images, window_px=args.window)
        if args.output_dir is not None:
            plt.switch_backend("Agg")
        figure = plot_analysis(
            *images, reference_field, measurement_field,
            arrow_scale=args.arrow_scale, stride=args.stride, limit_px=args.limit_px,
            step_px=args.window // 2, title=args.title,
        )
        if args.output_dir is None:
            plt.show()
        else:
            args.output_dir.mkdir(parents=True, exist_ok=False)
            with (args.output_dir / "analysis.png").open("xb") as output_file:
                figure.savefig(output_file, format="png", dpi=200)
            for name, field in (("reference", reference_field), ("measurement", measurement_field)):
                with (args.output_dir / f"{name}_field.npz").open("xb") as output_file:
                    np.savez_compressed(output_file, **field)
            settings = {
                "reference": str(args.reference.resolve()),
                "measurement": str(args.measurement.resolve()),
                "reference_comparison": "reference -> reference (self-correlation)",
                "measurement_comparison": "reference -> measurement",
                "rotation_clockwise_deg": args.rotate_cw,
                "window_px": args.window, "step_px": args.window // 2,
                "search_radius_px": 4,
                "component_limits_px": [-args.limit_px, args.limit_px],
                "magnitude_limits_px": [0, args.limit_px],
                "arrow_scale": args.arrow_scale, "stride": args.stride,
                "coordinate_unit": "px", "displacement_unit": "px",
                "intensity_unit": "1 (dimensionless)",
                "title": args.title,
            }
            with (args.output_dir / "analysis.json").open("x", encoding="utf-8") as output_file:
                json.dump(settings, output_file, indent=2)
                output_file.write("\n")
            print(f"Saved analysis figure, fields and settings to {args.output_dir}")
    except (OSError, ValueError) as error:
        print(f"Visualization failed: {error}", file=sys.stderr)
        return 1
    finally:
        if figure is not None:
            plt.close(figure)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

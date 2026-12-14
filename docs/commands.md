# BOS Python commands

For the normal experiment, use [the two shortcuts](../README.md). These commands
show the individual steps for changing settings or making additional plots.
Run each section in the same Bash terminal from the project root.

```bash
source .venv/bin/activate
export PYTHONPATH="$PWD/src"
```

## Photo and displacement maps

Use a fresh name for each capture. Press Enter once with the heat gun off and
again with steady warm air. Both images are saved after the second capture.
For a baseline with two independent cold images, omit `--heated` and leave the
heat gun off.

```bash
PAIR=data/raw/heat_gun_01
python scripts/capture.py "$PAIR" --exposure-ms 5 --gain 0 --heated
```

To process a saved pair, set `PAIR` to its directory and start here.
Choose a new output directory. Remove `--rotate-cw 90` for upright images.

```bash
OUT=results/heat_gun_01
python scripts/visualize_analysis.py "$PAIR/reference" "$PAIR/moving" \
    --rotate-cw 90 --window 40 --limit-px 2 --output-dir "$OUT"
```

The output includes `analysis.png`, `analysis.json`, `reference_field.npz`
(reference compared with itself) and `measurement_field.npz` (second image
compared with the reference). The following command plots correlation quality.

```bash
python scripts/visualize_quality.py "$OUT/measurement_field.npz" --output "$OUT/quality.png"
```

## Video

Use the same two Enter prompts. Wait for recording to finish before processing.
A 10 s recording at 5 fps takes about 290 MB for RGB8 TIFFs at 1600 × 1200 px.

```bash
SEQ=data/raw/heat_gun_video_01
python scripts/bos_video.py record "$SEQ" --seconds 10 --fps 5 --exposure-ms 5 --gain 0
```

```bash
python scripts/bos_video.py process "$SEQ" results/heat_gun_video_01 \
    --rotate-cw 90 --window 40 --component u --limit-px 2 --fps 5
```

The output contains `bos.mp4`, `processing.json` and a field for each measured
frame under `fields/`. Select `--component v` for vertical displacement. Playback
uses recorded timestamps and holds the previous sample between measurements.
Rounding to a whole video frame can extend a 10 s recording to 10.2 s at 5 fps.

## Additional plots for the same photo pair

These examples reuse `PAIR` and `OUT` above. Create rotated copies once so that
the input images and the saved field use the same coordinates. For an upright
camera, use `VIEW="$PAIR"` and skip the rotation command.

```bash
VIEW="$OUT/upright"
python scripts/rotate_pair.py "$PAIR" "$VIEW"
REF="$VIEW/reference"
MOV="$VIEW/moving"
python scripts/visualize.py "$REF" "$MOV" --output "$OUT/intensity_difference.png"
python scripts/visualize_correaltion.py "$REF" "$MOV" --output-dir "$OUT"
python scripts/visualize_correaltion.py "$REF" "$MOV" --subpixel --output-dir "$OUT"
python scripts/visualoze_vectors.py "$REF" "$OUT/measurement_field.npz" --stride 3 --output "$OUT/arrows.png"
python scripts/visualize_vectors.py "$REF" "$MOV" --output "$OUT/pair_vectors.png"
```

The two unusual script spellings match the existing filenames. The first plot
shows a brightness difference. The next two commands illustrate the search
window, normalized cross-correlation and subpixel fit. The final two show vectors.
For a field and median values without plots, run `python scripts/analyze.py "$REF" "$MOV"`.

## Reading a field

- `x_px` and `y_px` locate the window centres. The default 40 px windows have a
  20 px step and a 4 px search radius. Peaks on the search boundary are rejected.
- `u_px` increases rightwards, `v_px` downwards. `magnitude_px` is their Euclidean
  length. Display limits and arrow magnification leave these arrays unchanged.
- `ncc_peak` measures match strength. `peak_margin` gives the separation from
  the next distinct peak, when one exists. Use `valid` to select accepted vectors.
  Rejected displacement values are NaN. Video fields include `time_s`.

## Optional validation

`./bos check` runs the known-shift checks and unit tests without a camera.
The known-shift checks require ≥90% valid vectors and ≤0.10 px RMSE in five cases.
For a parameter sweep with noise, use `python scripts/validate.py --sweep --noise-std 0.01`.
It writes `sweep.csv` under a new directory in `data/checks/`.

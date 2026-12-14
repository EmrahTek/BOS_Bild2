from contextlib import redirect_stderr
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from analyze import to_gray01
from bos.correlation import estimate_pair
from bos.io import write_frame
from bos.synthetic import make_pair
from visualize_analysis import estimate_fields, main, plot_analysis


class AnalysisComparisonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reference, cls.measurement = make_pair((96, 112), 1, -0.5)

    def test_reference_self_check_and_measurement_use_the_same_estimator(self):
        reference_field, measurement_field = estimate_fields(self.reference, self.measurement)
        expected = estimate_pair(self.reference, self.reference)
        for key, value in expected.items():
            np.testing.assert_array_equal(reference_field[key], value)
        valid = measurement_field["valid"]
        self.assertGreater(valid.mean(), 0.9)
        self.assertAlmostEqual(float(np.median(measurement_field["u_px"][valid])), 1, delta=0.1)
        self.assertAlmostEqual(float(np.median(measurement_field["v_px"][valid])), -0.5, delta=0.1)

    def test_shared_scales_units_and_rejected_vectors(self):
        fields = estimate_fields(self.reference, self.measurement)
        # A finite rejected estimate must still be masked and omitted from arrows.
        fields[1]["valid"][0, 0] = False
        figure = plot_analysis(self.reference, self.measurement, *fields, stride=1)
        try:
            top, bottom = figure.axes[:4], figure.axes[4:8]
            for column in (1, 2, 3):
                self.assertIs(top[column].images[-1].norm, bottom[column].images[-1].norm)
                self.assertEqual(top[column].images[-1].get_extent(), bottom[column].images[-1].get_extent())
            self.assertTrue(bottom[1].images[0].get_array().mask[0, 0])
            self.assertEqual(bottom[3].collections[0].U.size, fields[1]["valid"].sum())
            for axis in (*top, *bottom):
                self.assertEqual(axis.get_xlabel(), "x [px]")
                self.assertEqual(axis.get_ylabel(), "y [px]")
            labels = [axis.get_xlabel() for axis in figure.axes[8:]]
            self.assertEqual(len(labels), 4)
            self.assertIn("Normalized intensity [1]", labels)
            self.assertEqual(sum("[px]" in label for label in labels), 3)
            figure.canvas.draw()
        finally:
            plt.close(figure)
        for field in fields:
            field["valid"][:] = False
        figure = plot_analysis(self.reference, self.measurement, *fields)
        try:
            figure.canvas.draw()
            self.assertIn("No valid vectors", [text.get_text() for text in figure.axes[3].texts])
        finally:
            plt.close(figure)

    def test_export_recomputes_rotated_fields_and_preserves_existing_output(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            images = []
            for name, image in (("reference", self.reference), ("moving", self.measurement)):
                frame_dir = root / name
                frame_dir.mkdir()
                rgb = np.repeat(np.rint(image[..., None] * 255).astype(np.uint8), 3, axis=2)
                write_frame(frame_dir, rgb, source="synthetic_bos", timestamp_utc=None)
                images.append(to_gray01(np.rot90(rgb, k=-1)))
            output = root / "output"
            argv = ["visualize_analysis.py", str(root / "reference"), str(root / "moving"),
                    "--rotate-cw", "90", "--output-dir", str(output)]
            with patch("sys.argv", argv):
                self.assertEqual(main(), 0)
            self.assertGreater((output / "analysis.png").stat().st_size, 0)
            for name, expected in zip(("reference", "measurement"), estimate_fields(*images)):
                with np.load(output / f"{name}_field.npz") as saved:
                    for key, value in expected.items():
                        np.testing.assert_array_equal(saved[key], value)
            settings = json.loads((output / "analysis.json").read_text())
            self.assertEqual(settings["rotation_clockwise_deg"], 90)
            self.assertEqual(settings["displacement_unit"], "px")
            before = {p.name: p.read_bytes() for p in output.iterdir()}
            with patch("sys.argv", argv), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main()
            self.assertEqual(before, {p.name: p.read_bytes() for p in output.iterdir()})


if __name__ == "__main__":
    unittest.main()

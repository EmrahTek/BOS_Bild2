"""Check video processing without a camera or archived measurements."""
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

from bos.correlation import estimate_pair, field_extent
from bos.io import write_frame
from bos.synthetic import make_pair
from bos_video import main


class VideoTests(unittest.TestCase):
    def test_grid_leaves_the_unmeasured_border_empty(self):
        reference, moving = make_pair((96, 112), 1, 0)
        field = estimate_pair(reference, moving)
        # Centres start at 23.5 px. Each cell extends 10 px on either side.
        self.assertEqual(field_extent(field, 20), (13.5, 93.5, 73.5, 13.5))

    @unittest.skipUnless(shutil.which("ffmpeg"), "MP4 export requires FFmpeg")
    def test_video_uses_one_cold_reference_and_rotates_both_frames(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            reference, moving = make_pair((96, 112), 1, 0)
            # The same warm image twice must give the same nonzero displacement.
            for name, frame in (("reference", reference), ("frames/0", moving), ("frames/1", moving)):
                path = root / name
                path.mkdir(parents=True)
                gray = np.rint(frame * 255).astype(np.uint8)
                rgb = np.repeat(gray[:, :, None], 3, axis=2)
                write_frame(path, rgb, source="synthetic_bos", timestamp_utc=None)

            metadata = {
                "complete": True, "elapsed_seconds": 0.4,
                "frames": [{"path": "frames/0", "time_s": 0.0},
                           {"path": "frames/1", "time_s": 0.2}],
            }
            (root / "sequence.json").write_text(json.dumps(metadata))
            output = root / "output"
            argv = ["bos_video.py", "process", str(root), str(output),
                    "--rotate-cw", "90", "--fps", "5"]
            with patch("sys.argv", argv):
                self.assertEqual(main(), 0)
            self.assertGreater((output / "bos.mp4").stat().st_size, 0)
            for index, frame in enumerate(metadata["frames"]):
                with np.load(output / "fields" / f"{index:06d}.npz") as field:
                    self.assertEqual(float(field["time_s"]), frame["time_s"])
                    self.assertAlmostEqual(float(np.nanmedian(field["u_px"])), 0, delta=0.1)
                    self.assertAlmostEqual(float(np.nanmedian(field["v_px"])), 1, delta=0.1)

"""Generate dot patterns with a known displacement for testing the BOS estimator."""
import numpy as np
from scipy.ndimage import fourier_shift, gaussian_filter, shift

OVERSAMPLING = 8
PADDING_PX = 12
DOT_SIGMA_PX = 1.25


def downsample(image: np.ndarray, height: int, width: int) -> np.ndarray:
    """Average each 8 × 8 block into one camera pixel."""
    scale = OVERSAMPLING
    if image.shape != (height * scale, width * scale):
        raise ValueError("Image shape does not match the requested resolution.")
    blocks = image.reshape(height, scale, width, scale)
    return blocks.mean(axis=(1, 3))


def make_pair(
    shape: tuple[int, int],
    u_px: float,
    v_px: float,
    *,
    seed: int = 42,
    method: str = "oversampled",
    noise_std: float = 0.0,
) -> tuple[np.ndarray, np.ndarray]:
    """Create a reference and a shifted image. Positive u points right, v down."""
    height, width = shape
    if height < 1 or width < 1:
        raise ValueError("Image dimensions must be positive.")
    if not np.isfinite([u_px, v_px]).all():
        raise ValueError("Displacements must be finite.")
    if abs(u_px) > 8 or abs(v_px) > 8:
        raise ValueError("Maximum displacement is 8 pixels.")
    if not np.isfinite(noise_std) or noise_std < 0:
        raise ValueError("Noise standard deviation must be finite and non-negative.")
    if method not in ("oversampled", "fourier"):
        raise ValueError(f"Unknown method: {method}")

    # Draw the pattern on a finer grid with a border for the shift.
    rng = np.random.default_rng(seed)
    pad = PADDING_PX
    scale = OVERSAMPLING
    rows, cols = height + 2 * pad, width + 2 * pad
    dots = np.zeros((rows * scale, cols * scale), dtype=np.float32)
    count = max(1, rows * cols // 45)
    y = rng.integers(0, dots.shape[0], size=count)
    x = rng.integers(0, dots.shape[1], size=count)
    dots[y, x] = 1.0
    darkness = gaussian_filter(dots, sigma=DOT_SIGMA_PX * scale, mode="constant")
    pattern = 0.85 - 0.65 * darkness / darkness.max()
    reference = downsample(pattern, rows, cols)

    # SciPy expects (row, column), so v comes before u.
    if method == "oversampled":
        shifted = shift(pattern, (v_px * scale, u_px * scale),
                        order=1, mode="constant", cval=0.85)
        moving = downsample(shifted, rows, cols)
    else:
        spectrum = np.fft.fft2(reference)
        shifted_spectrum = fourier_shift(spectrum, (v_px, u_px))
        moving = np.fft.ifft2(shifted_spectrum).real

    # Discard the border and add independent noise to the two images.
    reference = reference[pad:-pad, pad:-pad] + rng.normal(0, noise_std, shape)
    moving = moving[pad:-pad, pad:-pad] + rng.normal(0, noise_std, shape)
    return (np.clip(reference, 0, 1).astype(np.float32),
            np.clip(moving, 0, 1).astype(np.float32))

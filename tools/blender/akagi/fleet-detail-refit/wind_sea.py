"""Build the seamless slope and slope-variance texture used by the web ocean."""
from pathlib import Path

import numpy as np
from PIL import Image


def wind_sea(size=512):
    rng = np.random.default_rng(19420604)
    noise = np.fft.fft2(rng.standard_normal((size, size)))
    cycles = np.fft.fftfreq(size) * size
    kx, ky = np.meshgrid(cycles, cycles)
    k2 = np.maximum(kx*kx + ky*ky, 1)
    # A spread of wavelengths and headings around the wind, with little energy
    # at the tile scale or above the texture's useful spatial resolution.
    direction = .05 + .95 * (kx*kx/k2)**3
    energy = direction * np.exp(-144/k2 - k2/2704) / k2**2
    height = noise * np.sqrt(energy)
    sx = np.fft.ifft2(1j*kx*height).real
    sy = np.fft.ifft2(1j*ky*height).real
    rms = np.sqrt(np.mean(sx*sx + sy*sy))
    sx, sy = np.clip(sx/rms, -3.5, 3.5), np.clip(sy/rms, -3.5, 3.5)
    # Averaging the third channel in each mip preserves unresolved slope energy.
    rgb = np.stack((.5+sx/7, .5+sy/7, (sx*sx+sy*sy)/16), axis=-1)
    return Image.fromarray(np.rint(np.clip(rgb[::-1], 0, 1)*255).astype(np.uint8))


if __name__ == "__main__":
    output = Path(__file__).resolve().parents[4] / "runtime/fleet/wind-sea.webp"
    wind_sea().save(output, lossless=True, method=6)

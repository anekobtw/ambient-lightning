import numpy as np
import subprocess

SATURATION_BOOST = 2.0
GRAY_SUPPRESSION = 0.2  # Lower = more aggressive gray suppression
MAX_OUTPUT = 255

def get_rgb(pixels):
    # Extract channels
    r = pixels[:, 0]
    g = pixels[:, 1]
    b = pixels[:, 2]

    # Calculate saturation per pixel
    max_rgb = np.maximum(np.maximum(r, g), b)
    min_rgb = np.minimum(np.minimum(r, g), b)
    saturation = (max_rgb - min_rgb) / (max_rgb + 0.001)

    # Take only top 30% most saturated pixels (remove dull background)
    threshold = np.percentile(saturation, 70)
    mask = saturation > threshold

    if np.sum(mask) > 100:  # Only apply if we have enough pixels
        r = r[mask]
        g = g[mask]
        b = b[mask]
        saturation = saturation[mask]

    # Weight by saturation (higher weight for more colorful pixels)
    saturation_weight = saturation ** GRAY_SUPPRESSION

    # Calculate weighted average
    mean_r = np.average(r, weights=saturation_weight)
    mean_g = np.average(g, weights=saturation_weight)
    mean_b = np.average(b, weights=saturation_weight)

    # Boost saturation of final color
    rgb = np.array([mean_r, mean_g, mean_b])
    gray = np.mean(rgb)
    rgb = gray + (rgb - gray) * SATURATION_BOOST

    # Clip and return
    rgb = np.clip(rgb, 0, MAX_OUTPUT)
    return tuple(rgb.astype(int))

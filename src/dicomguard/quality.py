import numpy as np

GAP_TOLERANCE = 0.10        # a spacing more than 10% above the median counts as a gap
MIN_CONTRAST_RANGE = 50.0   # minimum 1st-to-99th percentile range, in rescaled pixel units
MIN_RANGE_TO_NOISE = 8.0    # pure noise scores about 4.7 on this ratio


def slice_position(ds):
    """Position of a slice along the scan axis, from Image Position and Orientation (Patient)."""
    orientation = [float(v) for v in ds.ImageOrientationPatient]
    normal = np.cross(orientation[:3], orientation[3:])
    return float(np.dot([float(v) for v in ds.ImagePositionPatient], normal))


def check_slice_spacing(positions, tolerance=GAP_TOLERANCE):
    ordered = np.sort(np.asarray(positions, dtype=float))
    if len(ordered) < 2:
        return {"slices": int(len(ordered)), "median_spacing": None,
                "gaps": [], "duplicates": 0, "ok": True}
    steps = np.diff(ordered)
    duplicates = int(np.sum(steps < 1e-6))
    real_steps = steps[steps >= 1e-6]
    if len(real_steps) == 0:
        return {"slices": int(len(ordered)), "median_spacing": None,
                "gaps": [], "duplicates": duplicates, "ok": False}
    spacing = float(np.median(real_steps))
    gaps = []
    for i, step in enumerate(steps):
        if step > spacing * (1 + tolerance):
            gaps.append({"after": float(ordered[i]),
                         "missing": max(int(round(step / spacing)) - 1, 0)})
    return {"slices": int(len(ordered)), "median_spacing": spacing,
            "gaps": gaps, "duplicates": duplicates,
            "ok": not gaps and duplicates == 0}


def rescaled_pixels(ds):
    slope = float(ds.get("RescaleSlope", 1))
    intercept = float(ds.get("RescaleIntercept", 0))
    return ds.pixel_array.astype(float) * slope + intercept


def contrast_range(pixels):
    low, high = np.percentile(pixels, [1, 99])
    return float(high - low)


def check_contrast(pixels, minimum=MIN_CONTRAST_RANGE):
    value = contrast_range(pixels)
    return {"contrast_range": value, "ok": value >= minimum}


def estimate_noise(pixels):
    """Immerkaer's fast noise estimate for a 2-D image (Computer Vision and Image
    Understanding 64(2), 1996)."""
    image = np.asarray(pixels, dtype=float)
    if image.ndim != 2 or min(image.shape) < 3:
        raise ValueError("a 2-D image of at least 3 x 3 pixels is needed")
    laplace = (image[:-2, :-2] - 2 * image[:-2, 1:-1] + image[:-2, 2:]
               - 2 * image[1:-1, :-2] + 4 * image[1:-1, 1:-1] - 2 * image[1:-1, 2:]
               + image[2:, :-2] - 2 * image[2:, 1:-1] + image[2:, 2:])
    return float(np.sqrt(np.pi / 2) * np.mean(np.abs(laplace)) / 6)


def check_noise(pixels, minimum=MIN_RANGE_TO_NOISE):
    sigma = estimate_noise(pixels)
    value = contrast_range(pixels)
    ratio = None if sigma < 1e-9 else value / sigma
    return {"noise": sigma, "range_to_noise": ratio,
            "ok": ratio is None or ratio >= minimum}
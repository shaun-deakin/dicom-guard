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

def assess_image(ds):
    """Contrast and noise checks for an image dataset, or None if it has no pixel data."""
    if "PixelData" not in ds:
        return None
    pixels = rescaled_pixels(ds)
    if pixels.ndim != 2:
        return {"error": "only single-frame greyscale images are checked"}
    return {"contrast": check_contrast(pixels), "noise": check_noise(pixels)}


def describe_image(ds):
    """What the batch report records about one anonymized image. Never raises."""
    series_uid = ds.get("SeriesInstanceUID")
    try:
        position = slice_position(ds)
    except (AttributeError, TypeError, ValueError):
        position = None
    try:
        quality = assess_image(ds)
    except Exception as error:
        quality = {"error": f"{type(error).__name__}: {str(error)[:200]}"}
    return {"series_uid": str(series_uid) if series_uid else None,
            "slice_position": position,
            "quality": quality}


def check_series(results):
    positions = {}
    for entry in results:
        uid = entry.get("series_uid")
        position = entry.get("slice_position")
        if entry.get("status") == "ok" and uid is not None and position is not None:
            positions.setdefault(uid, []).append(position)
    return [{"series_uid": uid, **check_slice_spacing(values)}
            for uid, values in sorted(positions.items())]


def summarize_quality(results, series):
    flagged = 0
    not_checked = 0
    for entry in results:
        if entry.get("status") != "ok":
            continue
        quality = entry.get("quality")
        if not quality or "error" in quality:
            not_checked += 1
        elif not quality["contrast"]["ok"] or not quality["noise"]["ok"]:
            flagged += 1
    return {"series": len(series),
            "series_with_problems": sum(1 for s in series if not s["ok"]),
            "images_flagged": flagged,
            "images_not_checked": not_checked}
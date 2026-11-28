import numpy as np
import pydicom
import pytest
from pydicom.data import get_testdata_file
from pydicom.dataset import Dataset

from dicomguard.quality import (
    check_contrast,
    check_noise,
    check_series,
    check_slice_spacing,
    estimate_noise,
    rescaled_pixels,
    slice_position,
    summarize_quality,
)


def make_ramp():
    return np.tile(np.linspace(0, 1000, 64), (64, 1))


# REQ-021: slice continuity

def test_req021_slice_position_axial_and_coronal():
    axial = Dataset()
    axial.ImageOrientationPatient = [1, 0, 0, 0, 1, 0]
    axial.ImagePositionPatient = [3, 4, 12.5]
    coronal = Dataset()
    coronal.ImageOrientationPatient = [1, 0, 0, 0, 0, -1]
    coronal.ImagePositionPatient = [10, 20, 30]
    assert slice_position(axial) == pytest.approx(12.5)
    assert slice_position(coronal) == pytest.approx(20)


def test_req021_slice_position_of_sample_file():
    ds = pydicom.dcmread(get_testdata_file("CT_small.dcm"))
    assert slice_position(ds) == pytest.approx(float(ds.ImagePositionPatient[2]))


@pytest.mark.parametrize("positions, ok, gaps, duplicates", [
    ([0, 5, 10, 15, 20], True, [], 0),
    ([20, 0, 15, 5, 10], True, [], 0),                                  # order does not matter
    ([0, 5, 10, 20, 25, 30], False, [{"after": 10.0, "missing": 1}], 0),
    ([30, 0, 25, 10, 5, 20], False, [{"after": 10.0, "missing": 1}], 0),  # same gap, shuffled
    ([0, 5, 20, 25], False, [{"after": 5.0, "missing": 2}], 0),
    ([0, 5, 5, 10], False, [], 1),
    ([0, 5, 10.4, 15], True, [], 0),                                    # inside the 10% tolerance
    ([0, 5, 11, 16], False, [{"after": 5.0, "missing": 0}], 0),         # irregular, not a whole slice
])
def test_req021_slice_spacing(positions, ok, gaps, duplicates):
    result = check_slice_spacing(positions)
    assert result["ok"] == ok
    assert result["gaps"] == gaps
    assert result["duplicates"] == duplicates


def test_req021_single_slice_is_ok():
    assert check_slice_spacing([7])["ok"] is True


def test_req021_identical_positions_are_not_ok():
    result = check_slice_spacing([0, 0, 0])
    assert result["ok"] is False
    assert result["duplicates"] == 2


# REQ-022: contrast

def test_req022_flat_image_fails():
    result = check_contrast(np.full((64, 64), 100.0))
    assert result["ok"] is False
    assert result["contrast_range"] == 0.0


def test_req022_single_bright_pixel_does_not_fool_the_check():
    image = np.full((64, 64), 100.0)
    image[10, 10] = 5000.0
    assert check_contrast(image)["ok"] is False


def test_req022_wide_range_passes():
    assert check_contrast(make_ramp())["ok"] is True


def test_req022_rescale_slope_and_intercept_applied():
    ds = pydicom.dcmread(get_testdata_file("CT_small.dcm"))
    raw = ds.pixel_array
    pixels = rescaled_pixels(ds)
    assert pixels.min() == raw.min() - 1024
    assert pixels.max() == raw.max() - 1024


# REQ-023: noise

def test_req023_noise_estimate_matches_known_noise():
    rng = np.random.default_rng(0)
    image = make_ramp() + rng.normal(0, 5, (64, 64))
    assert estimate_noise(image) == pytest.approx(5, rel=0.1)


def test_req023_noise_free_gradient_has_no_noise():
    assert estimate_noise(make_ramp()) == pytest.approx(0, abs=1e-6)
    result = check_noise(make_ramp())
    assert result["ok"] is True
    assert result["range_to_noise"] is None


def test_req023_noise_dominated_image_fails():
    rng = np.random.default_rng(2)
    result = check_noise(rng.normal(0, 50, (128, 128)))
    assert result["ok"] is False
    assert result["range_to_noise"] < 8


def test_req023_clean_image_passes():
    rng = np.random.default_rng(1)
    image = make_ramp() + rng.normal(0, 5, (64, 64))
    assert check_noise(image)["ok"] is True


def test_req023_too_small_image_is_rejected():
    with pytest.raises(ValueError):
        estimate_noise(np.zeros((2, 2)))


def test_sample_ct_slice_passes_quality_checks():
    ds = pydicom.dcmread(get_testdata_file("CT_small.dcm"))
    pixels = rescaled_pixels(ds)
    contrast = check_contrast(pixels)
    noise = check_noise(pixels)
    assert contrast["ok"], contrast
    assert noise["ok"], noise

GOOD = {"contrast": {"contrast_range": 900.0, "ok": True},
        "noise": {"noise": 5.0, "range_to_noise": 180.0, "ok": True}}
FLAT = {"contrast": {"contrast_range": 0.0, "ok": False},
        "noise": {"noise": 0.0, "range_to_noise": None, "ok": True}}


def ok_entry(name, uid, position, quality=GOOD):
    return {"file": name, "status": "ok", "series_uid": uid,
            "slice_position": position, "quality": quality}


# REQ-025: series results and summary

def test_req025_check_series_groups_by_series_uid():
    results = [
        ok_entry("a", "S1", 0), ok_entry("b", "S1", 5), ok_entry("c", "S1", 10),
        ok_entry("d", "S1", 20), ok_entry("e", "S1", 25),
        ok_entry("f", "S2", 0), ok_entry("g", "S2", 5),
        {"file": "bad", "status": "error", "message": "x"},
        ok_entry("h", None, None),
    ]
    series = check_series(results)
    assert [s["series_uid"] for s in series] == ["S1", "S2"]
    assert series[0]["slices"] == 5
    assert series[0]["ok"] is False
    assert series[0]["gaps"] == [{"after": 10.0, "missing": 1}]
    assert series[1]["slices"] == 2
    assert series[1]["ok"] is True


def test_req025_summary_counts():
    results = [
        ok_entry("a", "S1", 0),
        ok_entry("b", "S1", 5, quality=FLAT),
        {"file": "c", "status": "ok", "series_uid": None, "slice_position": None, "quality": None},
        {"file": "d", "status": "ok", "series_uid": "S1", "slice_position": 10, "quality": {"error": "x"}},
        {"file": "e", "status": "error", "message": "m"},
    ]
    series = check_series(results)
    assert summarize_quality(results, series) == {
        "series": 1, "series_with_problems": 0,
        "images_flagged": 1, "images_not_checked": 2,
    }
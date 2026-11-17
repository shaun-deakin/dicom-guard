import hashlib
import shutil
from pathlib import Path
import pydicom
from pydicom.dataset import Dataset
from pydicom.sequence import Sequence
import numpy as np
import pytest

from pydicom.data import get_testdata_file

from dicomguard.anonymize import anonymize_file



UNCHANGED_KEYWORDS = ["Modality", "Rows", "Columns", "PixelSpacing"]
REQ002_KEYWORDS = [
    "StudyDate", "SeriesDate", "AcquisitionDate", "ContentDate",
    "StudyTime", "SeriesTime", "AcquisitionTime", "ContentTime",
    "PatientName", "PatientID",
]

def sha256_of(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def test_req005_input_file_not_modified(tmp_path):
    # Arrange
    source = get_testdata_file("CT_small.dcm")
    input_path = tmp_path / "input.dcm"
    shutil.copy(source, input_path)
    output_path = tmp_path / "output.dcm"

    # Act
    hash_before = sha256_of(input_path)
    anonymize_file(input_path, output_path)
    hash_after = sha256_of(input_path)

    # Assert
    assert hash_before == hash_after
    assert output_path != input_path
    assert output_path.exists()

def make_synthetic_input(tmp_path):
    ds = pydicom.dcmread(get_testdata_file("CT_small.dcm"))
    ds.InstitutionName = "Test General Hospital"
    ds.OperatorsName = "Doe^John"
    ds.OtherPatientNames = "Roe^Jane"
    input_path = tmp_path / "synthetic_input.dcm"
    ds.save_as(input_path)
    return input_path

def make_nested_input(tmp_path):
    ds = pydicom.dcmread(get_testdata_file("CT_small.dcm"))
    item = Dataset()
    item.PatientName = "Nested^Patient"
    ds.ProcedureCodeSequence = Sequence([item])
    input_path = tmp_path / "nested_input.dcm"
    ds.save_as(input_path)
    return input_path

def test_req001_x_attributes_removed(tmp_path):
    # Arrange
    input_path = make_synthetic_input(tmp_path)
    output_path = tmp_path / "output.dcm"
    ds_in = pydicom.dcmread(input_path)
    assert "OtherPatientIDsSequence" in ds_in
    assert "OtherPatientNames" in ds_in        # precondition: input has it

    # Act
    anonymize_file(input_path, output_path)

    # Assert
    ds_out = pydicom.dcmread(output_path)
    assert "OtherPatientIDsSequence" not in ds_out
    assert "OtherPatientNames" not in ds_out   # result: output doesn't

def test_req004_unmarked_attributes_unchanged(tmp_path):
    # Arrange
    input_path = make_synthetic_input(tmp_path)
    output_path = tmp_path / "output.dcm"
    ds_in = pydicom.dcmread(input_path)
    for keyword in UNCHANGED_KEYWORDS:
        assert keyword in ds_in          # precondition: input has it

    # Act
    anonymize_file(input_path, output_path)

    # Assert
    ds_out = pydicom.dcmread(output_path)
    for keyword in UNCHANGED_KEYWORDS:
        assert keyword in ds_out
        assert ds_out[keyword].value == ds_in[keyword].value

def test_req002_attributes_removed_or_changed(tmp_path):
    # Arrange
    input_path = make_synthetic_input(tmp_path)
    output_path = tmp_path / "output.dcm"
    ds_in = pydicom.dcmread(input_path)
    for keyword in REQ002_KEYWORDS:
        assert keyword in ds_in           # precondition: attribute exists
        assert ds_in[keyword].value       # precondition: it has a real value

    # Act
    anonymize_file(input_path, output_path)

    # Assert
    ds_out = pydicom.dcmread(output_path)
    for keyword in REQ002_KEYWORDS:
        if keyword in ds_out:
            assert ds_out[keyword].value != ds_in[keyword].value


def test_req006_pixel_data_unchanged(tmp_path):
    # Arrange
    input_path = make_synthetic_input(tmp_path)
    output_path = tmp_path / "output.dcm"
    pixels_in = pydicom.dcmread(input_path).pixel_array
    assert pixels_in.any()    # precondition: image is not all zeros

    # Act
    anonymize_file(input_path, output_path)

    # Assert
    pixels_out = pydicom.dcmread(output_path).pixel_array
    assert np.array_equal(pixels_out, pixels_in)

def test_req003_nested_attributes_protected(tmp_path):
    # Arrange
    input_path = make_nested_input(tmp_path)
    output_path = tmp_path / "output.dcm"
    ds_in = pydicom.dcmread(input_path)
    assert str(ds_in.ProcedureCodeSequence[0].PatientName) == "Nested^Patient"

    # Act
    anonymize_file(input_path, output_path)

    # Assert
    ds_out = pydicom.dcmread(output_path)
    assert "ProcedureCodeSequence" in ds_out
    nested_out = ds_out.ProcedureCodeSequence[0]
    if "PatientName" in nested_out:
        assert str(nested_out.PatientName) != "Nested^Patient"

@pytest.mark.parametrize("annotation, expected", [
    ("YES", True),
    ("NO", False),
    (None, True),     # None means the attribute is absent
])
def test_req007_burned_in_flag(tmp_path, annotation, expected):
    # Arrange
    ds = pydicom.dcmread(get_testdata_file("CT_small.dcm"))
    if annotation is None:
        if "BurnedInAnnotation" in ds:
            del ds.BurnedInAnnotation
    else:
        ds.BurnedInAnnotation = annotation
    input_path = tmp_path / "input.dcm"
    ds.save_as(input_path)
    output_path = tmp_path / "output.dcm"

    # Act
    report = anonymize_file(input_path, output_path)

    # Assert
    assert report["manual_review"] == expected
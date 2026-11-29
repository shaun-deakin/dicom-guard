import hashlib
import shutil
from pathlib import Path
import pydicom
from pydicom.dataset import Dataset
from pydicom.sequence import Sequence
import numpy as np
import pytest
import json
from pydicom.data import get_testdata_file
from dicomguard.anonymize import anonymize_file, anonymize_directory, anonymize_dataset
from pydicom.uid import generate_uid
from dicomguard.cli import main

UID_KEYWORDS = ["StudyInstanceUID", "SeriesInstanceUID", "SOPInstanceUID", "FrameOfReferenceUID"]
UNCHANGED_KEYWORDS = ["Modality", "Rows", "Columns", "PixelSpacing"]
REQ002_KEYWORDS = [
    "StudyDate", "SeriesDate", "AcquisitionDate", "ContentDate",
    "StudyTime", "SeriesTime", "AcquisitionTime", "ContentTime",
    "PatientName", "PatientID",
]
META_IDENTITY_TAGS = (0x00020016, 0x00020017, 0x00020018, 0x00020100, 0x00020102)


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
    ds.PatientBirthDate = "19700101"
    ds.ReferringPhysicianName = "Ref^Doc"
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

def make_study_pair(tmp_path):
    ds1 = pydicom.dcmread(get_testdata_file("CT_small.dcm"))
    ds2 = pydicom.dcmread(get_testdata_file("CT_small.dcm"))
    ds2.SOPInstanceUID = generate_uid()      # same study, different instance
    path1 = tmp_path / "in1.dcm"
    path2 = tmp_path / "in2.dcm"
    frame_uid = generate_uid()
    ds1.FrameOfReferenceUID = frame_uid
    ds2.FrameOfReferenceUID = frame_uid
    ds1.save_as(path1)
    ds2.save_as(path2)
    return path1, path2

def test_req008_uids_replaced_consistently(tmp_path):
    # Arrange
    path1, path2 = make_study_pair(tmp_path)
    out1 = tmp_path / "out1.dcm"
    out2 = tmp_path / "out2.dcm"
    in1 = pydicom.dcmread(path1)
    for keyword in UID_KEYWORDS:
        assert keyword in in1      # precondition: the sample file has each UID

    # Act
    anonymize_file(path1, out1)
    anonymize_file(path2, out2)

    # Assert
    out1_ds = pydicom.dcmread(out1)
    out2_ds = pydicom.dcmread(out2)

    # 1. Same study stays one study
    assert out1_ds.StudyInstanceUID == out2_ds.StudyInstanceUID

    # 2. Different instances stay different
    assert out1_ds.SOPInstanceUID != out2_ds.SOPInstanceUID

    # 3. Every UID has changed from the original
    for keyword in UID_KEYWORDS:
        assert getattr(out1_ds, keyword) != getattr(in1, keyword)

def test_req009_file_meta_uid_not_leaked(tmp_path):
    # Arrange
    input_path = make_synthetic_input(tmp_path)
    output_path = tmp_path / "output.dcm"
    ds_in = pydicom.dcmread(input_path)
    original_uid = ds_in.SOPInstanceUID
    assert ds_in.file_meta.MediaStorageSOPInstanceUID == original_uid   # precondition

    # Act
    anonymize_file(input_path, output_path)

    # Assert
    ds_out = pydicom.dcmread(output_path)
    meta_uid = ds_out.file_meta.MediaStorageSOPInstanceUID
    assert meta_uid != original_uid
    assert meta_uid == ds_out.SOPInstanceUID
    for elem in ds_out.file_meta:
        assert original_uid not in str(elem.value)

@pytest.mark.parametrize("initial", [None, "NO"])
def test_req010_patient_identity_removed_flag(tmp_path, initial):
    # Arrange
    ds = pydicom.dcmread(get_testdata_file("CT_small.dcm"))
    if initial is None:
        if "PatientIdentityRemoved" in ds:
            del ds.PatientIdentityRemoved
    else:
        ds.PatientIdentityRemoved = initial
    input_path = tmp_path / "input.dcm"
    ds.save_as(input_path)
    output_path = tmp_path / "output.dcm"

    # Act
    anonymize_file(input_path, output_path)

    # Assert
    ds_out = pydicom.dcmread(output_path)
    assert "PatientIdentityRemoved" in ds_out
    assert ds_out.PatientIdentityRemoved == "YES"
    assert "DeidentificationMethod" in ds_out
    assert ds_out.DeidentificationMethod != ""

def private_tags(dataset):
    found = []
    def collect(ds, elem):
        if elem.tag.is_private:
            found.append(elem.tag)
    dataset.walk(collect)
    return found


def make_private_input(tmp_path):
    ds = pydicom.dcmread(get_testdata_file("CT_small.dcm"))
    item = Dataset()
    item.add_new(0x00090010, "LO", "TEST_CREATOR")
    item.add_new(0x00091001, "LO", "secret-nested")
    ds.ProcedureCodeSequence = Sequence([item])
    input_path = tmp_path / "private_input.dcm"
    ds.save_as(input_path)
    return input_path


def test_req011_private_attributes_removed(tmp_path):
    # Arrange
    input_path = make_private_input(tmp_path)
    output_path = tmp_path / "output.dcm"
    ds_in = pydicom.dcmread(input_path)
    assert len(private_tags(ds_in)) > 0                          # precondition: private tags exist
    assert (0x0009, 0x1001) in ds_in.ProcedureCodeSequence[0]    # precondition: one is nested

    # Act
    anonymize_file(input_path, output_path)

    # Assert
    ds_out = pydicom.dcmread(output_path)
    assert len(private_tags(ds_out)) == 0

def make_input_folder(tmp_path):
    folder = tmp_path / "in"
    (folder / "study1" / "series1").mkdir(parents=True)
    source = get_testdata_file("CT_small.dcm")
    shutil.copy(source, folder / "a.dcm")
    shutil.copy(source, folder / "study1" / "series1" / "b.dcm")
    (folder / "notes.txt").write_text("not a dicom file")
    return folder


def test_req012_directory_processed(tmp_path):
    # Arrange
    in_dir = make_input_folder(tmp_path)
    out_dir = tmp_path / "out"
    hashes_before = {p: sha256_of(p) for p in in_dir.rglob("*") if p.is_file()}

    # Act
    anonymize_directory(in_dir, out_dir)

    # Assert
    # 1. both .dcm files exist in out_dir at the same relative paths
    assert (out_dir / "a.dcm").exists()
    assert (out_dir / "study1" / "series1" / "b.dcm").exists()
    # 2. no output file exists for notes.txt
    assert not (out_dir / "notes.txt").exists()
    # 3. every file in in_dir has the same hash as in hashes_before
    for p, h in hashes_before.items():
        assert sha256_of(p) == h
    # 4. the patient name in out_dir/a.dcm is blank
    ds_out = pydicom.dcmread(out_dir / "a.dcm")
    assert ds_out.PatientName == ""

def make_folder_with_bad_file(tmp_path):
    folder = make_input_folder(tmp_path)
    (folder / "bad.dcm").write_text("this is not dicom")
    return folder


def test_req013_results_and_bad_file_handled(tmp_path):
    # Arrange
    in_dir = make_folder_with_bad_file(tmp_path)
    out_dir = tmp_path / "out"

    # Act
    results = anonymize_directory(in_dir, out_dir)

    # Assert
    # 1. results has three entries
    assert len(results) == 3
    # 2. the entry for bad.dcm has status "error" and a non-empty message
    bad_result = next(r for r in results if r["file"].endswith("bad.dcm"))
    assert bad_result["status"] == "error"
    assert bad_result["message"]
    # 3. the other two entries have status "ok"
    ok_results = [r for r in results if r["file"].endswith(("a.dcm", "study1/series1/b.dcm"))]
    assert len(ok_results) == 2
    for r in ok_results:
        assert r["status"] == "ok"
    # 4. out_dir contains a.dcm and study1/series1/b.dcm, but no bad.dcm
    assert (out_dir / "a.dcm").exists()
    assert (out_dir / "study1" / "series1" / "b.dcm").exists()
    assert not (out_dir / "bad.dcm").exists()

@pytest.mark.parametrize("with_bad_file, expected_code, expected_ok, expected_error", [
    (False, 0, 2, 0),
    (True, 1, 2, 1),
])
def test_req014_cli(tmp_path, capsys, with_bad_file, expected_code, expected_ok, expected_error):
    # Arrange
    if with_bad_file:
        in_dir = make_folder_with_bad_file(tmp_path)
    else:
        in_dir = make_input_folder(tmp_path)
    out_dir = tmp_path / "out"

    # Act
    code = main([str(in_dir), str(out_dir)])
    printed = capsys.readouterr().out

    # Assert
    # 1. the exit code equals expected_code
    assert code == expected_code
    # 2. report.json exists in out_dir and loads as a list with expected_ok + expected_error entries
    report_path = out_dir / "report.json"
    assert report_path.exists()
    with report_path.open() as f:
        report = json.load(f)
    assert isinstance(report, list)
    assert len(report) == expected_ok + expected_error
    # 3. the printed summary contains f"{expected_ok} ok, {expected_error} error"
    assert f"{expected_ok} ok, {expected_error} error" in printed

def test_req015_missing_input_directory(tmp_path, capsys):
    # Arrange
    in_dir = tmp_path / "does_not_exist"
    out_dir = tmp_path / "out"

    # Act
    code = main([str(in_dir), str(out_dir)])
    captured = capsys.readouterr()

    # Assert
    # 1. the exit code is 2
    assert code == 2
    # 2. captured.err is not empty
    assert captured.err
    # 3. out_dir was not created
    assert not out_dir.exists()

@pytest.mark.parametrize("layout", ["same", "inside"])
def test_req016_function_refuses(tmp_path, layout):
    # Arrange
    in_dir = make_input_folder(tmp_path)
    out_dir = in_dir if layout == "same" else in_dir / "anonymized"
    listing_before = sorted(in_dir.rglob("*"))
    hashes_before = {p: sha256_of(p) for p in listing_before if p.is_file()}

    # Act, and Assert 1: the function refuses
    with pytest.raises(ValueError):
        anonymize_directory(in_dir, out_dir)

    # Assert
    # 2. sorted(in_dir.rglob("*")) is still equal to listing_before (nothing new was created)
    assert sorted(in_dir.rglob("*")) == listing_before
    # 3. every file in hashes_before still has the same hash
    for p, h in hashes_before.items():
        assert sha256_of(p) == h


@pytest.mark.parametrize("layout", ["same", "inside"])
def test_req016_cli_refuses(tmp_path, capsys, layout):
    # Arrange
    in_dir = make_input_folder(tmp_path)
    out_dir = in_dir if layout == "same" else in_dir / "anonymized"

    # Act
    code = main([str(in_dir), str(out_dir)])
    captured = capsys.readouterr()

    # Assert
    # 1. the exit code is 2
    assert code == 2
    # 2. captured.err is not empty
    assert captured.err
    # 3. report.json does not exist in out_dir
    assert not (out_dir / "report.json").exists()
SWEPT_VRS = ("PN", "DA", "TM", "DT")
ALLOWED_VALUES = ("", "ANONYMOUS", "19000101", "000000", "19000101000000")

def leaks(dataset):
    found = []
    def collect(ds, elem):
        if elem.VR in SWEPT_VRS and str(elem.value) not in ALLOWED_VALUES:
            found.append((str(elem.tag), elem.keyword))
    dataset.walk(collect)
    return found


@pytest.mark.parametrize("builder", [make_synthetic_input, make_nested_input, make_private_input])
def test_req017_no_names_dates_times_remain(tmp_path, builder):
    # Arrange
    input_path = builder(tmp_path)
    output_path = tmp_path / "output.dcm"
    assert len(leaks(pydicom.dcmread(input_path))) > 0    # precondition: the input has some

    # Act
    anonymize_file(input_path, output_path)

    # Assert
    # 1. read the output file
    ds_out = pydicom.dcmread(output_path)
    # 2. leaks() on it returns an empty list
    assert leaks(ds_out) == []

def test_req002_req007_req010_dataset_in_memory():
    # Arrange
    ds = Dataset()
    ds.PatientName = "Secret^Name"
    ds.BurnedInAnnotation = "NO"

    # Act
    report = anonymize_dataset(ds)

    # Assert
    # 1. the patient name is now empty
    assert ds.PatientName == ""
    # 2. PatientIdentityRemoved is "YES"
    assert ds.PatientIdentityRemoved == "YES"
    # 3. report["manual_review"] is False
    assert report["manual_review"] is False


def make_file_meta_input(tmp_path):
    ds = pydicom.dcmread(get_testdata_file("CT_small.dcm"))
    ds.file_meta.SendingApplicationEntityTitle = "HOSPITAL_PACS"
    ds.file_meta.ReceivingApplicationEntityTitle = "RESEARCH_BOX"
    ds.file_meta.PrivateInformationCreatorUID = generate_uid()
    ds.file_meta.PrivateInformation = b"patient: Doe"
    ds.preamble = b"patient: Doe" + bytes(116)
    input_path = tmp_path / "meta_input.dcm"
    ds.save_as(input_path)
    return input_path


def test_req019_file_meta_cleaned(tmp_path):
    # Arrange
    input_path = make_file_meta_input(tmp_path)
    output_path = tmp_path / "output.dcm"
    ds_in = pydicom.dcmread(input_path)
    for tag in META_IDENTITY_TAGS:
        assert tag in ds_in.file_meta
    assert input_path.read_bytes()[:128] != bytes(128)

    # Act
    anonymize_file(input_path, output_path)

    # Assert
    ds_out = pydicom.dcmread(output_path)
    for tag in META_IDENTITY_TAGS:
        assert tag not in ds_out.file_meta
    assert output_path.read_bytes()[:128] == bytes(128)
    assert "MediaStorageSOPClassUID" in ds_out.file_meta
    assert "TransferSyntaxUID" in ds_out.file_meta
    assert ds_out.file_meta.ImplementationVersionName == "DICOMGUARD_0.1"
    assert ds_out.file_meta.ImplementationClassUID != ds_in.file_meta.ImplementationClassUID

def test_req020_dummy_values_by_type():
    # Arrange
    def build():
        ds = Dataset()
        ds.add_new(0x00400512, "LO", "ABC123")                # Container Identifier, D
        ds.add_new(0x0040A121, "DA", "20200101")              # Date, D
        ds.add_new(0x0040A123, "PN", "Real^Person")           # Person Name, D
        ds.add_new(0x006A0003, "UI", "1.2.3.4.5")             # Annotation Group UID, D
        ds.add_new(0x0040A730, "SQ", Sequence([Dataset()]))   # Content Sequence, D
        return ds

    ds1 = build()
    ds2 = build()

    # Act
    anonymize_dataset(ds1)
    anonymize_dataset(ds2)

    # Assert
    # 1. ds1: Container Identifier is "ANONYMIZED", Date is "19000101", Person Name is "ANONYMOUS"
    assert ds1[0x00400512].value == "ANONYMIZED"
    assert ds1[0x0040A121].value == "19000101"
    assert ds1[0x0040A123].value == "ANONYMOUS"
    # 2. ds1: Annotation Group UID is present, differs from "1.2.3.4.5", and equals the one in ds2
    assert 0x006A0003 in ds1
    assert ds1[0x006A0003].value != "1.2.3.4.5"
    assert ds1[0x006A0003].value == ds2[0x006A0003].value
    # 3. ds1: Content Sequence (0x0040A730) is absent
    assert 0x0040A730 not in ds1

def make_series_folder(tmp_path, z_positions):
    folder = tmp_path / "series_in"
    folder.mkdir()
    for index, z in enumerate(z_positions):
        ds = pydicom.dcmread(get_testdata_file("CT_small.dcm"))
        ds.ImagePositionPatient = [-158.135803, -179.035797, z]
        ds.SOPInstanceUID = generate_uid()
        ds.InstanceNumber = index + 1
        ds.save_as(folder / f"slice{index:03d}.dcm")
    return folder


def test_req024_results_carry_series_and_quality(tmp_path):
    # Arrange
    in_dir = make_series_folder(tmp_path, [0, 5, 10])
    original_series = pydicom.dcmread(in_dir / "slice000.dcm").SeriesInstanceUID
    out_dir = tmp_path / "out"

    # Act
    results = anonymize_directory(in_dir, out_dir)

    # Assert
    # 1. three results, every one with status "ok"
    assert len(results) == 3
    assert all(r["status"] == "ok" for r in results)
    # 2. the three series_uid values are identical, not empty, and different from original_series
    assert len(set(r["series_uid"] for r in results)) == 1
    assert all(r["series_uid"] for r in results)
    assert results[0]["series_uid"] != original_series
    # 3. sorted slice_position values are [0.0, 5.0, 10.0]
    assert [r["slice_position"] for r in results] == [0.0, 5.0, 10.0]
    # 4. every result["quality"] has the keys "contrast" and "noise"
    for r in results:
        assert "contrast" in r["quality"]
        assert "noise" in r["quality"]

def test_req024_file_without_pixel_data_is_not_an_error(tmp_path):
    # Arrange
    folder = tmp_path / "in"
    folder.mkdir()
    ds = pydicom.dcmread(get_testdata_file("CT_small.dcm"))
    del ds.PixelData
    ds.save_as(folder / "no_pixels.dcm")
    out_dir = tmp_path / "out"

    # Act
    results = anonymize_directory(folder, out_dir)

    # Assert
    # 1. one result, with status "ok" and quality None
    assert len(results) == 1
    assert results[0]["status"] == "ok"
    assert results[0]["quality"] is None
    # 2. the output file out_dir / "no_pixels.dcm" exists
    assert (out_dir / "no_pixels.dcm").exists()



def test_req024_undecodable_pixels_do_not_block_anonymization(tmp_path):
    # Arrange
    folder = tmp_path / "in"
    folder.mkdir()
    ds = pydicom.dcmread(get_testdata_file("CT_small.dcm"))
    ds.PixelData = ds.PixelData[:100]
    ds.save_as(folder / "truncated.dcm")
    out_dir = tmp_path / "out"

    # Act
    results = anonymize_directory(folder, out_dir)

    # Assert
    # 1. one result, with status "ok", whose quality dictionary has an "error" key
    assert len(results) == 1
    assert results[0]["status"] == "ok"
    assert "error" in results[0]["quality"]
    # 2. the output file exists and its PatientName is blank
    out_path = out_dir / "truncated.dcm"
    assert out_path.exists()
    ds_out = pydicom.dcmread(out_path)
    assert ds_out.PatientName == ""


@pytest.mark.parametrize("z_positions, problems", [
    ([0, 5, 10, 15], 0),
    ([0, 5, 10, 20, 25], 1),
])
def test_req025_cli_reports_series_and_keeps_exit_status(tmp_path, capsys, z_positions, problems):
    # Arrange
    in_dir = make_series_folder(tmp_path, z_positions)
    out_dir = tmp_path / "out"

    # Act
    code = main([str(in_dir), str(out_dir)])
    printed = capsys.readouterr().out

    # Assert
    # 1. the exit code is 0 in both cases
    assert code == 0
    # 2. series_report.json in out_dir loads as a list with one entry; its "slices" is len(z_positions)
    #    and its "ok" is True when problems == 0 and False otherwise
    report_path = out_dir / "series_report.json"
    assert report_path.exists()
    with report_path.open() as f:
        report = json.load(f)
    assert isinstance(report, list)
    assert len(report) == 1
    series_entry = report[0]
    assert series_entry["slices"] == len(z_positions)
    assert series_entry["ok"] is (problems == 0)
    # 3. printed contains f"Quality: 1 series ({problems} with slice problems)" and "0 images flagged"
    assert f"Quality: 1 series ({problems} with slice problems)" in printed
    assert "0 images flagged" in printed
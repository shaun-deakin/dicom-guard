import csv

from pydicom import Dataset
import pytest

from dicomguard.anonymize import anonymize_dataset
from dicomguard.profile_table import TABLE_PATH, CODE_TO_ACTION, action_for


@pytest.mark.parametrize("tag, expected", [
    (0x00080050, "blank"),    # Accession Number, Z
    (0x00080021, "remove"),   # Series Date, X/D
    (0x00080012, "remove"),   # Instance Creation Date, X/D
    (0x00100010, "blank"),    # Patient's Name, Z
    (0x00100030, "blank"),    # Patient's Birth Date, Z
    (0x00080080, "blank"),    # Institution Name, X/Z/D
    (0x00100040, "blank"),    # Patient's Sex, Z
    (0x00101010, "remove"),   # Patient's Age, X
    (0x0020000D, "uid"),      # Study Instance UID, U
    (0x00081140, "remove"),   # Referenced Image Sequence, X/Z/U*
    (0x50003000, "remove"),   # Curve Data (50xx,xxxx), X
    (0x60003000, "remove"),   # Overlay Data (60xx,3000), X
    (0x60024000, "remove"),   # Overlay Comments (60xx,4000), X
    (0x00091001, "remove"),   # a private attribute (odd group number)
    (0x00080060, None),       # Modality: not in the table
    (0x00280010, None),       # Rows: not in the table
    (0x00280030, None),       # Pixel Spacing: not in the table
])
def test_req018_action_for(tag, expected):
    assert action_for(tag) == expected


def test_req018_every_code_has_an_action():
    with TABLE_PATH.open(newline="", encoding="utf-8") as f:
        codes = {row["basic_profile"] for row in csv.DictReader(f)}
    assert codes <= set(CODE_TO_ACTION)

def test_req018_repeating_group_attributes_removed():
    # Arrange
    ds = Dataset()
    ds.add_new(0x50003000, "OB", b"\x01\x02")     # Curve Data (50xx,xxxx)
    ds.add_new(0x60003000, "OB", b"\x01\x02")     # Overlay Data (60xx,3000)
    ds.add_new(0x60024000, "LT", "overlay note")  # Overlay Comments (60xx,4000)

    # Act
    anonymize_dataset(ds)

    # Assert
    # 1. none of the three tags is in ds
    assert 0x50003000 not in ds
    assert 0x60003000 not in ds
    assert 0x60024000 not in ds
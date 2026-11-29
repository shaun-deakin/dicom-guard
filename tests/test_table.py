import csv
from pathlib import Path

import pytest

TABLE_PATH = Path(__file__).parent.parent / "src" / "dicomguard" / "table_e1_1.csv"
ACTION_CODES = {"D", "Z", "X", "K", "U", "C", "Z/D", "X/Z", "X/D", "X/Z/D", "X/Z/U*"}


def load_rows():
    with TABLE_PATH.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


@pytest.mark.parametrize("tag, expected_code", [
    ("(0008,0050)", "Z"),       # Accession Number
    ("(0008,0021)", "X/D"),     # Series Date
    ("(0008,0012)", "X/D"),     # Instance Creation Date
    ("(0010,0010)", "Z"),       # Patient's Name
    ("(0010,0030)", "Z"),       # Patient's Birth Date
    ("(0008,0080)", "X/Z/D"),   # Institution Name
    ("(gggg,eeee) where gggg is odd", "X"),   # Private Attributes
    ("(0010,0040)", "Z"),       # Patient's Sex
    ("(0010,1010)", "X"),       # Patient's Age
    ("(0020,000D)", "U"),       # Study Instance UID
    ("(0008,1140)", "X/Z/U*"),  # Referenced Image Sequence
])
def test_req018_table_known_rows(tag, expected_code):
    codes = {row["tag"]: row["basic_profile"] for row in load_rows()}
    assert codes[tag] == expected_code


def test_req018_table_has_expected_size():
    assert len(load_rows()) >= 600


def test_req018_table_codes_are_valid():
    for row in load_rows():
        assert row["basic_profile"] in ACTION_CODES, row


def test_req018_table_cells_are_clean():
    for row in load_rows():
        for value in row.values():
            assert "\u200b" not in value
            assert "\n" not in value
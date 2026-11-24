import csv

from pydicom.dataset import Dataset
from pydicom.datadict import dictionary_VR
from pydicom.sequence import Sequence
from pydicom.uid import generate_uid

from dicomguard.anonymize import anonymize_dataset
from dicomguard.profile_table import TABLE_PATH, action_for

# Patient Identity Removed and De-identification Method are set by the tool itself
TOOL_SET_TAGS = {0x00120062, 0x00120063}

SAMPLE_VALUES = {
    "PN": "Sample^Name", "DA": "20200101", "TM": "120000", "DT": "20200101120000",
    "LO": "SAMPLE", "SH": "SAMPLE", "ST": "SAMPLE", "LT": "SAMPLE", "UT": "SAMPLE",
    "UC": "SAMPLE", "UR": "http://example.org", "CS": "SAMPLE", "AE": "SAMPLE",
    "AS": "030Y", "DS": "1.5", "IS": "5", "US": 5, "UL": 5, "SS": 5, "SL": 5,
    "FL": 1.5, "FD": 1.5, "AT": 0x00100010,
    "OB": b"\x01\x02", "OW": b"\x01\x02", "UN": b"\x01\x02",
}


def sample_value(vr):
    if vr == "UI":
        return generate_uid()
    if vr == "SQ":
        return Sequence([Dataset()])
    return SAMPLE_VALUES.get(vr)      # None for value types this test does not build


def table_rows():
    with TABLE_PATH.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            text = row["tag"]
            if "x" in text or "g" in text:
                continue              # repeating groups and private attributes have their own tests
            digits = text.split(")")[0].lstrip("(").replace(",", "")
            yield row["name"], int(digits, 16), row["basic_profile"]


def test_req018_every_listed_attribute_is_protected():
    failures = []
    checked = 0
    skipped = []
    for name, tag, code in table_rows():
        if tag in TOOL_SET_TAGS:
            skipped.append((name, code))
            continue
        try:
            vr = dictionary_VR(tag)
        except KeyError:
            vr = "UN"                 # unknown to pydicom: test it as raw bytes
        value = sample_value(vr)
        if value is None:
            skipped.append((name, code))
            continue

        ds = Dataset()
        ds.add_new(tag, vr, value)
        original = str(ds[tag].value)
        expected = action_for(tag)
        checked += 1

        try:
            anonymize_dataset(ds)
        except Exception as error:
            failures.append(f"{name} {code}: crashed with {type(error).__name__}: {str(error)[:60]}")
            continue

        present = tag in ds
        current = ds[tag].value if present else None

        if expected == "remove":
            if present:
                failures.append(f"{name} {code} -> {expected}")
        elif expected == "blank":
            if present and current:
                failures.append(f"{name} {code} -> {expected}")
        elif expected == "dummy":
            if vr == "SQ":
                if present:
                    failures.append(f"{name} {code} -> sequence removed")
            elif not present or ds[tag].VM == 0 or str(current) == original:
                failures.append(f"{name} {code} -> dummy")
        elif expected == "uid":
            if not present or not current or str(current) == original:
                failures.append(f"{name} {code} -> {expected}")

    crashed = sum("crashed" in f for f in failures)
    summary = (f"{len(failures)} of {checked} failed ({crashed} crashed, {len(skipped)} skipped). First: "
               + "; ".join(failures[:10]))
    
    assert not failures, summary
    assert checked >= 640, summary
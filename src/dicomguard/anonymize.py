from pathlib import Path

import pydicom
from pydicom.uid import generate_uid, PYDICOM_IMPLEMENTATION_UID

from dicomguard.profile_table import action_for
from dicomguard.quality import describe_image

SWEPT_VRS = ("PN", "DA", "TM", "DT")
FILE_META_REMOVE = (0x00020016, 0x00020017, 0x00020018, 0x00020100, 0x00020102)
DUMMY_BY_VR = {
    "PN": "ANONYMOUS",
    "DA": "19000101",
    "TM": "000000",
    "DT": "19000101000000",
    "AS": "000Y",
    "DS": "0",
    "IS": "0",
    "US": 0, "UL": 0, "SS": 0, "SL": 0, "SV": 0, "UV": 0, "AT": 0,
    "FL": 0.0, "FD": 0.0,
    "LO": "ANONYMIZED", "SH": "ANONYMIZED", "ST": "ANONYMIZED", "LT": "ANONYMIZED",
    "UT": "ANONYMIZED", "UC": "ANONYMIZED", "CS": "ANONYMIZED", "AE": "ANONYMIZED",
    "UR": "http://anonymized.invalid",
    "OB": bytes(8), "OW": bytes(8), "OD": bytes(8), "OF": bytes(8),
    "OL": bytes(8), "OV": bytes(8), "UN": bytes(8),
}

def apply_profile(dataset, data_element):
    action = action_for(data_element.tag)
    if action == "remove":
        del dataset[data_element.tag]
    elif action == "blank":
        data_element.value = ""
    elif action == "dummy":
        if data_element.VR == "UI":
            data_element.value = generate_uid(entropy_srcs=[str(data_element.value)])
        elif data_element.VR in DUMMY_BY_VR:
            data_element.value = DUMMY_BY_VR[data_element.VR]
        else:
            del dataset[data_element.tag]
    elif action == "uid":
        data_element.value = generate_uid(entropy_srcs=[str(data_element.value)])
    elif action is None and data_element.VR in SWEPT_VRS:
        data_element.value = ""


def anonymize_dataset(ds):
    ds.remove_private_tags()
    annotation = ds.get("BurnedInAnnotation", "")

    ds.walk(apply_profile)

    file_meta = getattr(ds, "file_meta", None)
    if file_meta is not None:
        for tag in FILE_META_REMOVE:
            if tag in file_meta:
                del file_meta[tag]
        file_meta.ImplementationClassUID = PYDICOM_IMPLEMENTATION_UID
        file_meta.ImplementationVersionName = "DICOMGUARD_0.1"
        if "SOPInstanceUID" in ds and "MediaStorageSOPInstanceUID" in file_meta:
            file_meta.MediaStorageSOPInstanceUID = ds.SOPInstanceUID
    ds.preamble = bytes(128)

    ds.PatientIdentityRemoved = "YES"
    ds.DeidentificationMethod = "dicom-guard 0.1 PS3.15 Basic Profile"

    return {"manual_review": annotation != "NO"}

def anonymize_file(input_path, output_path):
    ds = pydicom.dcmread(input_path)
    report = anonymize_dataset(ds)
    report.update(describe_image(ds))
    ds.save_as(output_path)
    return report

def anonymize_directory(input_dir, output_dir):
    input_dir = Path(input_dir)
    output_dir = Path(output_dir)
    if output_dir.resolve().is_relative_to(input_dir.resolve()):
        raise ValueError("output directory must not be the same as, or inside, the input directory")
    results = []
    for path in sorted(input_dir.rglob("*.dcm")):
        relative = path.relative_to(input_dir)
        target = output_dir / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            report = anonymize_file(path, target)
            results.append({"file": relative.as_posix(), "status": "ok", **report})
        except Exception as error:
            results.append({"file": relative.as_posix(), "status": "error", "message": str(error)})
    return results
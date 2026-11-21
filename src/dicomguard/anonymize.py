import pydicom
from pathlib import Path
from pydicom.uid import generate_uid


# Attributes the profile marks X (remove)
X_KEYWORDS = ["OtherPatientIDsSequence", "OtherPatientNames"]
PROFILE_ACTIONS = {
    "StudyDate": "blank",        # Z
    "AcquisitionDate": "blank",  # X/Z
    "ContentDate": "blank",      # Z/D
    "SeriesDate": "remove",      # X/D
    "StudyTime": "blank",        # Z
    "AcquisitionTime": "blank",  # X/Z
    "ContentTime": "blank",      # Z/D
    "SeriesTime": "remove",      # X/D
    "PatientName": "blank",      # Z
    "PatientID": "blank",        # Z/D
    "PatientBirthDate": "blank", # Z
    "InstitutionName": "blank",  # X/Z/D
    "OperatorsName": "blank",    # X/Z/D
    "InstanceCreationDate": "remove",  # X/D
    "InstanceCreationTime": "blank",   # X/Z/D
}
UID_KEYWORDS = ["StudyInstanceUID", "SeriesInstanceUID", "SOPInstanceUID", "FrameOfReferenceUID"]
SWEPT_VRS = ("PN", "DA", "TM", "DT")

def apply_profile(dataset, data_element):
    keyword = data_element.keyword
    if keyword in X_KEYWORDS:
        del dataset[data_element.tag]
    elif keyword in PROFILE_ACTIONS:
        if PROFILE_ACTIONS[keyword] == "blank":
            data_element.value = ""
        elif PROFILE_ACTIONS[keyword] == "remove":
            del dataset[data_element.tag]
    elif keyword in UID_KEYWORDS:
        data_element.value = generate_uid(entropy_srcs=[data_element.value])
    elif data_element.VR in SWEPT_VRS:
        data_element.value = ""


def anonymize_dataset(ds):
    ds.remove_private_tags()
    annotation = ds.get("BurnedInAnnotation", "")

    ds.walk(apply_profile)

    if "SOPInstanceUID" in ds and "MediaStorageSOPInstanceUID" in ds.file_meta:
        ds.file_meta.MediaStorageSOPInstanceUID = ds.SOPInstanceUID

    ds.PatientIdentityRemoved = "YES"
    ds.DeidentificationMethod = "dicom-guard 0.1 PS3.15 Basic Profile"

    return {"manual_review": annotation != "NO"}


def anonymize_file(input_path, output_path):
    ds = pydicom.dcmread(input_path)
    report = anonymize_dataset(ds)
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
            results.append({"file": relative.as_posix(), "status": "ok",
                            "manual_review": report["manual_review"]})
        except Exception as error:
            results.append({"file": relative.as_posix(), "status": "error", "message": str(error)})
    return results
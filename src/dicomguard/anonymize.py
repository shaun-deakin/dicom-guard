import pydicom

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
}


def anonymize_file(input_path, output_path):
    ds = pydicom.dcmread(input_path)

    for keyword in X_KEYWORDS:
        if keyword in ds:
            del ds[keyword]

    for keyword, action in PROFILE_ACTIONS.items():
        if keyword in ds:
            if action == "blank":
                ds[keyword].value = ""
            elif action == "remove":
                del ds[keyword]
        

    ds.save_as(output_path)
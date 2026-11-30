# dicom-guard

[![CI](https://github.com/shaun-deakin/dicom-guard/actions/workflows/ci.yml/badge.svg)](https://github.com/shaun-deakin/dicom-guard/actions/workflows/ci.yml)

De-identification of DICOM files according to the DICOM PS3.15 Basic Application Level Confidentiality Profile, with image quality checks and a requirements-to-tests evidence trail.

> **Status: portfolio project, v0.1.0.** Not validated for clinical or production use. It does not guarantee de-identification: read [Known limitations](#known-limitations) before using it on any real data.

## What it does

- Reads a folder of `.dcm` files and writes de-identified copies to a separate folder, never modifying the originals.
- Takes the action for every attribute of Table E.1-1 (about 650 rows: remove, empty, replace with a placeholder, or replace the UID) from a data file extracted from the standard (PS3.15 2025e), not from a hand-typed list.
- Removes private attributes at every nesting level, replaces UIDs consistently (the same original always gives the same replacement), cleans the file meta header, and sets Patient Identity Removed.
- Flags files that may carry burned-in text in the pixels for manual review.
- Checks slice spacing across a series, and the contrast and noise of each image. Findings are warnings.

## Quick start

```
git clone https://github.com/shaun-deakin/dicom-guard.git
cd dicom-guard
python3 -m venv .venv && source .venv/bin/activate
pip install .
```

Try it on the sample slice that ships with pydicom (no patient data):

```
mkdir -p demo/in
python -c "import shutil; from pydicom.data import get_testdata_file; shutil.copy(get_testdata_file('CT_small.dcm'), 'demo/in/a.dcm')"
dicomguard demo/in demo/out
```

Typical output:

```
Processed 1 files: 1 ok, 0 error, 1 need manual review
Quality: 1 series (0 with slice problems), 0 images flagged, 0 not checked
```

## Run with Docker

```
docker build -t dicom-guard .
docker run --rm --user "$(id -u):$(id -g)" \
  -v "$PWD/in:/data/in:ro" -v "$PWD/out:/data/out" \
  dicom-guard /data/in /data/out
```

The input folder is mounted read-only. `--user` makes the output files belong to you instead of root. The output folder must exist.

## Output and exit status

- De-identified files, at the same relative paths as the input files.
- `report.json`: one entry per file (status, manual review flag, replaced series UID, slice position, contrast and noise results, or an error message).
- `series_report.json`: slice spacing results per series.

| Exit status | Meaning |
|---|---|
| 0 | No file failed. Quality findings and manual-review flags do not change the status. |
| 1 | At least one file could not be processed. |
| 2 | Invalid directories: the input folder does not exist, or the output folder is the input folder or inside it. |

## How it is verified

- Requirements are in [docs/SRS.md](docs/SRS.md). Each has a source and a verification statement.
- Tests are in `tests/`. Each test is linked to a requirement by its name, and [docs/traceability_matrix.md](docs/traceability_matrix.md) is generated from that.
- `python tools/traceability.py --check` fails if a requirement has no test or a test names a requirement that does not exist.
- `python tools/verification_report.py` runs the tests and writes a report with the commit, environment and results.
- The tests use synthetic data and the sample file that ships with pydicom. No patient data is included.
- Every push and pull request runs the traceability check, the full test suite and a container smoke test in GitHub Actions. The verification report is attached to each run as an artifact.

To run the tests:

```
pip install -r requirements.txt
pytest
```

## Documents

| Document | Purpose |
|---|---|
| [docs/SRS.md](docs/SRS.md) | Software requirements, with known limitations |
| [docs/traceability_matrix.md](docs/traceability_matrix.md) | Requirement-to-test matrix (generated) |
| [docs/risk_analysis.md](docs/risk_analysis.md) | Risk analysis in the ISO 14971 structure (draft) |
| [docs/software_classification.md](docs/software_classification.md) | IEC 62304 classification rationale (draft) |
| [docs/soup_list.md](docs/soup_list.md) | Third-party software and data |
| [docs/risk_notes.md](docs/risk_notes.md) | Working notes behind the risk analysis |

## Known limitations

- Burned-in text in the pixel data is not removed. Files that may contain it are flagged for manual review.
- Free-text attributes that the standard's table does not list are not scanned.
- Output files and folders keep the names of the input files, and `report.json` lists them. Names in real data can contain identifying text.
- Only the Basic Profile is implemented, not the Retain or Clean options.
- The quality thresholds are design parameters, not clinically validated values.
- A run that exits with status 0 may still contain flagged images. Review the reports.

The full list is in the SRS, and the risk analysis explains which limitations matter most.

## Roadmap

From the open actions in the risk analysis: a strict mode that fails the run on flags, options to rename output files and omit paths from the report, and an assessment of the re-identification risk of retained attributes. A Docker image and a continuous integration workflow are planned.

## Standards and attribution

DICOM is the registered trademark of the National Electrical Manufacturers Association (NEMA). The file `src/dicomguard/table_e1_1.csv` holds the data of Table E.1-1 of DICOM PS3.15 2025e as published by NEMA; its origin and a fingerprint of the source file are in `src/dicomguard/table_e1_1.source.txt`. Check NEMA's terms of use for the standard before reusing that data.

## Licence

MIT. See [LICENSE](LICENSE).
# dicom-guard: SOUP list (software of unknown provenance)

Each item is software that dicom-guard uses and did not develop. Versions are those in requirements.txt and the environment the tests were run in.

| Item | Version | Source | Purpose in dicom-guard | Requirements placed on the item | Known anomalies reviewed | Evidence of suitability |
|---|---|---|---|---|---|---|
| Python (CPython) | 3.12 | python.org | Runtime | Executes the code and standard library as documented | To complete: date and source of review | The whole test suite |
| numpy | 2.0.2 | PyPI (BSD licence) | Pixel arrays, percentile, cross product, noise estimate | Correct array arithmetic and percentile computation | To complete: date and source of review | REQ-006, REQ-021 to REQ-023 tests |
| pydicom | 2.4.4 | PyPI (MIT licence) | Reading and writing DICOM files, the attribute dictionary, UID generation, bundled sample data | Faithful reading and writing; correct dictionary and UID generation | To complete: date and source of review | Almost every test, and the table-driven test over every table row |
| pytest | 8.4.2 | PyPI (MIT licence) | Verification only; not part of the released tool | Runs tests and reports results correctly | To complete: date and source of review | Sabotage runs showing failures are detected |
| Docker base image python:3.12-slim | 3.12 (tag) | Docker Hub official image | Container runtime for the command-line tool | Provides Python 3.12 and pip | To complete: date and source of review | Container smoke test in CI |
| GitHub Actions: checkout, setup-python, upload-artifact | v7 (major tags) | github.com/actions | CI only; not part of the released tool | Check out the code, install Python, store the report | To complete: date and source of review | CI run results |

Transitive dependencies of pytest are pinned in requirements.txt (iniconfig, packaging, pluggy, Pygments, tomli, typing_extensions).

## External data

| Item | Edition | Source | Purpose | Control |
|---|---|---|---|---|
| DICOM PS3.15 Table E.1-1 | 2025e | dicom.nema.org (DocBook XML) | Source of the profile actions | src/dicomguard/table_e1_1.csv with src/dicomguard/table_e1_1.source.txt (edition, row count, SHA-256 of the source file); tools/extract_table.py; table-driven tests |

## Review procedure

For each item, before a release: read the release notes and the issue tracker for the pinned version, record the date, and note any anomaly that could affect the requirements above.
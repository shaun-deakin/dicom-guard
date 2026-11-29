# dicom-guard: Risk analysis (draft)

Status: draft. The ratings below are proposals for review by the author and must be challenged before use.

Method: the structure of ISO 14971:2019 (hazard, hazardous situation, harm, risk estimation, risk control, residual risk evaluation), applied as a learning exercise. dicom-guard is a data-preparation tool and not a medical device. Its hazards concern patient privacy and the integrity of data passed to downstream analysis.

## Intended use for this analysis

De-identification of DICOM image files in research and software-development settings, producing copies for further processing. Not intended for clinical decision making, and not intended for release of its output to third parties without a review of that output.

## Rating scales

Severity (S): 1 Negligible: rework only. 2 Minor: indirect identifiers exposed, or a misleading analysis result that would be noticed before use. 3 Serious: a patient can be directly identified, or an incorrect analysis result could be used without being noticed.

Probability (P): 1 Unlikely. 2 Possible. 3 Likely. Qualitative; there is no field data.

Risk = S x P. 1-2 Low: acceptable. 3-4 Medium: acceptable if the controls are implemented, verified and documented. 6-9 High: not acceptable without a further control or an explicit user instruction.

## Risk table

| ID | Hazard and hazardous situation | Harm | Before | Risk controls and verification | After |
|---|---|---|---|---|---|
| R1 | Identifying text is burned into the pixel data and remains. The file is released as de-identified (Patient Identity Removed is set to YES). | A patient is directly identified. | 3x2 = 6 High | REQ-007 flags files whose Burned In Annotation is YES or missing for manual review. The limitation is documented in the SRS. The flag is advisory and relies on the user. | 3x2 = 6 High. Not acceptable without a further control (open action 1). |
| R2 | Identifying free text in attributes that Table E.1-1 does not list remains. | A patient is directly or indirectly identified. | 3x2 = 6 High | REQ-018 covers every row of the table and REQ-017 covers every name, date and time. Unlisted free text is not scanned; the limitation is documented. | 3x1 = 3 Medium. The table lists the attributes the standard identifies as risky; unlisted free text is uncommon but possible. |
| R3 | A combination of retained attributes (manufacturer, model, software version, acquisition parameters, geometry) allows re-identification. | Indirect identification. | 2x2 = 4 Medium | None beyond the table's actions. Not assessed. | 2x2 = 4 Medium. Accepted with documentation (open action 4). |
| R4 | Replacement UIDs are derived from the original UIDs without a secret key, so a person holding an original UID can recompute its replacement. | Output can be linked to source data. | 2x1 = 2 Low | None needed: a person who holds the original UID already holds the source data. Documented. | 2x1 = 2 Low |
| R5 | Output files keep the folder and file names of the input (REQ-012), and report.json lists them. Real folder names may contain patient names or IDs. | Direct identifiers remain in the output. | 3x2 = 6 High | The report is written only to the output directory; documented in the risk notes. No control is implemented. | 3x2 = 6 High. Not acceptable without a further control (open action 2). |
| R6 | The tool overwrites or alters the original files. | Source data is lost or changed. | 2x2 = 4 Medium | REQ-005 (input never modified; verified by file hash), REQ-012, REQ-016 (output may not be the input folder or inside it). | 2x1 = 2 Low |
| R7 | A file that cannot be read stops the batch or is skipped without a record, so some data is neither processed nor reported. | Incomplete processing believed to be complete. | 2x2 = 4 Medium | REQ-013 (a result entry for every file, bad files isolated) and REQ-014 (exit status 1 when any file failed). | 2x1 = 2 Low |
| R8 | The tool alters pixel data. | Incorrect downstream analysis. | 3x2 = 6 High | REQ-006 (pixel arrays exactly equal before and after). The quality checks only read the pixels. | 3x1 = 3 Medium |
| R9 | Removing private attributes or blanking listed attributes removes information needed to interpret an image (for example contrast agent, vendor scaling or timing). | Misleading analysis; rework. | 2x2 = 4 Medium | Actions come only from the table (REQ-018). Pixel data and the standard rescale attributes are retained (REQ-004, REQ-006). The Retain options are not implemented; documented. | 2x2 = 4 Medium. Accepted with documentation. |
| R10 | Placeholder values (REQ-020) or removed sequences produce files that strict validators or downstream software reject or misread. | Rework; misleading metadata. | 2x2 = 4 Medium | REQ-020 (placeholders by value type), the table-driven test for every D row, documented limitation. | 1x2 = 2 Low |
| R11 | A new edition of the standard, or a library update, changes the table or the attribute dictionary so that newly listed attributes are not protected. | Patient identifying attributes remain. | 3x2 = 6 High | table_e1_1.csv with provenance and SHA-256; extraction script; table-driven test over every row, including rows unknown to the installed library (REQ-018); pinned versions; SOUP list. | 3x1 = 3 Medium |
| R12 | The quality thresholds are uncalibrated, so unusable images pass or usable images are flagged. | Misleading analysis, or lost data. | 2x2 = 4 Medium | Thresholds documented as design parameters; findings are warnings only (REQ-025); tests with synthetic images and one real slice (REQ-021 to REQ-023); no clinical claim. | 2x2 = 4 Medium. Accepted with documentation. |
| R13 | Exit status 0 is taken to mean quality-approved although quality findings are warnings. | Flagged data enters a downstream pipeline. | 2x2 = 4 Medium | REQ-025 (summary line and series_report.json); documented. | 2x2 = 4 Medium. See open action 3. |
| R14 | A defect or vulnerability in a third-party library (Python, numpy, pydicom) causes wrong output. | Privacy or integrity harm. | 3x1 = 3 Medium | Pinned versions in requirements.txt; SOUP list; tests exercise the library functions the tool uses. | 3x1 = 3 Medium |

## Residual risk evaluation

Two risks remain High after the implemented controls: R1 (burned-in text) and R5 (identifying folder and file names). Every other residual risk is Medium or Low. The tool is therefore acceptable for research and learning use only under these conditions: its output is reviewed before release, files flagged for manual review are inspected, and folder and file names are checked. It must not be described as guaranteeing de-identification.

## Open actions

1. R1: add an option that refuses to release, or exits non-zero for, files flagged for manual review; consider pixel scrubbing.
2. R5: add an option to rename output files (for example by sequence number or replaced UID) and to omit or hash paths in report.json.
3. R13: add a strict mode in which quality findings and manual-review flags change the exit status.
4. R3: assess the re-identification risk of the retained attributes.
5. Review all ratings in this document.
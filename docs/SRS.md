# dicom-guard: Software Requirements Specification

Version 0.1 (draft). Status: portfolio project, not validated for clinical or production use.

Reference standard: DICOM PS3.15 2025e, Annex E, Basic Application Level Confidentiality Profile (Table E.1-1). The table is held in src/dicomguard/table_e1_1.csv; its provenance is recorded in src/dicomguard/table_e1_1.source.txt.

## Requirements

REQ-001: The tool shall remove every attribute that the DICOM Basic Application Level Confidentiality Profile marks for removal (action X) from the output file.
Source: DICOM PS3.15 2025e, Annex E, Table E.1-1, Basic Application Level Confidentiality Profile.
Verification: Input a test file with synthetic values in attributes marked X. After anonymization, none of those attributes exist in the output file.

REQ-002: For every date, time, patient name and patient ID attribute listed in the profile, the tool shall apply the action the profile assigns (remove, replace with an empty value, or replace with a dummy value) so that no original value remains in the output file.
Source: DICOM PS3.15 2025e, Annex E, Table E.1-1, Basic Application Level Confidentiality Profile.
Verification: Input a test file with synthetic values in the date, time, Patient's Name, Patient ID and related attributes listed in the profile. After anonymization, each is absent, empty, or different from its original value, and none equals the original.

REQ-003: The tool shall apply the actions in REQ-001 and REQ-002 to every listed attribute wherever it appears, including inside sequence items at any nesting level.
Source: DICOM PS3.15 2025e, Annex E.1.1 (conformance paragraph preceding Table E.1-1a: listed attributes must be protected or retained whether at the top level or embedded in a sequence item); Note 4 to step 2.
Verification: Input a test file in which an attribute listed in the profile appears inside an item of a sequence the profile does not itself remove. After anonymization, that nested attribute is absent, empty, or different from its original value.

REQ-004: The tool shall leave unchanged every attribute that the profile does not mark for removal, blanking, replacement, or UID remapping, except as required by REQ-010, REQ-011, REQ-017 and REQ-019.
Source: DICOM PS3.15 2025e, Annex E, Table E.1-1, Basic Application Level Confidentiality Profile.
Verification: Input a test file containing attributes not marked for any action (for example Rows, Columns, Modality and Pixel Spacing). After anonymization, each of those attributes has the same value in the output file as in the input file.

REQ-005: The tool shall write anonymized output to a separate file and shall not modify the input file.
Source: Design rationale: preserve the integrity of the original data.
Verification: Compute a SHA-256 hash of a test file before running the tool and again after. The two hashes are identical, and the output is a different file path from the input.

REQ-006: The tool shall not alter the pixel data of the input file.
Source: Design rationale: image quality validation depends on unaltered pixel data.
Verification: Compare the pixel array of a test file before and after anonymization. The arrays are exactly equal (numpy.array_equal).

REQ-007: The tool shall flag, in its output report, any file whose Burned In Annotation attribute indicates burned-in annotation or is missing, as requiring manual review.
Source: DICOM PS3.15 2025e, Annex E.1.1, Step 2, Note 5, and Section E.3 (Clean Pixel Data Option). Design rationale: use of the Burned In Annotation attribute to flag files for manual review.
Verification: Input test files with the attribute set to YES, set to NO, and absent. The report flags the YES and absent files and does not flag the NO file.

REQ-008: For the Study Instance UID, Series Instance UID, SOP Instance UID and Frame of Reference UID attributes, the tool shall replace each original UID with a new UID such that the same original UID always yields the same replacement, and different original UIDs yield different replacements. (Other UID attributes are covered by REQ-018.)
Source: DICOM PS3.15 2025e, Annex E.1.1, Step 2, Note 3; action code U in Table E.1-1.
Verification: Anonymize two test files from the same study that have different SOP Instance UIDs. In the outputs, the Study Instance UIDs are identical to each other and different from the original, and the SOP Instance UIDs differ from each other and from their originals.

REQ-009: The tool shall ensure that no element of the output file's file meta header contains the original SOP Instance UID, and that the Media Storage SOP Instance UID in the header equals the SOP Instance UID in the output dataset.
Source: DICOM PS3.15 2025e, Annex E.1.1, Step 7 (file meta information must not leak identity); Step 5 (SOP Instance UID must be protected).
Verification: Anonymize a test file. In the output, the Media Storage SOP Instance UID differs from the original SOP Instance UID and equals the output dataset's SOP Instance UID, and no file meta element contains the original UID.

REQ-010: The tool shall set Patient Identity Removed (0012,0062) to YES in the output file and shall record a text description of the de-identification method in De-identification Method (0012,0063).
Source: DICOM PS3.15 2025e, Annex E.1.1, Step 6.
Verification: Anonymize a test file in which Patient Identity Removed is absent, and another in which it is NO. In each output, Patient Identity Removed is YES and De-identification Method is present and non-empty.

REQ-011: The tool shall remove every private attribute (any element with an odd group number), including those inside sequence items at any nesting level, from the output file.
Source: DICOM PS3.15 2025e, Table E.1-1, "Private Attributes" (gggg,eeee) with gggg odd, action X; Annex E.1.1 (listed attributes protected at all nesting levels).
Verification: Input a test file containing private attributes at the top level and inside a sequence item. After anonymization, no element with an odd group number remains anywhere in the output dataset.

REQ-012: The tool shall anonymize every file with the extension .dcm found in an input directory and its subdirectories, writing each result to a separate output directory at the same relative path, and shall not modify any file in the input directory.
Source: Design rationale: scans are normally delivered as folders of files; preserving the folder structure keeps studies and series intact (supports REQ-005 and REQ-008).
Verification: Anonymize a test folder containing .dcm files at the top level and in nested subfolders, plus one non-DICOM file. Every .dcm file appears in the output directory at the same relative path with its patient name blank, no output exists for the other file, and the hash of every file in the input directory is unchanged.

REQ-013: For each .dcm file found, the tool shall record a result containing the file's relative path, a status of "ok" or "error", the manual_review flag from REQ-007 for files that were processed, and an error message for files that failed. A file that cannot be read as DICOM shall not stop the processing of other files and shall not produce an output file.
Source: Design rationale: a batch run must neither abort on bad input nor skip files silently; per-file results make a run auditable.
Verification: Anonymize a folder containing two valid .dcm files and one .dcm file whose content is plain text. The returned results list has three entries. The two valid files have status "ok"; the bad file has status "error" and a non-empty message. The output folder contains the two valid files and no file for the bad one.

REQ-014: The tool shall provide a command-line interface, run as `python -m dicomguard INPUT_DIR OUTPUT_DIR`, that processes the input directory as specified in REQ-012 and REQ-013, writes the list of per-file results as JSON to report.json in the output directory, prints a one-line summary giving the number of files processed, ok, in error and needing manual review, and exits with status 0 if no file failed and 1 if at least one file failed. (Invalid directories are covered by REQ-015 and REQ-016; quality results by REQ-024 and REQ-025.)
Source: Design rationale: a batch tool needs a scriptable interface, a persistent record of each run, and an exit status that automated pipelines can act on.
Verification: Run the interface on a folder of valid files and on a folder that also contains an unreadable .dcm file. In both runs report.json exists and holds one entry per .dcm file, and the printed summary shows the correct ok and error counts. The exit status is 0 for the first folder and 1 for the second.

REQ-015: If the input directory does not exist or is not a directory, the command-line interface shall print an error message to standard error, exit with status 2, and not create the output directory.
Source: Design rationale: a run that processed nothing because of a bad path must not report success; exit status 2 follows the usual convention for usage errors.
Verification: Run the interface with a non-existent input directory. The exit status is 2, standard error contains a message, and the output directory does not exist afterwards.

REQ-016: The tool shall refuse to process a directory when the output directory is the same as, or inside, the input directory. The function anonymize_directory shall raise ValueError before reading or writing any file, and the command-line interface shall print an error message to standard error, exit with status 2, and not write report.json.
Source: Design rationale: protects the original data (supports REQ-005 and REQ-012); exit status 2 as in REQ-015.
Verification: Run the function and the interface with an output directory equal to the input directory and with an output directory inside it. The function raises ValueError, leaving the input directory's listing and file hashes unchanged. The interface exits with status 2, standard error is non-empty, and no report.json exists in the output directory.

REQ-017: After anonymization, the output dataset shall contain no element with value representation PN, DA, TM or DT that has a non-empty value, at any nesting level, other than the fixed placeholder values that REQ-020 requires for attributes with action D.
Source: DICOM PS3.15 2025e, Annex E, note following Table E.1-1a (Table E.1-1 is extensible, and de-identifiers may handle all dates and times by value representation); note on removing what is known to be a risk versus retaining only what is known to be safe. Handling of person names (PN) by value representation is design rationale.
Verification: Anonymize test files containing names, dates and times at the top level, inside sequences, and alongside private attributes. In each output, a scan of every element finds no PN, DA, TM or DT element with a non-empty value other than the REQ-020 placeholders.

REQ-018: For every attribute listed in Table E.1-1 other than the repeating-group and private attributes, the tool shall apply the action that the table's Basic Profile code assigns: remove for X, X/D and X/Z/U*; replace with an empty value for Z, Z/D, X/Z and X/Z/D; replace with a new UID derived from the original for U; and replace with a placeholder value as specified in REQ-020 for D. Repeating-group attributes ((50xx,xxxx), (60xx,3000) and (60xx,4000)) and private attributes shall be removed. The tool shall take these actions from the data file extracted from the standard (src/dicomguard/table_e1_1.csv), not from a hand-typed list.
Source: DICOM PS3.15 2025e, Table E.1-1, Basic Application Level Confidentiality Profile; extraction recorded in src/dicomguard/table_e1_1.source.txt.
Verification: For every row of the table whose attribute can be built in memory with a sample value, anonymize a dataset containing only that attribute. Rows with a remove action leave the attribute absent; rows with an empty-value action leave it absent or empty; rows with a UID action leave a different, non-empty value; rows with action D are checked as specified in REQ-020. The test fails if fewer than 640 rows were checked. The repeating-group attributes are checked by a separate test.

REQ-019: The tool shall remove the Source Application Entity Title (0002,0016), Sending Application Entity Title (0002,0017), Receiving Application Entity Title (0002,0018), Private Information Creator UID (0002,0100) and Private Information (0002,0102) elements from the file meta header; shall replace the Implementation Class UID and Implementation Version Name with values that identify this tool instead of the software that wrote the input file; shall write a 128-byte preamble consisting only of zero bytes; and shall keep every file meta element required to read the file.
Source: DICOM PS3.15 2025e, Annex E.1.1, Step 7 (the file meta information, including the 128-byte preamble, is replaced with a description of the de-identifying application, because Application Entity Titles, implementation information and private information can leak identity).
Verification: Anonymize a test file whose file meta header contains the five elements above, whose Implementation Class UID differs from this tool's, and whose preamble is not all zero. In the output file, none of the five elements is present, the first 128 bytes are zero, the Media Storage SOP Class UID and Transfer Syntax UID are still present, the Implementation Version Name identifies this tool, and the Implementation Class UID differs from the input's.

REQ-020: For every attribute whose Table E.1-1 Basic Profile code is D, the tool shall replace the value with a non-empty placeholder determined by the attribute's value representation: PN "ANONYMOUS"; DA "19000101"; TM "000000"; DT "19000101000000"; AS "000Y"; DS and IS "0"; US, UL, SS, SL, SV, UV and AT zero; FL and FD 0.0; LO, SH, ST, LT, UT, UC, CS and AE "ANONYMIZED"; UR "http://anonymized.invalid"; OB, OW, OD, OF, OL, OV and UN eight zero bytes; UI a new UID derived from the original as in REQ-008. An attribute with value representation SQ, or with a value representation that has no placeholder, shall be removed instead.
Source: DICOM PS3.15 2025e, Table E.1-1a (code D: a non-zero length value that may be a dummy and is consistent with the VR); Annex E.1.1 Step 2, Notes 1 and 2 (dummy values may be needed for Type 1 attributes, and the standard mandates no particular value); Annex E.1.3 (a conformance statement describes how dummy values are generated); Note 13 following Table E.1-1a (attributes not defined for the IOD may be removed).
Verification: Anonymize a dataset containing D attributes of several value representations and a D attribute that is a sequence. In the output, each non-sequence attribute holds its placeholder (or, for a UID, a derived UID that differs from the original and is the same on a second run), and the sequence is absent. The table-driven test of REQ-018 checks that every D row ends up non-empty and different from its input, and that sequence-valued rows are absent.

REQ-021: For a set of slices, the tool shall compute each slice's position as the projection of its Image Position (Patient) onto the normal of its Image Orientation (Patient), and shall report the number of slices, the median spacing, each gap (the position of the slice before it and the estimated number of missing slices) and the number of duplicate positions. The set shall be marked not ok if any spacing exceeds the median by more than 10% or if two slices share a position.
Source: Design rationale: missing or duplicated slices corrupt volumetric analysis. The 10% tolerance is a design parameter, not a clinical requirement.
Verification: Check sets of positions that are regular, unordered, with one gap, with a double gap, with a duplicate, with spacing variation inside the tolerance and with spacing variation outside it, and check the positions of an axial and a coronal slice and of the sample file. Results match the expected ok flag, gaps and duplicate counts.

REQ-022: The tool shall compute the contrast range of an image as the difference between its 99th and 1st percentile pixel values after applying Rescale Slope and Rescale Intercept, and shall mark an image not ok if that range is below 50.
Source: Design rationale: a flat or near-flat image carries no usable information for downstream analysis. The threshold of 50 is a design parameter, not clinically validated.
Verification: A flat image and an image with a single extreme pixel are not ok; an image with a wide range is ok; rescaling of the sample file matches its stored slope and intercept; the sample CT slice is ok.

REQ-023: The tool shall estimate the noise standard deviation of a 2-D image with Immerkaer's fast estimator, compute the ratio of the contrast range to that estimate, and mark the image not ok if the ratio is below 8. An image whose noise estimate is zero shall be ok. Images smaller than 3 x 3 pixels or not two-dimensional shall be rejected with ValueError.
Source: J. Immerkaer, "Fast noise variance estimation", Computer Vision and Image Understanding 64(2), 1996. Design rationale for the ratio and the threshold of 8 (pure noise scores about 4.7).
Verification: The estimate is within 10% of the known noise added to a synthetic image; a noise-free gradient has an estimate of zero and is ok; an image of pure noise is not ok; a clean image is ok; a 2 x 2 image raises ValueError; the sample CT slice is ok.

REQ-024: For each file that the tool anonymizes successfully, the tool shall record in that file's result the Series Instance UID of the output file, the slice position as defined in REQ-021 (or none if it cannot be computed), and the contrast and noise checks of REQ-022 and REQ-023 on the rescaled pixel data (or none if the file has no pixel data, or an error message if the checks cannot be computed). A failure of any of these computations shall not prevent the file from being anonymized and shall not change its status.
Source: Design rationale: quality information is only useful beside the files it describes, and a quality check must never cause data to go unprocessed or unreported.
Verification: Anonymize a folder of three slices; each result has the same non-empty series UID (different from the input's), positions 0, 5 and 10, and contrast and noise entries. Anonymize a file with no pixel data and a file with truncated pixel data; both have status ok, an output file exists, and the quality entry is none and an error message respectively.

REQ-025: The tool shall group the successfully processed files of a run by the Series Instance UID recorded under REQ-024, apply the slice spacing check of REQ-021 to each group, write the results to series_report.json in the output directory, and print a summary line giving the number of series, the number with slice problems, the number of images flagged by the contrast or noise checks and the number of images not checked. Quality findings shall not change the exit status defined in REQ-014.
Source: Design rationale: slice continuity can only be judged across files; findings are warnings so that data is never silently withheld or rejected.
Verification: Run the interface on a folder of one series with regular spacing and on one with a missing slice. series_report.json lists one series with the expected ok flag and gaps, the summary line shows the expected number of series with problems, and both runs exit with status 0.

## Out of scope and known limitations

- The tool does not detect or remove burned-in text in pixel data. It flags files for manual review.
- The tool implements the Basic Application Level Confidentiality Profile only. It does not implement any of the Retain or Clean options (for example, Retain Institution Identity or Clean Pixel Data).
- Actions come from table_e1_1.csv (PS3.15 2025e). The table is not read from the standard at run time. Moving to a new edition means re-running tools/extract_table.py and reviewing the differences.
- Rows with action D are replaced with fixed placeholders by value representation (REQ-020). The placeholders are not checked against IOD-specific constraints such as code lists or value ranges, so strict validators may still reject some outputs. Sequence-valued D rows are removed, which can leave a file that no longer conforms to its IOD when the IOD requires them.
- File meta elements other than those named in REQ-019 are retained. DICOMDIR files and group 0004 elements (Annex E.1.1, step 9) are not handled.
- The tool does not create an Encrypted Attributes Sequence, so the original values cannot be recovered from the output.
- Free-text attributes that the table does not list may contain identifying text. The tool does not scan them.
- Replacement UIDs are derived from the original UID without a secret key. A person who already knows an original UID can recompute its replacement.
- The table-driven test checks each attribute on its own, in memory, with a synthetic value. Real files may combine attributes in ways it does not exercise.
- The tool records the de-identification method as a text string only. It does not encode CID 7050 de-identification method codes.
- Files without a .dcm extension are not processed, even if they contain valid DICOM data.
- The command-line interface has no options for the report location.
- The overwrite check compares resolved paths. It does not detect an output location that reaches the input folder through a path alias the operating system does not resolve, such as some network shares. An output folder that contains the input folder is permitted.
- The quality thresholds (10% spacing tolerance, contrast range 50, range-to-noise ratio 8) are design parameters chosen for this portfolio project. They are not clinically validated and may not suit other modalities.
- The noise estimate comes from a single image and responds to sharp edges, so it can overstate noise in images with strong structure. The range-to-noise ratio is an indicator and not a calibrated signal-to-noise ratio.
- The quality checks are tested with synthetic images and one sample CT slice. Quality findings are warnings only: the tool has no option to fail a run on them, and a run that exits with status 0 may contain flagged images or series with gaps. Series are grouped by Series Instance UID only; files without slice position and orientation are not part of any slice check, and multi-frame or colour images are not checked for contrast and noise.
- Output files keep the relative paths and file names of the input files (REQ-012), and report.json lists them. Folder and file names in real data may contain identifying text; the tool does not alter them.
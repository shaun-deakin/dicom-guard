# Risk notes (working list for the risk management file)

Observed while building and testing dicom-guard. Each item needs a hazard, a cause, a control and a residual risk statement when the risk file is written.

1. Burned-in text in pixel data is not removed. REQ-007 flags files for manual review, but Patient Identity Removed is still set to YES.
2. Blanking Z and Z/D attributes can remove clinical context. Example: Contrast/Bolus Agent is blanked while Contrast/Bolus Route ("IV") is kept.
3. The REQ-017 sweep blanks any name, date or time the table does not list. This may remove clinically meaningful timing information.
4. Removing all private attributes may remove vendor data needed to interpret the image (REQ-011).
5. Replacement UIDs are derived without a secret key; anyone who knows an original UID can recompute its replacement (REQ-008, REQ-018).
6. report.json lists relative paths; folder and file names in real data can contain patient names or IDs.
7. D rows are replaced with fixed placeholders by value type (REQ-020). Placeholders are not checked against IOD-specific constraints (code lists, ranges), so strict validators may still reject some outputs. Sequence-valued D rows are removed, which can break IOD conformance.
8. Free-text attributes not listed in the table may contain identifying text.
9. The table changes between standard editions. New attributes may be unknown to the installed pydicom dictionary (39 rows were unknown in testing).
10. Combinations of retained attributes (manufacturer, model, acquisition parameters) may still allow re-identification. Not assessed.
11. The tool does not retain a recoverable link to the original data (no Encrypted Attributes Sequence).
12. Quality thresholds are uncalibrated. A passing result may be misread as clinical image quality, and a failing result may reject usable images.
13. Exit status 0 does not mean quality-approved. Quality findings are written to report.json and series_report.json and printed, but they do not change the exit status. An automated pipeline that checks only the status could pass flagged data downstream.
14. Output file and folder names are copied from the input and may contain patient names or IDs (REQ-012); report.json repeats them. See R5 in docs/risk_analysis.md.
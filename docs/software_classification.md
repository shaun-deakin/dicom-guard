# dicom-guard: Software safety classification (draft)

Edition applied: IEC 62304:2006 + A1:2015, the version in force at the time of writing, which classifies software as Class A, B or C. Check this against the standard text, which is not freely available; I have paraphrased its criteria. A second edition is in draft. As far as I could find, it replaces the three classes with process rigour levels and widens the scope to health software. The argument below is built on hazards and harm, so it carries over.

## Context

dicom-guard is not a medical device. The classification is applied as a practice exercise, to show the reasoning.

## Method

The class is chosen from the worst harm that a hazardous situation contributed to by the software could cause, assuming that the software fails. Risk controls outside the software can be taken into account.

- Class A: no injury or damage to health is possible.
- Class B: injury is possible but not serious.
- Class C: death or serious injury is possible.

## Analysis

The hazardous situations are listed in docs/risk_analysis.md (R1 to R14). Their harms are privacy harm (re-identification), loss or alteration of data, and misleading downstream analysis. None is injury or damage to health provided that the intended use excludes clinical decision making. The indirect paths are altered or low-quality images reaching an analysis (R8, R12, R13). They matter only if the output is used for patient care.

## Conclusion

Class A, on these conditions:

1. The intended use is limited to research and software development.
2. Output is not used for clinical decisions without independent checks.
3. The open actions in docs/risk_analysis.md for R1 and R5 are resolved or accepted by the user.

The classification must be re-evaluated if the intended use changes. If dicom-guard were embedded in a clinical analysis pipeline, R8 and R12 could contribute to serious harm, and Class B or C would have to be considered.

## Process note

The standard requires fewer activities for Class A than for B and C (for example in design documentation, unit verification and integration testing; check the standard's process table for the exact list). This project carries out more than the minimum on purpose: requirements, tests linked to requirements, a traceability matrix, a SOUP list, version control and a risk analysis.
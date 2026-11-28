import argparse
import json
import sys
from pathlib import Path

from dicomguard.anonymize import anonymize_directory
from dicomguard.quality import check_series, summarize_quality


def main(argv=None):
    parser = argparse.ArgumentParser(prog="dicomguard", description="De-identify DICOM files in a folder.")
    parser.add_argument("input_dir")
    parser.add_argument("output_dir")
    args = parser.parse_args(argv)

    input_dir = Path(args.input_dir)
    if not input_dir.is_dir():
        print(f"Error: input directory not found: {args.input_dir}", file=sys.stderr)
        return 2

    try:
        results = anonymize_directory(args.input_dir, args.output_dir)
    except ValueError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2

    series = check_series(results)

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "report.json").write_text(json.dumps(results, indent=2))
    (output_dir / "series_report.json").write_text(json.dumps(series, indent=2))

    ok = sum(1 for r in results if r["status"] == "ok")
    errors = sum(1 for r in results if r["status"] == "error")
    review = sum(1 for r in results if r.get("manual_review"))
    print(f"Processed {len(results)} files: {ok} ok, {errors} error, {review} need manual review")

    quality = summarize_quality(results, series)
    print(f"Quality: {quality['series']} series ({quality['series_with_problems']} with slice problems), "
          f"{quality['images_flagged']} images flagged, {quality['images_not_checked']} not checked")

    return 0 if errors == 0 else 1
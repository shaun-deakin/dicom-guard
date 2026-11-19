import argparse
import json
from pathlib import Path

from dicomguard.anonymize import anonymize_directory


def main(argv=None):
    parser = argparse.ArgumentParser(prog="dicomguard", description="De-identify DICOM files in a folder.")
    parser.add_argument("input_dir")
    parser.add_argument("output_dir")
    args = parser.parse_args(argv)

    results = anonymize_directory(args.input_dir, args.output_dir)

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "report.json").write_text(json.dumps(results, indent=2))

    ok = sum(1 for r in results if r["status"] == "ok")
    errors = sum(1 for r in results if r["status"] == "error")
    review = sum(1 for r in results if r.get("manual_review"))
    print(f"Processed {len(results)} files: {ok} ok, {errors} error, {review} need manual review")

    return 0 if errors == 0 else 1
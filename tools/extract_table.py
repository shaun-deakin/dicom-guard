"""Extract Table E.1-1 (Basic Application Level Confidentiality Profile)
from the DICOM PS3.15 DocBook XML into a CSV file, and record its provenance."""

import csv
import hashlib
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

NS = "{http://docbook.org/ns/docbook}"
XML_ID = "{http://www.w3.org/XML/1998/namespace}id"
CELLS_PER_ROW = 15


def clean(text):
    """Remove zero-width spaces and collapse all whitespace to single spaces."""
    return " ".join(text.replace("\u200b", "").split())


def extract(xml_path):
    root = ET.parse(xml_path).getroot()
    edition = clean(root.find(f"{NS}subtitle").text)
    for table in root.iter(f"{NS}table"):
        if table.get(XML_ID) == "table_E.1-1":
            rows = []
            for tr in table.iter(f"{NS}tr"):
                cells = [clean("".join(td.itertext())) for td in tr.iter(f"{NS}td")]
                if cells:  # the header row has no td cells
                    rows.append(cells)
            return edition, rows
    raise ValueError("table_E.1-1 not found in " + str(xml_path))


def main(xml_path, csv_path):
    edition, rows = extract(xml_path)
    for cells in rows:
        if len(cells) != CELLS_PER_ROW:
            raise ValueError(f"unexpected row length {len(cells)}: {cells}")

    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["name", "tag", "retired", "in_std_comp_iod", "basic_profile"])
        for cells in rows:
            writer.writerow(cells[:5])

    digest = hashlib.sha256(Path(xml_path).read_bytes()).hexdigest()
    notes = (
        f"Source: {edition}\n"
        "Table: E.1-1 Application Level Confidentiality Profile Attributes\n"
        "Columns kept: name, tag, retired, in_std_comp_iod, basic_profile\n"
        f"Rows: {len(rows)}\n"
        f"Source file SHA-256: {digest}\n"
        "Extracted by tools/extract_table.py\n"
    )
    Path(csv_path).with_suffix(".source.txt").write_text(notes, encoding="utf-8")
    print(f"{edition}: wrote {len(rows)} rows to {csv_path}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: python tools/extract_table.py PART15_XML OUTPUT_CSV")
    main(sys.argv[1], sys.argv[2])
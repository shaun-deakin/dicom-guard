import csv
import re
from pathlib import Path

TABLE_PATH = Path(__file__).with_name("table_e1_1.csv")

CODE_TO_ACTION = {
    "X": "remove",
    "X/D": "remove",
    "X/Z/U*": "remove",
    "Z": "blank",
    "Z/D": "blank",
    "X/Z": "blank",
    "X/Z/D": "blank",
    "U": "uid",
    "D": "dummy",
    "K": "keep",
    "C": "keep",
}


def _load():
    exact = {}
    patterns = []
    with TABLE_PATH.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            action = CODE_TO_ACTION[row["basic_profile"]]
            digits = row["tag"].split(")")[0].lstrip("(").replace(",", "")
            if "g" in digits:      # the private attributes row: handled in action_for
                continue
            if "x" in digits:      # repeating groups such as 50xx and 60xx
                patterns.append((re.compile("^" + digits.replace("x", "[0-9A-F]") + "$"), action))
            else:
                exact[digits] = action
    return exact, patterns


_EXACT, _PATTERNS = _load()


def action_for(tag):
    tag = int(tag)
    group = tag >> 16
    if group % 2 == 1:
        return "remove"                  # private attribute
    key = format(tag, "08X")
    if key in _EXACT:
        return _EXACT[key]
    for pattern, action in _PATTERNS:
        if pattern.match(key):
            return action
    return None
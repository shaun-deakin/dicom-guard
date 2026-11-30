import importlib.util
import sys
from pathlib import Path

TOOLS = Path(__file__).parent.parent / "tools"
sys.path.insert(0, str(TOOLS))  # verification_report.py imports traceability from its own folder
spec = importlib.util.spec_from_file_location("verification_report", TOOLS / "verification_report.py")
verification_report = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verification_report)

JUNIT = """<?xml version="1.0" encoding="utf-8"?>
<testsuites><testsuite name="pytest" errors="1" failures="1" skipped="2" tests="10">
<testcase classname="tests.test_a" name="test_ok"/>
<testcase classname="tests.test_a" name="test_bad"><failure message="x">t</failure></testcase>
<testcase classname="tests.test_a" name="test_err"><error message="y">t</error></testcase>
</testsuite></testsuites>
"""

FACTS = {"commit": "abc1234", "tree": "clean", "date": "2026-01-01 00:00",
         "python": "3.12", "platform": "test", "packages": "numpy 1"}
CLEAN = {"tests": 5, "failures": 0, "errors": 0, "skipped": 0, "failed_names": []}


def render(results, problems=()):
    return verification_report.render_report(
        FACTS, results, {"REQ-001": {}}, {"REQ-001": ["t"]}, list(problems), "notes")


def test_junit_results_are_parsed(tmp_path):
    path = tmp_path / "junit.xml"
    path.write_text(JUNIT)
    results = verification_report.parse_junit(path)
    assert (results["tests"], results["failures"], results["errors"], results["skipped"]) == (10, 1, 1, 2)
    assert results["failed_names"] == ["tests.test_a::test_bad", "tests.test_a::test_err"]


def test_report_verdict_follows_the_results():
    assert "**PASS**" in render(CLEAN)
    assert "**FAIL**" in render(dict(CLEAN, failures=1))
    assert "**FAIL**" in render(CLEAN, problems=["REQ-001 has no test"])
    assert "**FAIL**" in render(None)
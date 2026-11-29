import importlib.util
import textwrap
from pathlib import Path

TOOL = Path(__file__).parent.parent / "tools" / "traceability.py"
spec = importlib.util.spec_from_file_location("traceability", TOOL)
traceability = importlib.util.module_from_spec(spec)
spec.loader.exec_module(traceability)

# The sample text is indented inside the strings on purpose: the tool looks for "def test_"
# at the start of a line, and it must not mistake this sample for real tests.
SRS_TEXT = textwrap.dedent("""\
    REQ-001: First.
    Source: a.
    Verification: b.

    REQ-002: Second, no verification.
    Source: a.

    REQ-003: Third, no test.
    Source: a.
    Verification: b.
    """)

TEST_TEXT = textwrap.dedent("""\
    def test_req001_ok():
        pass

    def test_req002_ok():
        pass

    def test_req099_unknown():
        pass

    def test_unlinked():
        pass
    """)


def test_requirements_are_parsed(tmp_path):
    srs = tmp_path / "SRS.md"
    srs.write_text(SRS_TEXT)
    requirements = traceability.read_requirements(srs)
    assert list(requirements) == ["REQ-001", "REQ-002", "REQ-003"]
    assert requirements["REQ-001"]["source"] is True
    assert requirements["REQ-002"]["verification"] is False


def test_gaps_are_reported(tmp_path):
    (tmp_path / "SRS.md").write_text(SRS_TEXT)
    (tmp_path / "test_x.py").write_text(TEST_TEXT)
    requirements = traceability.read_requirements(tmp_path / "SRS.md")
    tests = traceability.read_tests(tmp_path)
    links, unknown, unlinked = traceability.link(requirements, tests)
    problems = traceability.find_problems(requirements, links, unknown)
    assert "REQ-002 has no Verification line" in problems
    assert "REQ-003 has no test" in problems
    assert "test_x.py::test_req099_unknown refers to REQ-099, which is not in the SRS" in problems
    assert unlinked == ["test_x.py::test_unlinked"]


def test_repository_traceability_is_complete_and_current():
    requirements, links, unlinked, problems = traceability.build()
    assert problems == []
    committed = traceability.OUTPUT.read_text(encoding="utf-8")
    assert committed == traceability.render_matrix(requirements, links, unlinked, problems), (
        "docs/traceability_matrix.md is out of date: run python tools/traceability.py"
    )
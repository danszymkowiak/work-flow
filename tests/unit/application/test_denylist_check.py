from work_flow.application.denylist_check import DenylistReport, check_files
from work_flow.domain.denylist import Match

FILES = {"a.txt": "clean\n", "b.txt": "has acme\n"}


def test_reports_matches_across_files() -> None:
    report = check_files(["a.txt", "b.txt"], "acme\n", FILES.__getitem__)

    assert report == DenylistReport(matches=[Match("b.txt", 1, "acme")], warnings=[])
    assert report.failed


def test_clean_files_pass() -> None:
    report = check_files(["a.txt"], "acme\n", FILES.__getitem__)

    assert not report.failed
    assert report.warnings == []


def test_missing_denylist_passes_with_a_warning_and_reads_nothing() -> None:
    read_paths: list[str] = []

    def reader(path: str) -> str:
        read_paths.append(path)
        return FILES[path]

    report = check_files(["b.txt"], None, reader)

    assert not report.failed
    assert len(report.warnings) == 1
    assert read_paths == []


def test_empty_denylist_warns_that_nothing_is_checked() -> None:
    report = check_files(["b.txt"], "# only comments\n", FILES.__getitem__)

    assert not report.failed
    assert len(report.warnings) == 1

"""Tests for the static HTML results page."""

import json
import os

import pytest

import importlib

cli_module = importlib.import_module("rsmetacheck.cli")
from rsmetacheck.detect_pitfalls_main import detect_all_pitfalls
from rsmetacheck.report import build_report_html, build_repository_record, extract_analyzed_files


def _somef_data(repo_name="owner/repo", version="2.0.0", release_tag="1.0.0"):
    return {
        "full_name": [{"result": {"value": repo_name}}],
        "code_repository": [{"result": {"value": f"https://github.com/{repo_name}"}}],
        "version": [
            {
                "source": f"https://raw.githubusercontent.com/{repo_name}/main/codemeta.json",
                "result": {"value": version},
            }
        ],
        "releases": [{"tag": release_tag}],
        "programming_languages": [
            {
                "source": f"https://raw.githubusercontent.com/{repo_name}/main/DESCRIPTION",
                "result": {"value": "R"},
            }
        ],
        "license": [
            {
                "source": f"https://raw.githubusercontent.com/{repo_name}/main/LICENSE.md",
                "result": {"value": "MIT"},
            }
        ],
        "readme_url": [
            {
                "source": f"https://raw.githubusercontent.com/{repo_name}/main/README.md",
                "result": {"value": f"https://github.com/{repo_name}#readme"},
            }
        ],
    }


@pytest.fixture(autouse=True)
def _mock_network(monkeypatch):
    monkeypatch.setattr(
        "rsmetacheck.utils.json_ld_utils.fetch_latest_commit_id",
        lambda url: "abc1234567890",
    )
    monkeypatch.setattr(
        "rsmetacheck.utils.json_ld_utils.fetch_latest_release_tag",
        lambda url, use_cache=True: "v1.2.3",
    )


def _write(tmp_path, name, payload):
    path = tmp_path / name
    path.write_text(json.dumps(payload))
    return path


def test_extract_analyzed_files_separates_metadata_and_supporting():
    files = extract_analyzed_files(_somef_data())

    assert "codemeta.json" in files["metadata"]
    assert "DESCRIPTION" in files["metadata"]
    assert "LICENSE.md" in files["supporting"]
    assert "README.md" in files["supporting"]


def test_build_repository_record_reports_version_commit_and_files():
    record = build_repository_record(
        somef_data=_somef_data(),
        file_name="repo_1.json",
        pitfall_results=[],
        languages=["R"],
        latest_version="v1.2.3",
        commit_id="abc1234567890",
    )

    assert record["name"] == "owner/repo"
    assert record["latest_version"] == "v1.2.3"
    assert record["commit_id"] == "abc1234567890"
    assert "codemeta.json" in record["files"]["metadata"]
    assert record["languages"] == ["R"]


def test_build_repository_record_falls_back_to_somef_release_tag():
    record = build_repository_record(
        somef_data=_somef_data(release_tag="1.0.0"),
        file_name="repo_1.json",
        pitfall_results=[],
        languages=[],
        latest_version="Unknown",
        commit_id="Unknown",
    )

    assert record["latest_version"] == "1.0.0"


def test_report_html_escapes_repository_content():
    data = _somef_data(repo_name="owner/<script>alert(1)</script>")
    record = build_repository_record(
        somef_data=data,
        file_name="repo_1.json",
        pitfall_results=[],
        languages=[],
        latest_version="v1",
        commit_id="abc",
    )

    document = build_report_html([record], [], total_repos=1)

    assert "<script>alert(1)</script>" not in document
    assert "&lt;script&gt;" in document


def _check(code, count):
    key = "warning_code" if code.startswith("W") else "pitfall_code"
    desc_key = "warning_desc" if code.startswith("W") else "pitfall_desc"
    return {key: code, desc_key: f"Description for {code}", "count": count, "percentage": 50.0}


def test_checks_table_omits_zero_count_checks():
    document = build_report_html(
        [],
        [_check("P001", 3), _check("P002", 0), _check("W001", 0)],
        total_repos=6,
    )

    assert "P001" in document
    assert ">P002<" not in document
    assert ">W001<" not in document


def test_checks_table_shows_empty_state_when_nothing_fired():
    document = build_report_html([], [_check("P001", 0)], total_repos=1)

    assert "No pitfalls or warnings detected in this run." in document
    assert ">P001<" not in document


def test_detect_all_pitfalls_writes_report_by_default_when_path_given(tmp_path):
    somef_file = _write(tmp_path, "repo_1.json", _somef_data())
    report_file = tmp_path / "report.html"

    detect_all_pitfalls(
        [somef_file],
        tmp_path / "pitfalls",
        tmp_path / "summary.json",
        report_output=report_file,
    )

    assert report_file.exists()
    document = report_file.read_text()
    assert "owner/repo" in document
    assert "v1.2.3" in document
    assert "codemeta.json" in document
    assert "Latest release" in document
    assert "Metadata files analyzed" in document


def test_repo_card_renders_warning_with_evidence_and_fix():
    data = {
        "full_name": [{"result": {"value": "owner/repo"}}],
        "code_repository": [{"result": {"value": "https://github.com/owner/repo"}}],
    }
    record = build_repository_record(
        somef_data=data,
        file_name="repo_1.json",
        pitfall_results=[{"has_warning": True, "pitfall_code": "W004"}],
        languages=["Python"],
        latest_version="v1",
        commit_id="abc",
    )

    document = build_report_html(
        [record],
        [{"warning_code": "W004", "warning_desc": "Languages lack versions", "count": 1, "percentage": 100.0}],
        total_repos=1,
    )

    assert "W004" in document
    assert "W004 detected:" in document
    assert "Languages lack versions" in document
    assert "1 finding" in document
    assert '<details class="repo" open' in document
    assert 'class="chevron"' in document


def test_detect_all_pitfalls_skips_report_without_path(tmp_path):
    somef_file = _write(tmp_path, "repo_1.json", _somef_data())

    detect_all_pitfalls(
        [somef_file],
        tmp_path / "pitfalls",
        tmp_path / "summary.json",
    )

    assert not list(tmp_path.glob("*.html"))


def _run_cli(monkeypatch, argv):
    from unittest.mock import MagicMock

    run_analysis_mock = MagicMock()
    monkeypatch.setattr("sys.argv", ["rsmetacheck"] + argv)
    monkeypatch.setattr(cli_module, "ensure_somef_configured", lambda: True)
    monkeypatch.setattr(cli_module, "run_analysis", run_analysis_mock)
    monkeypatch.setattr(cli_module, "_exit_on_findings", lambda *a: None)
    cli_module.cli()
    return run_analysis_mock


def test_cli_enables_html_report_by_default(monkeypatch, tmp_path):
    somef_file = _write(tmp_path, "somef.json", _somef_data())

    run_analysis_mock = _run_cli(
        monkeypatch,
        ["--skip-somef", "--input", str(somef_file)],
    )

    kwargs = run_analysis_mock.call_args.kwargs
    assert kwargs["report_output"] == os.path.join(os.getcwd(), "analysis_report.html")


def test_cli_no_report_disables_html_page(monkeypatch, tmp_path):
    somef_file = _write(tmp_path, "somef.json", _somef_data())

    run_analysis_mock = _run_cli(
        monkeypatch,
        ["--skip-somef", "--input", str(somef_file), "--no-report"],
    )

    assert run_analysis_mock.call_args.kwargs["report_output"] is None


def test_cli_custom_report_output_and_title(monkeypatch, tmp_path):
    somef_file = _write(tmp_path, "somef.json", _somef_data())
    target = tmp_path / "custom" / "page.html"

    run_analysis_mock = _run_cli(
        monkeypatch,
        [
            "--skip-somef",
            "--input",
            str(somef_file),
            "--report-output",
            str(target),
            "--report-title",
            "Batch 2026-11",
        ],
    )

    kwargs = run_analysis_mock.call_args.kwargs
    assert kwargs["report_output"] == str(target)
    assert kwargs["report_title"] == "Batch 2026-11"

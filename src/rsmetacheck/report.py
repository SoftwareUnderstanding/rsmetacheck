"""Static HTML results page for rsmetacheck analyses.

The page is a single self-contained file (no external assets, no JavaScript
dependencies) that summarises every repository analysed in a run: its latest
release, latest commit, the metadata files that were actually available to the
detectors, the programming languages found, and every pitfall/warning raised
with its evidence and suggestion.

The visual world is the OEG/UPM lab report: warm paper, a deep institutional-
blue masthead, and findings set like a supervisor's correction marks — each
one carrying the evidence that produced it and the fix to apply.
"""

from __future__ import annotations

import html
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Union

from rsmetacheck import __version__ as rsmetacheck_version


# Filenames that carry package/project metadata and are therefore the primary
# inputs of the detectors. Matched case-insensitively against the basename of
# every `source` referenced by SoMEF.
METADATA_FILENAMES = {
    "codemeta.json",
    "codemeta.jsonld",
    "citation.cff",
    "package.json",
    "composer.json",
    "bower.json",
    "pyproject.toml",
    "setup.py",
    "setup.cfg",
    "description",
    "namespace",
    "pom.xml",
    "build.gradle",
    "cargo.toml",
    "package.xml",
    "go.mod",
    "gemfile",
    "environment.yml",
    "requirements.txt",
    "metadata.yml",
    "metadata.yaml",
    "zenodo.json",
    ".zenodo.json",
    "project.toml",
}

# Files that are read by the detectors but are not metadata descriptors.
SUPPORTING_FILENAMES = {
    "license",
    "license.md",
    "license.txt",
    "licence",
    "licence.md",
    "licence.txt",
    "copying",
    "readme",
    "readme.md",
    "readme.rst",
    "readme.txt",
    "readme.org",
    "readme.rmd",
    "readme.qmd",
    "authors",
    "authors.md",
    "authors.txt",
    "contributors",
    "contributors.md",
    "contributing.md",
    "code_of_conduct.md",
}

# The OEG/UPM lab-report world: warm paper, deep institutional blue for the
# frame and structure, engineering red reserved for findings (the correction
# mark). Light is a report on a desk under daylight; dark is the same report
# read late at a terminal.
_CSS = """
:root {
  --paper: #f7f4ec;
  --paper-raised: #fdfbf5;
  --ink: #1a1f28;
  --muted: #5b6370;
  --line: #dcd5c4;
  --line-strong: #b9b09a;
  --blue: #3974b4;
  --blue-ink: #ffffff;
  --blue-dim: #d6e4f3;
  --red: #ef2818;
  --serif: Georgia, "Iowan Old Style", "Charter", "Times New Roman", serif;
  --mono: ui-monospace, SFMono-Regular, Menlo, Consolas, "Liberation Mono", monospace;
  --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  color-scheme: light;
}
:root[data-theme="dark"] {
  --paper: #10141b;
  --paper-raised: #161b24;
  --ink: #e7e9ee;
  --muted: #98a1b0;
  --line: #2a3040;
  --line-strong: #3a4254;
  --blue: #7fb0e8;
  --blue-ink: #e7e9ee;
  --blue-dim: #8ea6c6;
  --red: #f0716a;
  color-scheme: dark;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    --paper: #10141b;
    --paper-raised: #161b24;
    --ink: #e7e9ee;
    --muted: #98a1b0;
    --line: #2a3040;
    --line-strong: #3a4254;
    --blue: #7fb0e8;
    --blue-ink: #e7e9ee;
    --blue-dim: #8ea6c6;
    --red: #f0716a;
    color-scheme: dark;
  }
}
* { box-sizing: border-box; }
::selection { background: #cfe0f2; color: #1f4470; }
:root[data-theme="dark"] ::selection { background: #2a4a7a; color: #ffffff; }
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) ::selection { background: #2a4a7a; color: #ffffff; }
}
html { scrollbar-color: var(--line-strong) var(--paper); }
body {
  margin: 0;
  background: var(--paper);
  color: var(--ink);
  font: 16px/1.6 var(--serif);
  -webkit-font-smoothing: antialiased;
  text-rendering: optimizeLegibility;
}
a { color: var(--blue); text-decoration: none; }
a:hover { text-decoration: underline; text-underline-offset: 3px; text-decoration-thickness: 1px; }
code { font-family: var(--mono); }

:focus-visible { outline: 2px solid var(--blue); outline-offset: 2px; border-radius: 2px; }

/* --- Masthead (the deep-blue title page) --- */
.masthead { background: #3974b4; color: var(--blue-ink); border-bottom: 3px solid var(--red); }
:root[data-theme="dark"] .masthead { background: #0b1f3a; }
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) .masthead { background: #0b1f3a; }
}
.mast-inner { max-width: 1000px; margin: 0 auto; padding: 26px 28px 22px; }
.mast-top { display: flex; justify-content: space-between; gap: 16px; align-items: baseline; }
.org { font: 600 11px/1.4 var(--mono); letter-spacing: .14em; text-transform: uppercase; color: var(--blue-dim); }
.ver { font: 600 11px/1.4 var(--mono); letter-spacing: .06em; color: var(--blue-dim); white-space: nowrap; }
.mast-tools { display: flex; align-items: center; gap: 12px; }
.theme-toggle {
  font: 600 11px/1 var(--mono); letter-spacing: .08em; text-transform: uppercase;
  color: var(--blue-ink); background: transparent; border: 1px solid var(--blue-dim);
  border-radius: 3px; padding: 7px 10px; cursor: pointer;
}
.theme-toggle:hover { background: rgba(255, 255, 255, .14); }
.mast-title { margin: 12px 0 0; font: 600 27px/1.15 var(--serif); letter-spacing: -.01em; color: #ffffff; }
.mast-sub { margin: 8px 0 0; font: 13px/1.5 var(--mono); color: var(--blue-dim); }
.mast-config { margin: 10px 0 0; font: 12px/1.5 var(--mono); color: var(--blue-dim); }

/* --- The figure line (counts, not cards) --- */
.figline { max-width: 1000px; margin: 0 auto; padding: 0 28px; display: flex; border-bottom: 1px solid var(--line-strong); }
.fig { flex: 1 1 0; padding: 14px 20px 14px 0; border-right: 1px solid var(--line); }
.fig:last-child { border-right: 0; }
.fig + .fig { padding-left: 20px; }
.fig-num { font: 600 26px/1 var(--mono); letter-spacing: -.02em; color: var(--blue); display: block; }
.fig-denom { font-size: 15px; font-weight: 400; color: var(--muted); }
.fig-label { font: 600 10.5px/1.5 var(--mono); letter-spacing: .12em; text-transform: uppercase; color: var(--muted); display: block; margin-top: 6px; }

/* --- The document column --- */
.doc { max-width: 1000px; margin: 0 auto; padding: 0 28px 40px; }
.sec-head { display: flex; align-items: baseline; gap: 14px; margin: 40px 0 4px; padding-bottom: 8px; border-bottom: 2px solid var(--ink); }
.sec-head h2 { margin: 0; font: 600 18px/1.2 var(--serif); letter-spacing: -.01em; }
.sec-note { margin-left: auto; font: 12px/1 var(--mono); color: var(--muted); white-space: nowrap; }

/* --- Check catalog table --- */
.check-table { width: 100%; border-collapse: collapse; margin-top: 14px; font: 13.5px/1.5 var(--sans); }
.check-table th {
  text-align: left; font: 600 10.5px/1.4 var(--mono); letter-spacing: .12em; text-transform: uppercase;
  color: var(--muted); padding: 8px 12px 8px 0; border-bottom: 1px solid var(--line-strong);
  position: sticky; top: 0; background: var(--paper);
}
.check-table td { padding: 9px 12px 9px 0; border-bottom: 1px solid var(--line); vertical-align: top; }
.check-table th.num, .check-table td.num { text-align: right; font-family: var(--mono); font-size: 12.5px; white-space: nowrap; }
.check-table td.desc { color: var(--muted); font-family: var(--serif); }
.check-table tbody tr { cursor: pointer; }
.check-table tbody tr:hover td { background: var(--paper-raised); }
.fcode { font: 600 12px/1 var(--mono); letter-spacing: .03em; }
.fcode a { color: inherit; text-decoration: none; }
.fcode a:hover { text-decoration: underline; text-underline-offset: 2px; text-decoration-thickness: 1px; }
tr.pitfall .fcode { color: var(--red); }
tr.warning .fcode { color: var(--blue); }

/* --- Toolbar --- */
.toolbar { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin: 16px 0 22px; }
input[type="search"], select {
  font: 13.5px/1.4 var(--sans); color: var(--ink); background: var(--paper-raised);
  border: 1px solid var(--line-strong); border-radius: 3px; padding: 8px 10px;
}
input[type="search"] { flex: 1 1 260px; min-width: 200px; }
input[type="search"]::placeholder { color: var(--muted); }
input[type="search"]:focus-visible, select:focus-visible { outline: 2px solid var(--blue); outline-offset: 1px; }
.toggle-all {
  font: 600 11px/1 var(--mono); letter-spacing: .08em; text-transform: uppercase; color: var(--blue);
  background: transparent; border: 1px solid var(--line-strong); border-radius: 3px; padding: 10px 12px; cursor: pointer;
}
.toggle-all:hover { background: var(--paper-raised); }

/* --- Repository entries (collapsible) --- */
.repo { border-top: 1px solid var(--line-strong); }
.repo-head { display: flex; align-items: center; gap: 12px; padding: 20px 0 0; cursor: pointer; list-style: none; }
.repo-head::-webkit-details-marker { display: none; }
.repo-head .chevron {
  width: 9px; height: 9px; flex: 0 0 auto; margin-top: 2px;
  border: solid var(--blue); border-width: 0 2px 2px 0;
  transform: rotate(-45deg);
  transition: transform .15s ease;
}
.repo[open] > .repo-head .chevron { transform: rotate(45deg); }
.repo-name { flex: 1; margin: 0; font: 600 20px/1.2 var(--serif); letter-spacing: -.01em; }
.repo-name a { color: var(--ink); }
.repo-status { font: 600 11px/1.6 var(--mono); letter-spacing: .08em; text-transform: uppercase; white-space: nowrap; }
.repo-status.has { color: var(--red); }
.repo-status.clean { color: var(--blue); }
.repo-body { padding-bottom: 4px; }

.repo-meta { display: flex; flex-wrap: wrap; gap: 6px 26px; margin: 12px 0 0; }
.meta-item { display: flex; gap: 8px; align-items: baseline; }
.meta-item dt { font: 600 10.5px/1.4 var(--mono); letter-spacing: .1em; text-transform: uppercase; color: var(--muted); }
.meta-item dd { margin: 0; font: 13px/1.5 var(--mono); }

.files { margin-top: 14px; }
.flabel { display: block; font: 600 10.5px/1.4 var(--mono); letter-spacing: .1em; text-transform: uppercase; color: var(--muted); margin-bottom: 7px; }
.support-files { margin-top: 10px; }
.chip {
  display: inline-block; font: 12px/1.8 var(--mono); padding: 0 8px; margin: 0 7px 7px 0;
  border: 1px solid var(--line-strong); border-radius: 3px; color: var(--ink); background: var(--paper-raised);
}
.chip.support { color: var(--muted); border-style: dashed; }
.muted { color: var(--muted); }

/* --- Findings: the correction marks --- */
.findings { list-style: none; margin: 16px 0 0; padding: 0; }
.finding { padding: 0 0 4px 18px; margin: 14px 0; border-left: 3px solid var(--red); }
.finding.warning { border-left-color: var(--blue); }
.finding-head { display: flex; gap: 10px; align-items: baseline; flex-wrap: wrap; }
.finding .fcode { color: var(--red); }
.finding.warning .fcode { color: var(--blue); }
.ftype { font: 600 10px/1.6 var(--mono); letter-spacing: .1em; text-transform: uppercase; padding: 0 5px; border: 1px solid currentColor; border-radius: 2px; }
.ftype.pitfall { color: var(--red); }
.ftype.warning { color: var(--blue); }
.fdesc { font: 15px/1.5 var(--serif); color: var(--muted); }
.evidence { margin: 8px 0 0; font: 12.5px/1.6 var(--mono); overflow-wrap: anywhere; }
.fix { margin: 8px 0 10px; font: 15px/1.55 var(--serif); color: var(--muted); }
.fix-label { font: 600 10px/1 var(--mono); letter-spacing: .12em; text-transform: uppercase; color: var(--red); margin-right: 8px; }
.finding.warning .fix-label { color: var(--blue); }
.clean-line { margin: 16px 0 0; font: 15px/1.5 var(--serif); color: var(--blue); }

footer { max-width: 1000px; margin: 0 auto; padding: 28px 28px 52px; border-top: 1px solid var(--line-strong); font: 12px/1.6 var(--mono); color: var(--muted); }
footer .sep { padding: 0 8px; }

.hidden { display: none; }

/* --- Motion: theme continuity + reduced motion --- */
html.theming, html.theming * {
  transition: background-color 220ms ease, color 220ms ease, border-color 220ms ease;
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    transition-duration: 0.01ms !important;
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    scroll-behavior: auto !important;
  }
}

@media (max-width: 640px) {
  .mast-inner, .figline, .doc, footer { padding-left: 18px; padding-right: 18px; }
  .figline { flex-wrap: wrap; }
  .fig { flex: 1 1 40%; padding: 12px 12px 12px 0; }
  .fig + .fig { padding-left: 12px; }
  .fig:nth-child(2n) { border-right: 0; }
  .repo-meta { flex-direction: column; gap: 4px; }
  .sec-head { flex-wrap: wrap; }
  .sec-note { margin-left: 0; }
  .mast-top { flex-direction: column; gap: 2px; }
  /* The catalog's Type column is redundant on narrow screens: the code's
     color already encodes pitfall vs warning, and reclaiming it keeps the
     Check description at a readable measure instead of a 5-line strip. */
  .check-table th:nth-child(2),
  .check-table td:nth-child(2) { display: none; }
}
"""


def _basename(source: str) -> str:
    """Return the filename part of a (usually raw.githubusercontent) URL/path."""
    cleaned = str(source).strip().split("?", 1)[0].split("#", 1)[0]
    if "/" in cleaned:
        cleaned = cleaned.rsplit("/", 1)[-1]
    return cleaned


def _entry_sources(entry: Any) -> Iterable[str]:
    if not isinstance(entry, dict):
        return []
    collected: List[str] = []
    value = entry.get("source")
    if isinstance(value, str) and value:
        collected.append(value)
    elif isinstance(value, list):
        collected.extend(v for v in value if isinstance(v, str) and v)
    result = entry.get("result")
    if isinstance(result, dict):
        collected.extend(_entry_sources(result))
    return collected


def extract_analyzed_files(somef_data: Dict[str, Any]) -> Dict[str, List[str]]:
    """Return the metadata and supporting files SoMEF read for a repository.

    Only files that actually produced extracted metadata are reported, which
    is what the detectors had available when they ran.
    """
    metadata: List[str] = []
    supporting: List[str] = []
    seen = set()

    for key, value in somef_data.items():
        if key == "somef_provenance" or not isinstance(value, list):
            continue
        for entry in value:
            for source in _entry_sources(entry):
                name = _basename(source)
                if not name or name.lower() in seen:
                    continue
                seen.add(name.lower())
                lowered = name.lower()
                if lowered in METADATA_FILENAMES:
                    metadata.append(name)
                elif lowered in SUPPORTING_FILENAMES:
                    supporting.append(name)

    def _sort_key(value: str) -> str:
        return value.lower()

    metadata.sort(key=_sort_key)
    supporting.sort(key=_sort_key)
    return {"metadata": metadata, "supporting": supporting}


def _first_value(somef_data: Dict[str, Any], key: str) -> Optional[str]:
    entries = somef_data.get(key)
    if not isinstance(entries, list):
        return None
    for entry in entries:
        if isinstance(entry, dict):
            result = entry.get("result")
            if isinstance(result, dict) and isinstance(result.get("value"), str):
                return result["value"]
    return None


def _release_tag_from_somef(somef_data: Dict[str, Any]) -> Optional[str]:
    releases = somef_data.get("releases")
    if not isinstance(releases, list):
        return None
    for release in releases:
        if not isinstance(release, dict):
            continue
        tag = release.get("tag")
        if not tag and isinstance(release.get("result"), dict):
            tag = release["result"].get("tag")
        if isinstance(tag, str) and tag.strip():
            return tag.strip()
    return None


def _issue_entries(
    pitfall_results: Sequence[Dict[str, Any]], somef_data: Optional[Dict[str, Any]] = None
) -> List[Dict[str, str]]:
    # Imported lazily: json_ld_utils imports this package's __init__, which
    # imports the CLI, so a module-level import would be circular.
    from rsmetacheck.utils.json_ld_utils import (
        format_evidence_text,
        get_suggestion_text,
        get_pitfall_description,
        get_metadata_sources,
    )

    issues: List[Dict[str, str]] = []
    for result in pitfall_results:
        has_pitfall = bool(result.get("has_pitfall"))
        has_warning = bool(result.get("has_warning"))
        if not (has_pitfall or has_warning):
            continue

        code = str(result.get("pitfall_code", "Unknown"))
        issues.append(
            {
                "code": code,
                "type": "Pitfall" if has_pitfall else "Warning",
                "description": get_pitfall_description(code),
                "evidence": format_evidence_text(code, result),
                "suggestion": get_suggestion_text(code, result, somef_data or {}),
                "sources": get_metadata_sources(result),
            }
        )
    return issues


def _resolved_version(latest_version: Optional[str], somef_data: Any) -> str:
    """Prefer the freshly resolved release tag, then the one SoMEF captured."""
    if latest_version and latest_version != "Unknown":
        return latest_version
    return _release_tag_from_somef(somef_data) or "Unknown"


def build_repository_record(
    somef_data: Any,
    file_name: str,
    pitfall_results: Sequence[Dict[str, Any]],
    languages: Sequence[str],
    latest_version: Optional[str],
    commit_id: Optional[str],
) -> Dict[str, Any]:
    """Build one repository entry for the results page."""
    name = _first_value(somef_data, "full_name") or Path(file_name).stem
    url = _first_value(somef_data, "code_repository") or ""

    return {
        "name": name,
        "url": url,
        "somef_file": file_name,
        "latest_version": _resolved_version(latest_version, somef_data),
        "declared_version": _first_value(somef_data, "version"),
        "commit_id": commit_id or "Unknown",
        "languages": sorted({str(lang) for lang in languages if lang}),
        "files": extract_analyzed_files(somef_data),
        "issues": _issue_entries(pitfall_results, somef_data),
    }


def _esc(value: Any) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def _short_commit(commit_id: str) -> str:
    if not commit_id or commit_id == "Unknown":
        return "Unknown"
    return commit_id[:8]


def _check_code(item: Dict[str, Any]) -> str:
    return str(item.get("pitfall_code") or item.get("warning_code") or "Unknown")


def _check_description(item: Dict[str, Any]) -> str:
    return str(item.get("pitfall_desc") or item.get("warning_desc") or "")


def _catalog_url(code: str) -> str:
    return f"https://w3id.org/rsmetacheck/catalog/#{_esc(code)}"


def _repo_card(record: Dict[str, Any], open: bool = False) -> str:
    issues = record["issues"]
    metadata_files = record["files"]["metadata"]
    supporting_files = record["files"]["supporting"]
    codes = sorted({issue["code"] for issue in issues})

    name = _esc(record["name"])
    if record["url"]:
        title = (
            f'<a href="{_esc(record["url"])}" target="_blank" rel="noopener">{name}</a>'
        )
    else:
        title = name

    if issues:
        status = (
            f'<span class="repo-status has">{len(issues)} '
            f'finding{"s" if len(issues) != 1 else ""}</span>'
        )
    else:
        status = '<span class="repo-status clean">clean</span>'

    metadata_chips = "".join(
        f'<span class="chip file">{_esc(f)}</span>' for f in metadata_files
    )
    if not metadata_chips:
        metadata_chips = '<span class="muted">no metadata descriptor found</span>'

    supporting_block = ""
    if supporting_files:
        supporting_chips = "".join(
            f'<span class="chip file support">{_esc(f)}</span>' for f in supporting_files
        )
        supporting_block = (
            '<div class="files support-files">'
            '<span class="flabel">Supporting files read by checks</span>'
            f"{supporting_chips}</div>"
        )

    languages = (
        ", ".join(_esc(lang) for lang in record["languages"])
        if record["languages"]
        else '<span class="muted">not detected</span>'
    )

    declared = record.get("declared_version")
    declared_html = (
        f'<div class="meta-item"><dt>Declared version</dt><dd><code>{_esc(declared)}</code></dd></div>'
        if declared
        else ""
    )

    latest_version = record["latest_version"]
    latest_html = (
        f"<code>{_esc(latest_version)}</code>"
        if latest_version and latest_version != "Unknown"
        else '<span class="muted">not found</span>'
    )

    if issues:
        finding_items = []
        for issue in issues:
            severity = "pitfall" if issue["type"] == "Pitfall" else "warning"
            finding_items.append(
                f"""
        <li class="finding {severity}">
          <div class="finding-head">
            <span class="fcode"><a href="{_catalog_url(issue['code'])}" target="_blank" rel="noopener">{_esc(issue['code'])}</a></span>
            <span class="ftype {severity}">{_esc(issue['type'])}</span>
            <span class="fdesc">{_esc(issue['description'])}</span>
          </div>
          <p class="evidence">{_esc(issue['evidence'])}</p>
          <p class="fix"><span class="fix-label">Fix</span>{_esc(issue['suggestion'])}</p>
        </li>"""
            )
        issues_html = f'<ul class="findings">{"".join(finding_items)}</ul>'
    else:
        issues_html = '<p class="clean-line">No pitfalls or warnings detected.</p>'

    return f"""
    <details class="repo"{" open" if open else ""} data-name="{name.lower()}" data-codes="{_esc(' '.join(codes))}" data-clean="{str(not issues).lower()}">
      <summary class="repo-head">
        <span class="chevron" aria-hidden="true"></span>
        <h3 class="repo-name">{title}</h3>
        {status}
      </summary>
      <div class="repo-body">
      <dl class="repo-meta">
        <div class="meta-item"><dt>Latest release</dt><dd>{latest_html}</dd></div>
        {declared_html}
        <div class="meta-item"><dt>Latest commit</dt><dd><code title="{_esc(record['commit_id'])}">{_esc(_short_commit(record['commit_id']))}</code></dd></div>
        <div class="meta-item"><dt>Languages</dt><dd>{languages}</dd></div>
      </dl>
      <div class="files">
        <span class="flabel">Metadata files analyzed</span>
        {metadata_chips}
      </div>{supporting_block}
      {issues_html}
      </div>
    </details>"""


def build_report_html(
    repositories: Sequence[Dict[str, Any]],
    checks: Sequence[Dict[str, Any]],
    total_repos: int,
    title: str = "rsmetacheck Analysis Report",
    config_notes: Optional[Sequence[str]] = None,
    generated_at: Optional[datetime] = None,
) -> str:
    """Render the whole results page as a self-contained HTML document."""
    generated_at = generated_at or datetime.now(timezone.utc)
    total_pitfalls = sum(1 for repo in repositories for issue in repo["issues"] if issue["type"] == "Pitfall")
    total_warnings = sum(1 for repo in repositories for issue in repo["issues"] if issue["type"] == "Warning")
    # Only checks that actually fired are listed; a wall of 0% rows buries them.
    triggered_checks = [item for item in checks if int(item.get("count", 0)) > 0]
    checks_with_findings = len(triggered_checks)
    all_codes = sorted({issue["code"] for repo in repositories for issue in repo["issues"]})

    check_rows = "".join(
        f"""
        <tr data-code="{_esc(_check_code(item))}" class="{'warning' if _check_code(item).startswith('W') else 'pitfall'}">
          <td><span class="fcode"><a href="{_catalog_url(_check_code(item))}" target="_blank" rel="noopener">{_esc(_check_code(item))}</a></span></td>
          <td><span class="ftype {'warning' if _check_code(item).startswith('W') else 'pitfall'}">{'Warning' if _check_code(item).startswith('W') else 'Pitfall'}</span></td>
          <td class="desc">{_esc(_check_description(item))}</td>
          <td class="num">{int(item.get('count', 0))}</td>
          <td class="num">{_esc(item.get('percentage', 0.0))}%</td>
        </tr>"""
        for item in triggered_checks
    )
    if not check_rows:
        check_rows = (
            '<tr><td colspan="5" class="desc">'
            "No pitfalls or warnings detected in this run."
            "</td></tr>"
        )

    code_options = "".join(
        f'<option value="{_esc(code)}">{_esc(code)}</option>' for code in all_codes
    )

    first_open_index = next((i for i, r in enumerate(repositories) if r["issues"]), 0)
    repo_cards = "".join(
        _repo_card(repo, open=(i == first_open_index)) for i, repo in enumerate(repositories)
    )

    config_html = ""
    if config_notes:
        config_html = (
            '<p class="mast-config">'
            + " &nbsp;·&nbsp; ".join(f"<span>{_esc(note)}</span>" for note in config_notes)
            + "</p>"
        )

    generated_str = generated_at.strftime("%Y-%m-%d %H:%M UTC")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_esc(title)}</title>
<style>
{_CSS}
</style>
</head>
<body>
<header class="masthead">
  <div class="mast-inner">
    <div class="mast-top">
      <span class="org">Ontology Engineering Group · Universidad Politécnica de Madrid</span>
      <div class="mast-tools">
        <span class="ver">rsmetacheck v{_esc(rsmetacheck_version)}</span>
        <button type="button" id="theme-toggle" class="theme-toggle" aria-label="Toggle light and dark mode">Dark</button>
      </div>
    </div>
    <h1 class="mast-title">{_esc(title)}</h1>
    <p class="mast-sub">Generated {generated_str} · {total_repos} repositories analyzed</p>
    {config_html}
  </div>
</header>
<div class="figline">
  <div class="fig"><span class="fig-num">{total_repos}</span><span class="fig-label">Repositories analyzed</span></div>
  <div class="fig"><span class="fig-num">{total_pitfalls}</span><span class="fig-label">Pitfalls detected</span></div>
  <div class="fig"><span class="fig-num">{total_warnings}</span><span class="fig-label">Warnings detected</span></div>
  <div class="fig"><span class="fig-num">{checks_with_findings}<span class="fig-denom"> / {len(checks)}</span></span><span class="fig-label">Checks triggered</span></div>
</div>
<main class="doc">
  <section id="repositories">
    <div class="sec-head">
      <h2>Repositories</h2>
      <span class="sec-note" id="count">{len(repositories)} of {len(repositories)} shown</span>
    </div>
    <div class="toolbar">
      <input type="search" id="search" placeholder="Search repository, file or evidence" aria-label="Search repositories">
      <select id="code-filter" aria-label="Filter by check">
        <option value="">All checks</option>
        {code_options}
      </select>
      <select id="status-filter" aria-label="Filter by status">
        <option value="">All repositories</option>
        <option value="issues">With findings</option>
        <option value="clean">Clean</option>
      </select>
      <button type="button" id="toggle-all" class="toggle-all">Expand all</button>
    </div>
    <div id="repos">
{repo_cards}
    </div>
  </section>

  <section>
    <div class="sec-head">
      <h2>Check catalog</h2>
      <span class="sec-note">{checks_with_findings} of {len(checks)} checks triggered</span>
    </div>
    <table class="check-table">
      <thead>
        <tr><th>Code</th><th>Type</th><th>Check</th><th class="num">Repos</th><th class="num">Share</th></tr>
      </thead>
      <tbody>
{check_rows}
      </tbody>
    </table>
  </section>
</main>
<footer>
  <span>rsmetacheck v{_esc(rsmetacheck_version)}</span>
  <span class="sep">·</span>
  <span>Ontology Engineering Group · Universidad Politécnica de Madrid</span>
</footer>
<script>
(function () {{
  var cards = Array.prototype.slice.call(document.querySelectorAll('.repo'));
  var search = document.getElementById('search');
  var codeFilter = document.getElementById('code-filter');
  var statusFilter = document.getElementById('status-filter');
  var count = document.getElementById('count');
  var toggleAll = document.getElementById('toggle-all');
  var allExpanded = false;
  var themeToggle = document.getElementById('theme-toggle');
  var mq = window.matchMedia('(prefers-color-scheme: dark)');
  var reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  function currentTheme() {{
    var t = document.documentElement.dataset.theme;
    if (t === 'dark' || t === 'light') return t;
    return mq.matches ? 'dark' : 'light';
  }}

  function syncThemeLabel() {{
    themeToggle.textContent = currentTheme() === 'dark' ? 'Light' : 'Dark';
  }}

  themeToggle.addEventListener('click', function () {{
    var root = document.documentElement;
    root.classList.add('theming');
    root.dataset.theme = currentTheme() === 'dark' ? 'light' : 'dark';
    syncThemeLabel();
    window.setTimeout(function () {{ root.classList.remove('theming'); }}, 260);
  }});
  syncThemeLabel();

  function syncToggleLabel() {{
    var openCount = cards.filter(function (c) {{ return c.open; }}).length;
    allExpanded = openCount === cards.length && cards.length > 0;
    toggleAll.textContent = allExpanded ? 'Collapse all' : 'Expand all';
  }}

  function apply() {{
    var term = search.value.trim().toLowerCase();
    var code = codeFilter.value;
    var status = statusFilter.value;
    var shown = 0;

    cards.forEach(function (card) {{
      var codes = (card.dataset.codes || '').split(' ');
      var visible = true;
      if (term && card.textContent.toLowerCase().indexOf(term) === -1) visible = false;
      if (code && codes.indexOf(code) === -1) visible = false;
      if (status === 'issues' && card.dataset.clean === 'true') visible = false;
      if (status === 'clean' && card.dataset.clean !== 'true') visible = false;
      card.classList.toggle('hidden', !visible);
      if (visible) {{
        shown += 1;
        // reveal findings when the reader is narrowing to a specific check/status
        if (code || status) card.open = true;
      }}
    }});

    count.textContent = shown + ' of ' + cards.length + ' shown';
    syncToggleLabel();
  }}

  toggleAll.addEventListener('click', function () {{
    var target = !allExpanded;
    cards.forEach(function (card) {{
      if (!card.classList.contains('hidden')) card.open = target;
    }});
    syncToggleLabel();
  }});

  search.addEventListener('input', apply);
  codeFilter.addEventListener('change', apply);
  statusFilter.addEventListener('change', apply);

  document.querySelectorAll('tr[data-code]').forEach(function (row) {{
    row.addEventListener('click', function (event) {{
      if (event.target.closest('a')) return;
      var code = row.dataset.code;
      codeFilter.value = codeFilter.value === code ? '' : code;
      apply();
      document.getElementById('repositories').scrollIntoView({{ behavior: reduceMotion ? 'auto' : 'smooth' }});
    }});
  }});

  syncToggleLabel();
}})();
</script>
</body>
</html>
"""


def write_report(
    repositories: Sequence[Dict[str, Any]],
    checks: Sequence[Dict[str, Any]],
    total_repos: int,
    output_path: Union[str, Path],
    title: str = "rsmetacheck Analysis Report",
    config_notes: Optional[Sequence[str]] = None,
) -> Optional[str]:
    """Write the results page, returning its path (or None on failure)."""
    output_path = Path(output_path)
    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        document = build_report_html(
            repositories,
            checks,
            total_repos,
            title=title,
            config_notes=config_notes,
        )
        output_path.write_text(document, encoding="utf-8")
        return str(output_path)
    except Exception as exc:  # pragma: no cover - defensive, keeps CI green
        print(f"Warning: could not write HTML report to {output_path}: {exc}")
        return None


def render_checks(summary_checks: Sequence[Dict[str, Any]], counts: Sequence[int]) -> List[Dict[str, Any]]:
    """Attach counts to the summary check entries (keeps original order)."""
    rendered = []
    for item, count in zip(summary_checks, counts):
        entry = dict(item)
        entry["count"] = count
        rendered.append(entry)
    return rendered

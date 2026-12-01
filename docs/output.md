# Output

When you run rsmetacheck, it generates several files containing the results of the analysis.

## Generated Files

*   **all_pitfalls_results.json**: A comprehensive report containing summary statistics of all analyzed repositories.
*   **analysis_report.html**: A self-contained HTML page with the results of the run (see below).
*   **pitfalls/*.jsonld**: Detailed JSON-LD files for each analyzed repository, containing the specific pitfalls and warnings detected.
*   **somef_outputs/*.json**: The raw metadata extracted by SoMEF for each repository.

## Report Contents

The comprehensive report (`all_pitfalls_results.json`) includes:

1.  **Summary Statistics**: Total repositories analyzed, success rate, and overall health.
2.  **Pitfall Breakdown**: A count and percentage for each type of pitfall detected across the entire batch.
3.  **Language Breakdown**: Statistics specific to different programming languages (Python, Java, R, etc.).
4.  **Standardized Output**: Each repository's results are provided in a standardized JSON-LD format.

## HTML Results Page

`analysis_report.html` is written by default and can be disabled with `--no-report`. It is a single static file (no external CSS, fonts or scripts) that contains:

1.  **Run summary**: repositories analyzed, pitfalls and warnings detected, repositories with issues and how many of the checks triggered.
2.  **Checks overview**: every pitfall and warning that actually fired, with its description, the number of repositories it affected and its share of the analysed set. Checks with zero findings are omitted. Rows are clickable and filter the repository list below.
3.  **Repository cards**: for each repository, its latest release, the version declared in its metadata, the latest commit, the programming languages, the metadata files the checks actually had available (`codemeta.json`, `DESCRIPTION`, `pyproject.toml`, …), the supporting files read by the checks (`LICENSE`, `README`, …), and every finding with its evidence and suggested fix.

The page respects the reader's light/dark preference and includes a search box plus filters by check code and by repository status, so large batches remain navigable.

## Verbose Mode

By default, the output files only contain detected pitfalls and warnings. If you want to include all tests (even those that passed), use the `--verbose` flag during execution:

```bash
poetry run rsmetacheck --input <url> --verbose
```

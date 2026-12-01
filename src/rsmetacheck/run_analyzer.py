from pathlib import Path
from typing import Iterable, Optional, Union
from rsmetacheck.detect_pitfalls_main import main
from rsmetacheck.config import AnalysisConfig


def run_analysis(
    somef_input: Union[str, Path, Iterable[Path]],
    pitfalls_dir: Union[str, Path],
    analysis_file: Union[str, Path],
    verbose: bool = False,
    notes_output: Union[str, Path] = None,
    analysis_config: AnalysisConfig = None,
    report_output: Optional[Union[str, Path]] = None,
    report_title: str = "rsmetacheck Analysis Report",
):
    """
    Run metadata analysis using existing code.

    Args:
        somef_input: Either a directory path (str/Path) containing SoMEF JSONs,
                     or an iterable of Path objects pointing to specific SoMEF JSON files
        pitfalls_dir: Directory to save pitfall JSON-LD files
        analysis_file: Path to save summary results JSON
        verbose: bool indicating if both detected and undetected checks should be logged.
        notes_output: Path to save notes JSON file.
        report_output: Path for the static HTML results page (None disables it).
        report_title: Title used on the HTML results page.
    """
    print(f"\nRunning analysis...")

    if isinstance(somef_input, (str, Path)):
        somef_path = Path(somef_input)
        if somef_path.is_dir():
            print(f"Using directory: {somef_input}")
            main(
                input_dir=somef_input,
                pitfalls_dir=pitfalls_dir,
                analysis_output=analysis_file,
                verbose=verbose,
                notes_output=notes_output,
                analysis_config=analysis_config,
                report_output=report_output,
                report_title=report_title,
            )
        else:
            print(f"Error: {somef_input} is not a valid directory")
    else:
        json_files = list(somef_input)
        print(f"Using {len(json_files)} specified JSON files")
        main(
            somef_json_paths=json_files,
            pitfalls_dir=pitfalls_dir,
            analysis_output=analysis_file,
            verbose=verbose,
            notes_output=notes_output,
            analysis_config=analysis_config,
            report_output=report_output,
            report_title=report_title,
        )
import json
import os
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
EXAMPLES_DIR = PROJECT_ROOT / "examples"


def _run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "PYTHONPATH": str(PROJECT_ROOT / "src")}
    return subprocess.run(
        [sys.executable, "-m", "agent_contract_smoke_tester.cli", *args],
        cwd=PROJECT_ROOT,
        text=True,
        capture_output=True,
        env=env,
        check=False,
    )


def test_cli_writes_reports(tmp_path: Path) -> None:
    json_path = tmp_path / "report.json"
    md_path = tmp_path / "report.md"
    result = _run_cli(
        "run",
        str(EXAMPLES_DIR / "search_contract.json"),
        "--output-json",
        str(json_path),
        "--output-md",
        str(md_path),
    )

    assert result.returncode == 0
    assert "Fixtures total: 4, passed: 4, failed: 0" in result.stdout
    report = json.loads(json_path.read_text(encoding="utf-8"))
    assert report["summary"]["fixtures_passed"] == 4
    markdown = md_path.read_text(encoding="utf-8")
    assert "# Contract Smoke Test Report: search-docs-contract" in markdown


def test_cli_invalid_manifest_returns_exit_code_2() -> None:
    result = _run_cli("run", str(EXAMPLES_DIR / "invalid_contract_missing_output.json"))

    assert result.returncode == 2
    error = json.loads(result.stderr)
    assert error["error"]["code"] == "missing_field"
    assert error["error"]["field"] == "output_schema"

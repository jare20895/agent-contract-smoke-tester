# Validation

## Command 1: Test Suite

- Command:
  - `python -m pytest -q`
- Input:
  - Unit and CLI tests under `tests/`
- Output:
  - `6 passed`
- Why this demonstrates correct behavior:
  - Confirms the happy-path manifest, structured manifest errors, array/object validation rules, CLI report writing, and CLI failure exit codes all work as expected.

## Command 2: Lint

- Command:
  - `python -m ruff check src tests`
- Input:
  - Source files in `src/`
  - Test files in `tests/`
- Output:
  - `All checks passed!`
- Why this demonstrates correct behavior:
  - Confirms the shipped Python files are importable and meet the local static style gate for this project.

## Command 3: Example Contract Run

- Command:
  - `PYTHONPATH=src python -m agent_contract_smoke_tester.cli run examples/search_contract.json --output-json examples/generated_report.json --output-md examples/generated_report.md`
- Input:
  - `examples/search_contract.json`
- Output:
  - `Wrote JSON report to examples/generated_report.json`
  - `Wrote Markdown report to examples/generated_report.md`
  - `Fixtures total: 4, passed: 4, failed: 0`
- Why this demonstrates correct behavior:
  - Shows the tool can load a realistic contract manifest, validate both schemas, evaluate happy-path and negative fixtures against their expected outcomes, and write both machine-readable and human-readable reports.

## Command 4: Invalid Manifest Run

- Command:
  - `PYTHONPATH=src python -m agent_contract_smoke_tester.cli run examples/invalid_contract_missing_output.json`
- Input:
  - `examples/invalid_contract_missing_output.json`
- Output:
  - exit code `2`
  - structured stderr JSON with:
    - `error.code: missing_field`
    - `error.field: output_schema`
- Why this demonstrates correct behavior:
  - Confirms malformed contracts fail fast with a stable machine-readable error contract instead of producing a misleading smoke-test result.

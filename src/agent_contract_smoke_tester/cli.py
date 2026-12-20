from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .core import ContractLoadError, run_contract_smoke_test


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="agent-contract-smoke-tester",
        description="Validate toy agent tool contracts against fixture cases.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser("run", help="Run smoke tests for one contract manifest.")
    run_parser.add_argument("manifest", help="Path to the contract manifest JSON file.")
    run_parser.add_argument("--output-json", help="Optional path for the JSON report.")
    run_parser.add_argument("--output-md", help="Optional path for the Markdown report.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command != "run":
        parser.error("Unsupported command.")

    try:
        report = run_contract_smoke_test(args.manifest)
    except ContractLoadError as exc:
        _write_stderr_json({"ok": False, "error": exc.to_dict()})
        return 2

    json_output = json.dumps(report, indent=2) + "\n"
    if args.output_json:
        Path(args.output_json).write_text(json_output, encoding="utf-8")
    else:
        sys.stdout.write(json_output)

    if args.output_md:
        Path(args.output_md).write_text(render_markdown(report), encoding="utf-8")

    if args.output_json or args.output_md:
        _print_summary(report, args.output_json, args.output_md)

    return 0 if report["ok"] else 1


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        f"# Contract Smoke Test Report: {report['contract_name']}",
        "",
        f"- Tool: `{report['tool_name']}`",
        f"- Description: {report['description']}",
        f"- Input root type: `{report['schema_summary']['input_root_type']}`",
        f"- Output root type: `{report['schema_summary']['output_root_type']}`",
        f"- Fixtures total: {report['summary']['fixtures_total']}",
        f"- Fixtures passed: {report['summary']['fixtures_passed']}",
        f"- Fixtures failed: {report['summary']['fixtures_failed']}",
        "",
        "| Fixture | Expectation | Passed | Input Errors | Output Errors |",
        "| --- | --- | --- | --- | --- |",
    ]
    for fixture in report["fixtures"]:
        lines.append(
            "| {name} | {expectation} | {passed} | {input_errors} | {output_errors} |".format(
                name=fixture["name"],
                expectation=fixture["expectation"],
                passed="yes" if fixture["passed"] else "no",
                input_errors=fixture["input_error_count"],
                output_errors=fixture["output_error_count"],
            )
        )

    failing_fixtures = [fixture for fixture in report["fixtures"] if not fixture["passed"]]
    if failing_fixtures:
        lines.extend(["", "## Failures", ""])
        for fixture in failing_fixtures:
            lines.append(f"### {fixture['name']}")
            lines.append("")
            lines.append(f"- Expected: `{fixture['expectation']}`")
            lines.append(f"- Input errors: {fixture['input_error_count']}")
            lines.append(f"- Output errors: {fixture['output_error_count']}")
            for error in fixture["input_errors"]:
                lines.append(f"- Input `{error['path']}`: {error['message']}")
            for error in fixture["output_errors"]:
                lines.append(f"- Output `{error['path']}`: {error['message']}")
            lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def _print_summary(report: dict[str, Any], output_json: str | None, output_md: str | None) -> None:
    if output_json:
        print(f"Wrote JSON report to {output_json}")
    if output_md:
        print(f"Wrote Markdown report to {output_md}")
    print(
        "Fixtures total: {total}, passed: {passed}, failed: {failed}".format(
            total=report["summary"]["fixtures_total"],
            passed=report["summary"]["fixtures_passed"],
            failed=report["summary"]["fixtures_failed"],
        )
    )


def _write_stderr_json(payload: dict[str, Any]) -> None:
    sys.stderr.write(json.dumps(payload, indent=2) + "\n")


if __name__ == "__main__":
    raise SystemExit(main())

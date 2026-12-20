from pathlib import Path

import pytest

from agent_contract_smoke_tester.core import (
    ContractLoadError,
    run_contract_smoke_test,
    validate_value,
)

FIXTURES_DIR = Path(__file__).resolve().parents[1] / "examples"


def test_run_contract_smoke_test_passes_expected_manifest() -> None:
    report = run_contract_smoke_test(FIXTURES_DIR / "search_contract.json")

    assert report["ok"] is True
    assert report["summary"] == {"fixtures_total": 4, "fixtures_passed": 4, "fixtures_failed": 0}
    assert [fixture["passed"] for fixture in report["fixtures"]] == [True, True, True, True]


def test_invalid_manifest_missing_field_raises_structured_error() -> None:
    with pytest.raises(ContractLoadError) as exc_info:
        run_contract_smoke_test(FIXTURES_DIR / "invalid_contract_missing_output.json")

    assert exc_info.value.code == "missing_field"
    assert exc_info.value.field == "output_schema"


def test_validate_value_rejects_unexpected_object_field() -> None:
    schema = {
        "type": "object",
        "required": ["query"],
        "additionalProperties": False,
        "properties": {"query": {"type": "string"}},
    }

    errors = validate_value({"query": "hello", "extra": True}, schema, "input")
    assert [error.to_dict() for error in errors] == [
        {"path": "input.extra", "message": "Unexpected field."}
    ]


def test_validate_value_rejects_wrong_array_item_type() -> None:
    schema = {"type": "array", "items": {"type": "integer"}, "minItems": 1}
    errors = validate_value([1, "two"], schema, "output.results")
    assert [error.to_dict() for error in errors] == [
        {"path": "output.results[1]", "message": "Expected integer."}
    ]

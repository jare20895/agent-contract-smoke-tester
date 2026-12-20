import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

SCALAR_TYPES = {"string", "integer", "number", "boolean", "null"}
COMPLEX_TYPES = {"object", "array"}
ALLOWED_TYPES = SCALAR_TYPES | COMPLEX_TYPES


class ContractLoadError(Exception):
    """Raised when the contract manifest is invalid."""

    def __init__(self, code: str, message: str, field: str | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.field = field

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {"code": self.code, "message": self.message}
        if self.field is not None:
            payload["field"] = self.field
        return payload


@dataclass(frozen=True)
class SchemaValidationError:
    path: str
    message: str

    def to_dict(self) -> dict[str, str]:
        return {"path": self.path, "message": self.message}


def load_contract_manifest(path: str | Path) -> dict[str, Any]:
    manifest_path = Path(path)
    try:
        raw = manifest_path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise ContractLoadError(
            "manifest_not_found",
            f"Manifest not found: {manifest_path}",
            "path",
        ) from exc

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ContractLoadError("invalid_json", exc.msg, "manifest") from exc

    if not isinstance(data, dict):
        raise ContractLoadError(
            "invalid_manifest",
            "Manifest root must be a JSON object.",
            "manifest",
        )

    required = [
        "contract_name",
        "tool_name",
        "description",
        "input_schema",
        "output_schema",
        "fixtures",
    ]
    for field in required:
        if field not in data:
            raise ContractLoadError("missing_field", f"Missing required field '{field}'.", field)

    if not isinstance(data["fixtures"], list) or not data["fixtures"]:
        raise ContractLoadError(
            "invalid_fixtures",
            "Manifest 'fixtures' must be a non-empty array.",
            "fixtures",
        )

    validate_schema_definition(data["input_schema"], "input_schema")
    validate_schema_definition(data["output_schema"], "output_schema")

    for index, fixture in enumerate(data["fixtures"]):
        fixture_path = f"fixtures[{index}]"
        if not isinstance(fixture, dict):
            raise ContractLoadError("invalid_fixture", "Fixture must be an object.", fixture_path)
        for field in ["name", "expectation", "input", "output"]:
            if field not in fixture:
                raise ContractLoadError(
                    "missing_fixture_field",
                    f"Fixture is missing '{field}'.",
                    f"{fixture_path}.{field}",
                )
        if fixture["expectation"] not in {"pass", "fail_input", "fail_output", "fail_both"}:
            raise ContractLoadError(
                "invalid_expectation",
                "Expectation must be one of: pass, fail_input, fail_output, fail_both.",
                f"{fixture_path}.expectation",
            )

    return data


def validate_schema_definition(schema: Any, path: str) -> None:
    if not isinstance(schema, dict):
        raise ContractLoadError("invalid_schema", "Schema must be an object.", path)

    schema_type = schema.get("type")
    if schema_type not in ALLOWED_TYPES:
        raise ContractLoadError(
            "invalid_schema_type",
            f"Schema type must be one of {sorted(ALLOWED_TYPES)}.",
            f"{path}.type",
        )

    if "enum" in schema and not isinstance(schema["enum"], list):
        raise ContractLoadError("invalid_enum", "Schema enum must be an array.", f"{path}.enum")

    if schema_type == "object":
        properties = schema.get("properties", {})
        if not isinstance(properties, dict):
            raise ContractLoadError(
                "invalid_properties",
                "Object schema 'properties' must be an object.",
                f"{path}.properties",
            )
        required = schema.get("required", [])
        if not isinstance(required, list) or not all(isinstance(item, str) for item in required):
            raise ContractLoadError(
                "invalid_required",
                "Object schema 'required' must be an array of strings.",
                f"{path}.required",
            )
        if "additionalProperties" in schema and not isinstance(
            schema["additionalProperties"], bool
        ):
            raise ContractLoadError(
                "invalid_additional_properties",
                "'additionalProperties' must be a boolean.",
                f"{path}.additionalProperties",
            )
        for name, child_schema in properties.items():
            validate_schema_definition(child_schema, f"{path}.properties.{name}")

    if schema_type == "array":
        if "items" not in schema:
            raise ContractLoadError(
                "missing_items",
                "Array schema must declare 'items'.",
                f"{path}.items",
            )
        validate_schema_definition(schema["items"], f"{path}.items")
        for key in ["minItems", "maxItems"]:
            if key in schema and not isinstance(schema[key], int):
                raise ContractLoadError(
                    "invalid_array_bound",
                    f"'{key}' must be an integer.",
                    f"{path}.{key}",
                )

    if schema_type == "string":
        for key in ["minLength", "maxLength"]:
            if key in schema and not isinstance(schema[key], int):
                raise ContractLoadError(
                    "invalid_string_bound",
                    f"'{key}' must be an integer.",
                    f"{path}.{key}",
                )

    if schema_type in {"integer", "number"}:
        for key in ["minimum", "maximum"]:
            if key in schema and not isinstance(schema[key], (int, float)):
                raise ContractLoadError(
                    "invalid_numeric_bound",
                    f"'{key}' must be numeric.",
                    f"{path}.{key}",
                )


def run_contract_smoke_test(path: str | Path) -> dict[str, Any]:
    manifest = load_contract_manifest(path)
    fixture_results: list[dict[str, Any]] = []
    pass_count = 0

    for fixture in manifest["fixtures"]:
        input_errors = [
            error.to_dict()
            for error in validate_value(
                fixture["input"],
                manifest["input_schema"],
                "input",
            )
        ]
        output_errors = [
            error.to_dict()
            for error in validate_value(
                fixture["output"],
                manifest["output_schema"],
                "output",
            )
        ]
        expectation = fixture["expectation"]
        expectation_met = (
            (expectation == "pass" and not input_errors and not output_errors)
            or (expectation == "fail_input" and bool(input_errors) and not output_errors)
            or (expectation == "fail_output" and not input_errors and bool(output_errors))
            or (expectation == "fail_both" and bool(input_errors) and bool(output_errors))
        )
        if expectation_met:
            pass_count += 1

        fixture_results.append(
            {
                "name": fixture["name"],
                "expectation": expectation,
                "input_error_count": len(input_errors),
                "output_error_count": len(output_errors),
                "passed": expectation_met,
                "input_errors": input_errors,
                "output_errors": output_errors,
            }
        )

    fixture_count = len(fixture_results)
    failing = [item for item in fixture_results if not item["passed"]]
    return {
        "ok": not failing,
        "contract_name": manifest["contract_name"],
        "tool_name": manifest["tool_name"],
        "description": manifest["description"],
        "schema_summary": {
            "input_root_type": manifest["input_schema"]["type"],
            "output_root_type": manifest["output_schema"]["type"],
            "fixture_count": fixture_count,
        },
        "summary": {
            "fixtures_total": fixture_count,
            "fixtures_passed": pass_count,
            "fixtures_failed": fixture_count - pass_count,
        },
        "fixtures": fixture_results,
    }


def validate_value(value: Any, schema: dict[str, Any], path: str) -> list[SchemaValidationError]:
    errors: list[SchemaValidationError] = []
    schema_type = schema["type"]

    if "enum" in schema and value not in schema["enum"]:
        errors.append(SchemaValidationError(path, f"Value must be one of {schema['enum']}."))
        return errors

    if schema_type == "object":
        if not isinstance(value, dict):
            return [SchemaValidationError(path, "Expected object.")]
        required = schema.get("required", [])
        for field in required:
            if field not in value:
                errors.append(SchemaValidationError(f"{path}.{field}", "Missing required field."))
        properties = schema.get("properties", {})
        for field, field_value in value.items():
            if field in properties:
                errors.extend(validate_value(field_value, properties[field], f"{path}.{field}"))
            elif schema.get("additionalProperties", True) is False:
                errors.append(SchemaValidationError(f"{path}.{field}", "Unexpected field."))
        return errors

    if schema_type == "array":
        if not isinstance(value, list):
            return [SchemaValidationError(path, "Expected array.")]
        min_items = schema.get("minItems")
        max_items = schema.get("maxItems")
        if min_items is not None and len(value) < min_items:
            errors.append(SchemaValidationError(path, f"Expected at least {min_items} items."))
        if max_items is not None and len(value) > max_items:
            errors.append(SchemaValidationError(path, f"Expected at most {max_items} items."))
        item_schema = schema["items"]
        for index, item in enumerate(value):
            errors.extend(validate_value(item, item_schema, f"{path}[{index}]"))
        return errors

    if schema_type == "string":
        if not isinstance(value, str):
            return [SchemaValidationError(path, "Expected string.")]
        min_length = schema.get("minLength")
        max_length = schema.get("maxLength")
        if min_length is not None and len(value) < min_length:
            errors.append(SchemaValidationError(path, f"Expected minimum length {min_length}."))
        if max_length is not None and len(value) > max_length:
            errors.append(SchemaValidationError(path, f"Expected maximum length {max_length}."))
        return errors

    if schema_type == "integer":
        if isinstance(value, bool) or not isinstance(value, int):
            return [SchemaValidationError(path, "Expected integer.")]
        return _validate_numeric_range(value, schema, path)

    if schema_type == "number":
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return [SchemaValidationError(path, "Expected number.")]
        return _validate_numeric_range(value, schema, path)

    if schema_type == "boolean":
        if not isinstance(value, bool):
            return [SchemaValidationError(path, "Expected boolean.")]
        return errors

    if schema_type == "null":
        if value is not None:
            return [SchemaValidationError(path, "Expected null.")]
        return errors

    return [SchemaValidationError(path, f"Unsupported schema type '{schema_type}'.")]


def _validate_numeric_range(
    value: int | float,
    schema: dict[str, Any],
    path: str,
) -> list[SchemaValidationError]:
    errors: list[SchemaValidationError] = []
    minimum = schema.get("minimum")
    maximum = schema.get("maximum")
    if minimum is not None and value < minimum:
        errors.append(SchemaValidationError(path, f"Expected minimum value {minimum}."))
    if maximum is not None and value > maximum:
        errors.append(SchemaValidationError(path, f"Expected maximum value {maximum}."))
    return errors

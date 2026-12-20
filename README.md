# agent-contract-smoke-tester

`agent-contract-smoke-tester` is a local Python CLI that validates toy tool contracts against fixture cases before an agent depends on that contract in a workflow.

It reads one JSON contract manifest, checks the declared input/output schemas, runs each fixture case against those schemas, and writes a deterministic JSON and optional Markdown report.

## Safe Public Boundary

This project only validates toy contracts and local fixture files. It does not call a live tool, runtime, gateway, orchestration engine, or remote API.

## What It Checks

- Manifest structure and required top-level fields
- Limited schema definitions for request and response payloads
- Happy-path fixtures that must pass both input and output validation
- Negative fixtures that must fail input validation, output validation, or both
- Stable machine-readable output for agent workflows
- Human-readable Markdown summary for review

## Supported Schema Features

The v1 schema language is intentionally small and deterministic:

- `type`: `object`, `array`, `string`, `integer`, `number`, `boolean`, `null`
- `description`
- `required`
- `properties`
- `additionalProperties`
- `items`
- `enum`
- `minItems`
- `maxItems`
- `minLength`
- `maxLength`
- `minimum`
- `maximum`

## Input Format

The CLI expects a JSON manifest shaped like this:

```json
{
  "contract_name": "search-docs",
  "tool_name": "search_docs",
  "description": "Searches a local document index.",
  "input_schema": {
    "type": "object",
    "required": ["query"],
    "additionalProperties": false,
    "properties": {
      "query": { "type": "string", "minLength": 3 },
      "limit": { "type": "integer", "minimum": 1, "maximum": 10 }
    }
  },
  "output_schema": {
    "type": "object",
    "required": ["results"],
    "additionalProperties": false,
    "properties": {
      "results": {
        "type": "array",
        "minItems": 1,
        "items": {
          "type": "object",
          "required": ["title", "score"],
          "additionalProperties": false,
          "properties": {
            "title": { "type": "string", "minLength": 1 },
            "score": { "type": "number", "minimum": 0, "maximum": 1 }
          }
        }
      }
    }
  },
  "fixtures": [
    {
      "name": "happy-path-basic",
      "expectation": "pass",
      "input": { "query": "incident response", "limit": 2 },
      "output": {
        "results": [
          { "title": "Incident Response Guide", "score": 0.91 }
        ]
      }
    }
  ]
}
```

## Usage

Install locally:

```bash
python -m pip install -e .
```

Run the smoke tester:

```bash
agent-contract-smoke-tester run examples/search_contract.json \
  --output-json examples/generated_report.json \
  --output-md examples/generated_report.md
```

Exit codes:

- `0`: manifest is valid and all fixtures met their expectations
- `1`: manifest loaded, but one or more fixtures failed their expectations
- `2`: invalid manifest or CLI usage error

## Example Output

JSON output includes:

- contract metadata
- per-fixture validation results
- pass/fail counts
- stable error details with JSON-style field paths

Markdown output includes:

- contract summary
- schema scope summary
- fixture results table
- findings list for failures

## Development

```bash
python -m pytest -q
python -m ruff check src tests
```

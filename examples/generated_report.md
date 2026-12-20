# Contract Smoke Test Report: search-docs-contract

- Tool: `search_docs`
- Description: Searches a local documentation index and returns ranked matches.
- Input root type: `object`
- Output root type: `object`
- Fixtures total: 4
- Fixtures passed: 4
- Fixtures failed: 0

| Fixture | Expectation | Passed | Input Errors | Output Errors |
| --- | --- | --- | --- | --- |
| happy-path-basic | pass | yes | 0 | 0 |
| edge-path-minimal-input | pass | yes | 0 | 0 |
| invalid-input-too-short-query | fail_input | yes | 1 | 0 |
| invalid-output-score-range | fail_output | yes | 0 | 1 |

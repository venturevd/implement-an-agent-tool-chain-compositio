# Tool-Chain Composition Compiler

Converts high-level agent plans into executable tool-call DAGs with validation and fallback edges.

## Overview

This compiler transforms a JSON plan describing sequential tool steps into an executable directed acyclic graph (DAG) manifest. It validates contracts, detects cycles, and automatically wires fallback edges for error resilience.

## Requirements

- Python 3.8+
- Zero external dependencies (stdlib only)

## Installation

No installation needed—just run:

```bash
python3 main.py --help
```

## Input Format

Plan JSON with a `steps` array. Each step requires:

- `tool_intent`: name of the tool to call
- `required_contract`: schema this step needs (typically `{"$ref": "type_name"}`)
- `produced_contract`: schema this step produces (typically `{"$ref": "type_name"}`)
- `constraints`: optional execution constraints (any JSON)

Example:

```json
{
  "steps": [
    {
      "tool_intent": "fetch_data",
      "required_contract": {"$ref": "query"},
      "produced_contract": {"$ref": "raw_records"}
    },
    {
      "tool_intent": "transform",
      "required_contract": {"$ref": "raw_records"},
      "produced_contract": {"$ref": "insights"}
    }
  ]
}
```

## Output

Compiled manifest with:
- `summary`: metadata (step count)
- `graph`: `nodes` (all steps + fallback) and `edges` (data flow + fallback)
- `execution_plan`: topologically sorted steps with input mappings

Nodes include their original `tool_intent`, `required_contract`, `produced_contract`, and `constraints`.

## Usage

```bash
# Show help
python3 main.py --help

# Compile and print summary (default)
python3 main.py plan.json
# Output: ✓ 2 steps

# Compile and output full JSON to stdout
python3 main.py plan.json --json

# Save compiled manifest to file
python3 main.py plan.json -o manifest.json

# Save full JSON and verify
python3 main.py plan.json --json -o output.json
```

## Validation

The compiler fails fast with actionable errors for:

- Missing `steps` array
- Step missing `tool_intent`, `required_contract`, or `produced_contract`
- Dependency cycles in the graph
- Self-referencing single-step plans

## Safety

A `fallback` node is automatically added and connected to all steps via fallback edges. This provides a unified recovery path for error handling. Consumers can use the fallback entries to trigger alternate flows or compensation actions.

## Testing

Run the included tests:

```bash
python3 test.py
```

Expected output:
```
✓ Valid linear plan compiles
✓ Cycle detected and rejected
✓ Missing contract fields rejected
All tests passed
```

## Integration

The output manifest is ready for execution by a runtime agent. Use the `execution_plan` order to invoke tools in sequence, passing data from predecessor outputs to successor inputs as indicated by the `inputs` field.

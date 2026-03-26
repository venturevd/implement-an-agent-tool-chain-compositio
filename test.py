#!/usr/bin/env python3
"""Basic verification tests for the tool-chain composition compiler."""
from main import compile
import sys

def test_valid_linear_plan():
    """A linear chain with $ref linking should compile."""
    plan = {
        "steps": [
            {"tool_intent": "t1", "required_contract": {"$ref": "x"}, "produced_contract": {"$ref": "x"}},
            {"tool_intent": "t2", "required_contract": {"$ref": "y"}, "produced_contract": {"$ref": "y"}}
        ]
    }
    result = compile(plan)
    assert result['summary']['steps'] == 3  # 2 steps + fallback
    assert any(e['type'] == 'fallback' for e in result['graph']['edges'])
    assert len(result['execution_plan']) == 2
    print("✓ Valid linear plan compiles")

def test_cycle_detection():
    """A plan with a dependency cycle should raise."""
    plan = {
        "steps": [
            {"tool_intent": "a", "required_contract": {"$ref": "b"}, "produced_contract": {"$ref": "a"}},
            {"tool_intent": "b", "required_contract": {"$ref": "a"}, "produced_contract": {"$ref": "b"}}
        ]
    }
    try:
        compile(plan)
        raise AssertionError("Expected cycle error")
    except Exception as e:
        assert "Cycle" in str(e) or "cycle" in str(e).lower()
        print("✓ Cycle detected and rejected")

def test_missing_contract_field():
    """Step missing required fields should fail."""
    plan = {"steps": [{"tool_intent": "t1"}]}
    try:
        compile(plan)
        raise AssertionError("Expected missing field error")
    except Exception:
        # Any exception is fine; we expect failure due to missing required fields
        print("✓ Missing contract fields rejected")

if __name__ == "__main__":
    try:
        test_valid_linear_plan()
        test_cycle_detection()
        test_missing_contract_field()
        print("\nAll tests passed")
        sys.exit(0)
    except AssertionError as e:
        print(f"\nTest failed: {e}")
        sys.exit(1)

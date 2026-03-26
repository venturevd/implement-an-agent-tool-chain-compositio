from main import compile
import json

# Test 1: Linear chain
plan1 = {
    "steps": [
        {"tool_intent": "fetch", "required_contract": {"$ref": "url"}, "produced_contract": {"$ref": "data"}},
        {"tool_intent": "parse", "required_contract": {"$ref": "data"}, "produced_contract": {"$ref": "parsed"}},
        {"tool_intent": "save", "required_contract": {"$ref": "parsed"}, "produced_contract": {"$ref": "saved"}}
    ]
}
result1 = compile(plan1)
assert result1['summary']['steps'] == 4  # 3 steps + fallback
# Check edges: should have 2 data edges and 3 fallback edges
data_edges = [e for e in result1['graph']['edges'] if e['type']=='data']
fallback_edges = [e for e in result1['graph']['edges'] if e['type']=='fallback']
assert len(data_edges) == 2, f"Expected 2 data edges, got {len(data_edges)}"
assert len(fallback_edges) == 3, f"Expected 3 fallback edges, got {len(fallback_edges)}"
print("✓ Linear chain: correct data edges and fallback edges")

# Test 2: Disconnected steps (two independent chains)
plan2 = {
    "steps": [
        {"tool_intent": "a1", "required_contract": {"$ref": "in1"}, "produced_contract": {"$ref": "out1"}},
        {"tool_intent": "a2", "required_contract": {"$ref": "out1"}, "produced_contract": {"$ref": "out2"}},
        {"tool_intent": "b1", "required_contract": {"$ref": "in2"}, "produced_contract": {"$ref": "outb1"}},
        {"tool_intent": "b2", "required_contract": {"$ref": "outb1"}, "produced_contract": {"$ref": "outb2"}}
    ]
}
result2 = compile(plan2)
assert result2['summary']['steps'] == 5  # 4 steps + fallback
# There should be 3 data edges? Actually a1->a2, b1->b2 => 2 edges? Wait: there are 2 pairs, so 2 edges. But also if any cross-matching? No. So data edges should be 2.
data_edges = [e for e in result2['graph']['edges'] if e['type']=='data']
assert len(data_edges) == 2, f"Expected 2 data edges, got {len(data_edges)}"
print("✓ Disconnected chains handled correctly")

# Test 3: Cycle detection (triangle)
plan3 = {
    "steps": [
        {"tool_intent": "x", "required_contract": {"$ref": "z"}, "produced_contract": {"$ref": "x_out"}},
        {"tool_intent": "y", "required_contract": {"$ref": "x_out"}, "produced_contract": {"$ref": "y_out"}},
        {"tool_intent": "z", "required_contract": {"$ref": "y_out"}, "produced_contract": {"$ref": "z_out"}}
    ]
}
try:
    compile(plan3)
    assert False, "Expected cycle error"
except Exception as e:
    assert "Cycle" in str(e)
    print("✓ Triangle cycle detected")

# Test 4: Self-loop
plan4 = {
    "steps": [
        {"tool_intent": "loop", "required_contract": {"$ref": "a"}, "produced_contract": {"$ref": "a"}}
    ]
}
try:
    compile(plan4)
    assert False, "Expected cycle (self-loop) error"
except Exception as e:
    assert "Cycle" in str(e)
    print("✓ Self-loop cycle detected")

# Test 5: Missing field error
plan5 = {"steps": [{"tool_intent": "t"}]}
try:
    compile(plan5)
    assert False, "Expected missing field error"
except Exception as e:
    assert "missing required field" in str(e).lower()
    print("✓ Missing field error works")

print("\nAll comprehensive tests passed!")

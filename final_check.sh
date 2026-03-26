#!/bin/bash
set -e
echo "=== Line Count ==="
wc -l main.py
echo ""
echo "=== Help Output ==="
python3 main.py --help
echo ""
echo "=== Compile Example Plan ==="
python3 main.py example_plan.json --output final_output.json
python3 -c "import json; d=json.load(open('final_output.json')); print('Steps:',d['summary']['steps']); print('Edges:',len(d['graph']['edges'])); print('Phases:',len(d['execution_plan']))"
echo ""
echo "=== Cycle Detection ==="
python3 main.py cycle_plan.json && echo "ERROR: Should fail" || echo "Correctly rejected cycle"
echo ""
echo "=== Missing Fields ==="
echo '{"steps":[{"tool_intent":"x"}]}' > /tmp/missing.json
python3 main.py /tmp/missing.json && echo "ERROR: Should fail" || echo "Correctly rejected missing fields"
echo ""
echo "=== Run Test Suite ==="
python3 test.py
echo ""
echo "All checks passed!"

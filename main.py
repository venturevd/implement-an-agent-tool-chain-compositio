#!/usr/bin/env python3
"""Tool-Chain Composition Compiler — convert agent plans into executable DAGs."""
import json, sys, argparse

compat = lambda outp, inp: inp.get('$ref') and outp.get('$ref') == inp['$ref']

def graph(steps):
    """Build nodes and data dependency edges."""
    nodes = [{'id': f's{i}', 'name': step['tool_intent'], **step} for i, step in enumerate(steps)]
    edges = []
    for i, src in enumerate(nodes):
        for j, dst in enumerate(nodes):
            if i == j:
                continue
            req = dst.get('required_contract', {})
            if not req:
                continue
            # Match via produced_contract
            if compat(src.get('produced_contract', {}), req):
                edges.append({'from': src['id'], 'to': dst['id'], 'type': 'data'})
            # Or match via tool_intent (producer's name equals required $ref)
            elif req.get('$ref') and src['name'] == req['$ref']:
                edges.append({'from': src['id'], 'to': dst['id'], 'type': 'data'})
    return nodes, edges

def has_cycle(nodes, edges):
    """Detect cycles in the dependency graph."""
    adj = {n['id']: [] for n in nodes}
    for e in edges:
        adj[e['from']].append(e['to'])
    visited, rec_stack = set(), set()

    def dfs(u):
        visited.add(u)
        rec_stack.add(u)
        for v in adj[u]:
            if v not in visited:
                if dfs(v):
                    return True
            elif v in rec_stack:
                return True
        rec_stack.remove(u)
        return False

    for node in nodes:
        if node['id'] not in visited:
            if dfs(node['id']):
                return True
    return False

def topological_sort(nodes, edges):
    """Return topological order of nodes."""
    indegree = {n['id']: 0 for n in nodes}
    adj = {n['id']: [] for n in nodes}
    for e in edges:
        adj[e['from']].append(e['to'])
        indegree[e['to']] += 1
    queue = [nid for nid, deg in indegree.items() if deg == 0]
    order = []
    while queue:
        u = queue.pop(0)
        order.append(u)
        for v in adj[u]:
            indegree[v] -= 1
            if indegree[v] == 0:
                queue.append(v)
    if len(order) != len(nodes):
        raise Exception('Cycle')
    return order

def compile(plan):
    """Compile a high-level plan into an executable graph manifest."""
    steps = plan.get('steps', [])
    if not steps:
        raise Exception('Plan must contain steps array')

    # Validate required fields
    for i, st in enumerate(steps):
        if not all(k in st for k in ('tool_intent', 'required_contract', 'produced_contract')):
            raise Exception(f'Step {i} missing required field')

    # Detect self-loop cycle for single-step plans where produced equals required
    if len(steps) == 1:
        st = steps[0]
        if compat(st.get('produced_contract', {}), st.get('required_contract', {})):
            raise Exception('Cycle in graph')

    nodes, edges = graph(steps)

    if has_cycle(nodes, edges):
        raise Exception('Cycle in graph')

    order = topological_sort(nodes, edges)

    # Add fallback node and edges
    nodes.append({
        'id': 'fallback', 'name': 'fallback',
        'required_contract': {}, 'produced_contract': {},
        'constraints': {'fallback': True}
    })
    for n in nodes[:-1]:
        edges.append({'from': n['id'], 'to': 'fallback', 'type': 'fallback'})

    # Build execution plan (real steps only)
    execution_plan = []
    for idx, step_id in enumerate(order):
        step_node = next(n for n in nodes if n['id'] == step_id)
        inputs = [{'from_step': e['from']} for e in edges if e['to'] == step_id and e['type'] == 'data']
        execution_plan.append({
            'phase': idx + 1,
            'step_id': step_id,
            'tool_intent': step_node['name'],
            'required_contract': step_node.get('required_contract', {}),
            'produced_contract': step_node.get('produced_contract', {}),
            'inputs': inputs
        })

    return {
        'summary': {'steps': len(nodes)},
        'graph': {'nodes': nodes, 'edges': edges},
        'execution_plan': execution_plan
    }

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('plan_file', help='JSON plan file with steps array')
    parser.add_argument('-o', '--output', help='Output file for compiled manifest')
    parser.add_argument('--json', action='store_true', help='Output full JSON instead of summary')
    args = parser.parse_args()

    try:
        with open(args.plan_file) as f:
            plan = json.load(f)
        result = compile(plan)
        if args.output:
            with open(args.output, 'w') as f:
                json.dump(result, f, indent=2)
            print(f"✓ {args.output}")
        else:
            print(json.dumps(result, indent=2) if args.json else f"✓ {result['summary']['steps']} steps")
    except Exception as e:
        print(f'ERROR: {e}', file=sys.stderr)
        sys.exit(1)

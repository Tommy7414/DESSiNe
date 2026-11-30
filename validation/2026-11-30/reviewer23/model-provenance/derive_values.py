"""Evaluate only arithmetic AST nodes from selected source assignments.

No model import, Brian2 execution, network simulation or source edit occurs.
The unit placeholders return ms and Hz numeric magnitudes, not SI conversions
of synaptic coefficients.
"""
import ast
from datetime import datetime, timezone
import hashlib
import json
import operator
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
source_path = ROOT/'src/dessine/core/network_set.py'
source = source_path.read_text()
tree=ast.parse(source)
functions={node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)}
fn=functions['init_parameters']
defaults={arg.arg: ast.literal_eval(value)
          for arg,value in zip(fn.args.args[-len(fn.args.defaults):], fn.args.defaults)}
environment={'params': defaults, 'ms': 1.0, 'Hz': 1.0}
ops={ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
     ast.Div: operator.truediv, ast.Pow: operator.pow}

def arithmetic(node):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        return environment[node.id]
    if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name) and node.value.id=='params':
        return defaults[arithmetic(node.slice)]
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -arithmetic(node.operand)
    if isinstance(node, ast.BinOp) and type(node.op) in ops:
        return ops[type(node.op)](arithmetic(node.left),arithmetic(node.right))
    raise ValueError('Not an approved arithmetic expression')

derived={}
for function_name in ['create_neuron_groups', 'create_synapses']:
    for node in functions[function_name].body:
        if not isinstance(node, ast.Assign) or len(node.targets)!=1 or not isinstance(node.targets[0], ast.Name):
            continue
        try:
            value=arithmetic(node.value)
        except (ValueError, KeyError):
            continue
        name=node.targets[0].id
        environment[name]=value
        derived[f'{function_name}.{name}']={
            'line': node.lineno,
            'formula': ast.get_source_segment(source,node.value),
            'value_at_core_defaults': value,
        }

selected=derived
assert abs(selected['create_synapses.gi_GABA_rec']['value_at_core_defaults']-0.003348)<1e-15
assert abs(selected['create_synapses.gins_GABA']['value_at_core_defaults']-0.01056)<1e-15
assert abs(selected['create_synapses.ge_NMDA_rec']['value_at_core_defaults']-0.00124)<1e-15
assert abs(selected['create_neuron_groups.tau_m_ex']['value_at_core_defaults']-20.0)<1e-12
assert abs(selected['create_neuron_groups.tau_m_in']['value_at_core_defaults']-10.0)<1e-12
report=dict(timestamp_utc=datetime.now(timezone.utc).isoformat(),
            source_sha256=hashlib.sha256(source_path.read_bytes()).hexdigest(),
            defaults=defaults, derived=derived,
            interpretation='Arithmetic only; ms/Hz are numeric magnitudes. No synaptic SI conversion or model run.')
(HERE/'derived-values.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))

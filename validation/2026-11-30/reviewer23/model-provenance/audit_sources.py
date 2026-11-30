"""Read-only model-source extraction and primary-source retrieval record."""
import ast
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
from urllib.error import HTTPError
from urllib.request import urlopen


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
source_path = ROOT / 'src/dessine/core/network_set.py'
source = source_path.read_text()
tree = ast.parse(source)
report = {
    'timestamp_utc': datetime.now(timezone.utc).isoformat(),
    'python': sys.version,
    'source_path': str(source_path.relative_to(ROOT)),
    'source_sha256': hashlib.sha256(source_path.read_bytes()).hexdigest(),
    'functions': {},
    'retrievals': [],
}
for function in tree.body:
    if not isinstance(function, ast.FunctionDef):
        continue
    if function.name == 'init_parameters':
        ndefaults = len(function.args.defaults)
        report['defaults'] = {
            arg.arg: ast.literal_eval(default)
            for arg, default in zip(function.args.args[-ndefaults:], function.args.defaults)
        }
    if function.name not in {'init_parameters', 'define_equations', 'create_neuron_groups',
                             'create_synapses', 'init_monitors'}:
        continue
    items=[]
    for node in function.body:
        if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) for target in node.targets):
            items.append({'line': node.lineno, 'end_line': node.end_lineno,
                          'statement': ast.get_source_segment(source, node)})
    report['functions'][function.name] = items

urls = [
    ('wang2013.xml', 'https://journals.plos.org/plosone/article/file?id=10.1371/journal.pone.0062379&type=manuscript'),
    ('wang2013-table.html', 'https://journals.plos.org/plosone/article/figure?id=10.1371/journal.pone.0062379.t001'),
    ('liu2021-v2.html', 'https://www.biorxiv.org/content/10.1101/2021.10.05.463257v2.full'),
    ('liu2021-api.json', 'https://api.biorxiv.org/details/biorxiv/2021.10.05.463257'),
    ('wongwang2006.html', 'https://www.jneurosci.org/content/26/4/1314'),
]
for filename, url in urls:
    entry={'url': url}
    try:
        with urlopen(url, timeout=20) as stream:
            data=stream.read()
            entry.update(status=stream.status, final_url=stream.url,
                         content_type=stream.headers.get('Content-Type'))
        (HERE/filename).write_bytes(data)
        entry.update(saved_as=filename, bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    except HTTPError as exc:
        entry.update(status=exc.code, error=str(exc))
    except Exception as exc:
        entry.update(error=repr(exc))
    report['retrievals'].append(entry)
    print(json.dumps(entry, indent=2), flush=True)

(HERE/'source-audit.json').write_text(json.dumps(report, indent=2)+'\n')
print('Source SHA256:', report['source_sha256'])
print('Defaults:', report['defaults'])
print('Saved source-audit.json')

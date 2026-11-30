"""Recompute the recorded behavioral cells; no simulation or raw-rate loading."""
import argparse
from collections import defaultdict
import csv
import json
import math
from pathlib import Path

from dessine.core.validation_analysis import summarize_records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-dir', type=Path,
                        default=Path(__file__).resolve().parents[1] / 'validation/reviewer-final/science')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    groups = defaultdict(list)
    for name in ['confirmation_trials.csv', 'timestep_trials.csv']:
        with (args.data_dir / name).open(newline='') as stream:
            for row in csv.DictReader(stream):
                key = (row['condition'], float(row['evidence_percent']), float(row['dt_ms']))
                groups[key].append(dict(choice=int(row['choice']),
                    rt_ms=float(row['decision_time_ms']) if row['decision_time_ms'] else None,
                    valid=row['valid'] == 'True'))
    analysis = json.loads((args.data_dir / 'analysis.json').read_text())
    metrics = ['n_requested', 'n_decided', 'n_right', 'n_left', 'n_no_decision',
               'mean_decision_ms', 'std_decision_ms', 'accuracy_given_decision',
               'no_decision_fraction']
    checked = 0
    for cell in analysis['new_behavior']:
        key = (cell['condition'], cell['evidence_strength'], cell['dt_ms'])
        measured = summarize_records(groups[key], key[1])
        for metric in metrics:
            actual, expected = measured[metric], cell[metric]
            matches = ((actual is None and expected is None) or
                       (actual is not None and expected is not None and
                        math.isclose(actual, expected, rel_tol=1e-10, abs_tol=1e-9)))
            if not matches:
                raise ValueError(f'Mismatch in {key}, {metric}: {actual} versus {expected}')
        checked += 1
    result = dict(status='pass', cells=checked, trials=sum(map(len, groups.values())),
                  metrics=metrics, raw_trajectory_reanalysis=False,
                  scope='Recorded scalar metrics only; no convergence or published-model replication claim.')
    text = json.dumps(result, indent=2) + '\n'
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text)
    print(text, end='')


if __name__ == '__main__':
    main()

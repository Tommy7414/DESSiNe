"""Small headless workflow using existing DESSiNe functions (Python 3.11).

From the repository root, install with ``python -m pip install -e .`` and run
``python examples/batch_simulation.py``. Edit the illustrative constants below
for your study; they are not a validated experiment or a reproduction of a paper.
This file provides no CLI or alternative simulation runner.
"""
from datetime import datetime
from importlib.metadata import version
import csv
import json
from pathlib import Path
import platform

import matplotlib
matplotlib.use('Agg')  # Select before importing pyplot or DESSiNe plotting code.
import matplotlib.pyplot as plt
import numpy as np
import brian2 as b

from dessine.core.data_generator import data_generator
from dessine.core.functions import (
    calculate_fail_rate, calculate_performance, load_and_merge_data_with_metadata,
    plot_energy_landscapes_on_figure,
)
from dessine.core.network_set import init_parameters


# Existing EL model settings; one trial per strength illustrates I/O, not inference.
PARAMS = init_parameters(n_E=60, n_I=50, n_NSE=280, gamma_ee=1.25,
                         gamma_ei=0., gamma_ie=0., gamma_ii=0., top_down=False)
STRENGTH_LIST = [0., 3.2, 6.4, 12.8, 25.6, 51.2]
NUM_TRIAL = 1
SEED = 20261129  # An arbitrary, recorded demonstration seed, not a paper's seed.
BG_LEN = 300.
TRIAL_LEN = 2000.
THRESHOLD = 60.
INPUT_AMP = .00156


def export_trials_csv(output_path, batches, seed_value=None):
    """Write choice/RT rows without changing PKLs or dropping timeouts.

    Each batch is (source_file, trial_dictionary, metadata). RT is stimulus-
    relative ms; crossing_time_ms retains the absolute stored time. Empty CSV
    fields mean undefined. The seed belongs to the whole example, not a trial.
    Four-slot choice/RT projections suffice; trajectories are not exported.
    """
    fields = ['source_file', 'trial_id', 'choice', 'rt_ms', 'crossing_time_ms',
              'evidence_strength_percent', 'schema_version', 'generator', 'protocol',
              'BG_len_ms', 'trial_len_ms', 'threshold_hz', 'gamma_ee', 'gamma_ei',
              'gamma_ie', 'gamma_ii', 'n_E', 'n_I', 'n_NSE', 'top_down',
              'seed', 'seed_scope', 'metadata_json']
    with Path(output_path).open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for source_file, trials, metadata in batches:
            for trial_id, trial in trials.items():
                choice, crossing, rt = 'no_decision', None, None
                if trial is not None:
                    flags = tuple(trial[:2])
                    if flags not in ((1, 0), (0, 1)):
                        raise ValueError('CSV export expects one accepted choice or a None timeout.')
                    choice = 'right' if flags == (1, 0) else 'left'
                    crossing = float(trial[2] if choice == 'right' else trial[3])
                    rt = crossing-float(metadata['BG_len'])
                row = {key: metadata.get(key) for key in
                       ['schema_version', 'generator', 'protocol', 'gamma_ee', 'gamma_ei',
                        'gamma_ie', 'gamma_ii', 'n_E', 'n_I', 'n_NSE', 'top_down']}
                row.update(source_file=Path(source_file).name, trial_id=trial_id,
                           choice=choice, rt_ms=rt, crossing_time_ms=crossing,
                           evidence_strength_percent=metadata['evidence_strength'],
                           BG_len_ms=metadata['BG_len'], trial_len_ms=metadata['trial_len'],
                           threshold_hz=metadata['threshold'], seed=seed_value,
                           seed_scope='one stream for the whole example batch',
                           metadata_json=json.dumps(metadata, sort_keys=True, allow_nan=False))
                writer.writerow(row)


def main(output_dir=None, params=None, num_trial=NUM_TRIAL, strength_list=None,
         bg_len=BG_LEN, trial_len=TRIAL_LEN, threshold=THRESHOLD,
         input_amp=INPUT_AMP, seed_value=SEED):
    """Generate, reload, summarize and plot a small batch in a fresh directory.

    Durations are ms, threshold Hz and evidence signed percent. Overrides let
    readers adapt this example and let its smoke test use a reduced network.
    Returns the output Path. Repeated execution creates independent directories;
    an explicitly supplied existing directory is refused to prevent overwrite.
    """
    params = dict(PARAMS if params is None else params)
    strengths = list(STRENGTH_LIST if strength_list is None else strength_list)
    if 0. not in strengths:
        raise ValueError('Include 0% evidence for the landscape demonstration.')
    output = Path(output_dir) if output_dir is not None else (
        Path(__file__).resolve().parent/'output'/datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
    output.mkdir(parents=True, exist_ok=False)
    b.defaultclock.dt = .1*b.ms
    b.seed(int(seed_value))
    paths = data_generator(params, mode='perf', strength_list=strengths,
                           num_trial=num_trial, threshold=threshold,
                           trial_len=trial_len, bg_len=bg_len, input_amp=input_amp,
                           output_dir=str(output))
    rows = []
    csv_batches = []
    zero_trials = zero_meta = None
    for path in paths:
        trials, meta = load_and_merge_data_with_metadata([path])
        # Keep only scalar outcomes for CSV, not another copy of the trajectories.
        csv_batches.append((path, {key: None if value is None else value[:4]
                                   for key, value in trials.items()}, meta))
        probability, rt_mean, rt_sd = calculate_performance(
            trials, BG_len=meta['BG_len'], trial_len=meta['trial_len'])
        strength = float(meta['evidence_strength'])
        accuracy = None if strength == 0 or probability is None else (
            probability if strength > 0 else 1-probability)
        rows.append(dict(evidence_strength=strength, n_requested=len(trials),
                         n_decided=sum(value is not None for value in trials.values()),
                         p_right_given_decision=probability, accuracy_given_decision=accuracy,
                         mean_decision_ms=rt_mean, std_decision_ms=rt_sd,
                         no_decision_fraction=calculate_fail_rate(trials),
                         file=Path(path).name, metadata=meta))
        if strength == 0:
            zero_trials, zero_meta = trials, meta

    # Direct plotting keeps missing summaries missing and makes the zero explicit.
    x = [row['evidence_strength'] for row in rows]
    def values(key):
        return np.asarray([np.nan if row[key] is None else row[key] for row in rows])
    fig, axes = plt.subplots(1, 2, figsize=(9, 4))
    axes[0].plot(x, values('p_right_given_decision'), 'o-')
    axes[0].set(xlabel='Evidence strength (%)', ylabel='P(right | decision)', ylim=(0, 1))
    means, deviations = values('mean_decision_ms'), values('std_decision_ms')
    if np.isfinite(means).any():
        axes[1].errorbar(x, means, yerr=deviations, fmt='o-', capsize=3)
    else:
        axes[1].text(.5, .5, 'No decisions: RT is undefined', ha='center', transform=axes[1].transAxes)
    axes[1].set(xlabel='Evidence strength (%)', ylabel='Decision time (ms; mean +/- SD)')
    if not np.isfinite(values('p_right_given_decision')).any():
        axes[0].text(.5, .5, 'No decisions: choice probability is undefined',
                     ha='center', transform=axes[0].transAxes, wrap=True)
    margin = max((max(x)-min(x))*.05, .1)
    for ax in axes:
        ax.set_xlim(min(x)-margin, max(x)+margin)
    if not np.isfinite(means).any():
        axes[1].set_yticks([])
    fig.suptitle('Illustrative small batch; not a validated scientific comparison')
    fig.tight_layout()
    fig.savefig(output/'performance_rt.png', dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6, 4))
    plot_energy_landscapes_on_figure(zero_trials, fig, ax, time_window=[],
                                    plot_full_scale=True, metadata=zero_meta,
                                    bin_width=1., delta_ms=20., min_trials=1)
    supported = bool(ax.lines)
    if not supported:
        ax.text(.5, .5, 'No supported landscape\nMore recorded trials/state support are needed',
                ha='center', transform=ax.transAxes)
        ax.set_xlim(-40., 40.)
        ax.set_yticks([])
    ax.set_title('0% evidence; illustrative support threshold of one trial')
    fig.tight_layout()
    fig.savefig(output/'energy_landscape.png', dpi=160)
    plt.close(fig)

    summary = dict(seed=int(seed_value), seed_scope='one stream for this whole batch',
                   python=platform.python_version(),
                   packages={name: version(name) for name in ['Brian2', 'numpy', 'scipy', 'matplotlib']},
                   params=params, conditions=rows, landscape_supported=supported,
                   note='Demonstration only; None is undefined, never zero accuracy or RT.')
    (output/'summary.json').write_text(json.dumps(summary, indent=2, allow_nan=False)+'\n')
    export_trials_csv(output/'trials.csv', csv_batches, seed_value=seed_value)
    print(f'Results and figures: {output.resolve()}')
    print('In DESSiNe_EL choose Load data and plot -> choose files. '
          'Use the 0% file for a landscape. Performance/RT needs all six canonical strengths '
          'with defined decision summaries. '
          'GUI-readable format does not imply the same simulation protocol.')
    if any(row['mean_decision_ms'] is None for row in rows):
        print('Some strengths have no decisions. Use summary.json and the headless figures: '
              'the existing EL Performance/RT plotting paths can fail on undefined summaries.')
    return output


if __name__ == '__main__':
    main()

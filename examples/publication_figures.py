"""Replot the supplied publication estimates or recompute from verified PKLs.

Default mode uses the small, identified arrays in examples/figure_data, so
Git LFS data are unnecessary. --raw recomputes using the current shared
analysis adapter and original PKLs under --data-dir (default: project/data).
Neither mode runs simulations or changes stored records.
"""
import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
import numpy as np

from dessine.core.functions import (calculate_behavior_summary,load_and_merge_data_with_metadata,
    plot_behavioral_summary_on_figure,plot_energy_landscapes_on_figure)
from dessine.core.validation_analysis import integrate_potential
from dessine.validation.data_io import sha256_file

ROOT=Path(__file__).resolve().parents[1]
COLORS={0.:'#0072B2',.5:'#009E73',1.25:'#D55E00'}
WINDOWS=[(s,s+200) for s in range(650,901,50)]
LEVELS=[0.,3.2,6.4,12.8,25.6,51.2]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--raw',action='store_true')
    p.add_argument('--data-dir',type=Path,default=ROOT/'data')
    p.add_argument('--output',type=Path,default=ROOT/'publication-output')
    p.add_argument('--figures',nargs='+',type=int,choices=[8,9,10,11],default=[8,9,10,11])
    args=p.parse_args();out=args.output.resolve();out.mkdir(parents=True,exist_ok=True)
    data=ROOT/'examples/figure_data'
    manifest=json.loads((data/'figure_data_manifest.json').read_text())
    source_files={Path(e['path']).name:e for e in manifest['source_files']}
    def load(ident):
        paths=[args.data_dir/Path(x).name for x in manifest['datasets'][ident]['files']]
        for path in paths:
            if not path.exists():raise FileNotFoundError(f'Missing original PKL: {path}; use default cached mode or fetch the listed LFS files.')
            if sha256_file(path)!=source_files[path.name]['sha256']:raise ValueError(f'Checksum mismatch: {path}')
        return load_and_merge_data_with_metadata(paths)
    def cached(name):
        with np.load(data/name) as a:r={k:a[k].copy() for k in a.files}
        np.testing.assert_allclose(r['potential'],integrate_potential(r['x'],r['drift']),equal_nan=True)
        return r
    def raw_curve(ax,ident,width,bound=40,windows=()):
        trials,meta=load(ident)
        plot_energy_landscapes_on_figure(trials,ax.figure,ax,list(windows),not windows,
           metadata=meta,alignment='absolute',bin_width=width,min_trials=10,delta_ms=20,
           stop_at_decision=True,lim=40,boundary_value=bound,reset_ax=False)
    def save(fig,n):
        fig.tight_layout()
        fig.savefig(out/f'Figure{n}.png',dpi=300,bbox_inches='tight')
        fig.savefig(out/f'Figure{n}.pdf',bbox_inches='tight')
        plt.close(fig)
    for number in args.figures:
        if number==11:
            groups=[]
            table=list(csv.DictReader((data/'behavior.csv').open()))
            for c,label in [(0.,'U'),(1.25,'S')]:
                summaries=[]
                for level in LEVELS:
                    if args.raw:
                        trials,meta=load(f'ARCH-{label}-{level:g}')
                        summary=calculate_behavior_summary(trials,meta['BG_len'],meta['trial_len'],level)
                    else:
                        row=next(r for r in table if float(r['gamma_ei'])==c and float(r['evidence_percent'])==level)
                        summary={k:(float(v) if v else None) for k,v in row.items() if k in
                          ['p_right_given_decision','mean_decision_ms','std_decision_ms','p_right_wilson_lower','p_right_wilson_upper']}
                    summaries.append(summary)
                groups.append(dict(label=rf'$\gamma_{{EI}}=\gamma_{{IE}}={c:g}$',color=COLORS[c],summaries=summaries))
            fig,*_=plot_behavioral_summary_on_figure(LEVELS,groups)
        else:
            fig,ax=plt.subplots(figsize=(7,4.5))
            if number==8:
                if args.raw:raw_curve(ax,'ARCH-S-0',.1)
                else:
                    a=cached('landscape_gamma1.25.npz');ax.plot(a['x'],a['potential'],color=COLORS[1.25])
                ax.set_xlim(-40,40)
            elif number==9:
                if args.raw:raw_curve(ax,'ARCH-S-0',.1,40,WINDOWS)
                else:
                    for w in WINDOWS:
                        a=cached(f'window_B40_{w[0]}_{w[1]}.npz')
                        ax.plot(a['x'],a['potential'],label=f'{w[0]}–{w[1]} ms')
                ax.set_xlim(-40,40)
            else:
                for c,label in [(0.,'U'),(.5,'M'),(1.25,'S')]:
                    if args.raw:
                        start=len(ax.lines);raw_curve(ax,f'ARCH-{label}-0',.4,30)
                        for line in ax.lines[start:]:line.set_color(COLORS[c]);line.set_label(rf'$\gamma_{{EI}}=\gamma_{{IE}}={c:g}$')
                    else:
                        a=cached(f'landscape_bin0.4_gamma{c}.npz');mask=np.abs(a['x'])<=30
                        ax.plot(a['x'][mask],a['potential'][mask],color=COLORS[c],label=rf'$\gamma_{{EI}}=\gamma_{{IE}}={c:g}$')
                ax.set_xlim(-30,30)
            ax.set(xlabel=r'$r_{ER}-r_{EL}$ (Hz)',ylabel=r'$U(x)$ (Hz$^2$/ms)')
            ax.set_title('')
            if ax.get_legend_handles_labels()[1]:ax.legend(frameon=False,fontsize=9)
        save(fig,number)
    (out/'generation.json').write_text(json.dumps(dict(mode='raw PKL reanalysis' if args.raw else 'replot supplied estimates',
       figures=args.figures,manifest_sha256=sha256_file(data/'figure_data_manifest.json'),
       source_sha256=sha256_file(__file__),simulation_run=False),indent=2)+'\n')
    print(f'Wrote figures {args.figures} to {out}; no simulation was run.')


if __name__=='__main__':main()

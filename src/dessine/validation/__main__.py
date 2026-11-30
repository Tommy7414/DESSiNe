import argparse
from pathlib import Path
from .data_io import check_output_directory

DEFAULT_SOURCE = str(Path.cwd() / 'data')


def main():
    parser=argparse.ArgumentParser(description='Reproducible DESSiNe QC; original archive is read-only')
    parser.add_argument('command',choices=['audit','simulate','analyze','report'])
    parser.add_argument('--source',default=DEFAULT_SOURCE)
    parser.add_argument('--output',default='validation/latest')
    parser.add_argument('--max-hours',type=float,default=12.)
    parser.add_argument('--workers',type=int,choices=[1,2],default=2)
    parser.add_argument('--trials-per-seed',type=int,default=10)
    args=parser.parse_args(); output=check_output_directory(args.output,args.source)
    if args.command=='audit':
        from .audit import audit_legacy
        audit_legacy(args.source,output)
    elif args.command=='simulate':
        if not 0<args.max_hours<=12 or args.trials_per_seed<1: parser.error('Use 0 < hours <= 12 and positive trial count')
        from .experiment import run_experiment
        run_experiment(output/'new_simulations',args.max_hours,args.workers,args.trials_per_seed)
    elif args.command=='analyze':
        from .report import analyze
        analyze(output)
    else:
        from .report import create_report
        create_report(output)


if __name__=='__main__': main()

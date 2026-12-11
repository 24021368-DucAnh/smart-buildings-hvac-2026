"""Run the prospective M41 arm against audited R04 and M39 parent receipts."""
import argparse
from pathlib import Path
from team.research.nmindui_20261209.upper_comfort_check import upper_check_policy
from team_tools.independent_observer_screen import run
from team_tools.v10_split_screen import CASES, child

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    for key in ('out', 'source', 'reference'):
        parser.add_argument(key, type=Path)
    parser.add_argument('--case', choices=CASES, default='fairbanks')
    parser.add_argument('--child', choices=['upper_check'])
    args = parser.parse_args()
    paths = [getattr(args, k).resolve() for k in ('out','source','reference')]
    if args.child:
        child(*paths[:2], args.case, args.child, lambda policy, arm: upper_check_policy(policy))
    else:
        run(*paths, args.case, 'upper_check', roles=['upper_check'],
            runner='team_tools.upper_check_screen', activation='warm_changes')

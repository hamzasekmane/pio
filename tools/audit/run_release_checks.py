#!/usr/bin/env python3
"""Pin inputs and retain exact host verification. Does NOT compile/run MQL5."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]


def inputs():
    paths = []
    for directory, suffixes in [('Include', {'.mqh'}), ('Indicators', {'.mq5'}),
                                ('Scripts', {'.mq5'}), ('tools/audit', {'.py', '.hpp'})]:
        paths.extend(p for p in (ROOT / directory).rglob('*') if p.suffix in suffixes)
    paths += [ROOT / 'tools/audit/decision_policy.json', ROOT / 'tools/audit/decision_policy_baseline.json']
    return {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, help='New evidence directory, relative to repository')
    args = parser.parse_args()
    target = (ROOT / args.output).resolve()
    if not target.is_relative_to(ROOT):
        parser.error('output must be inside repository')
    target.mkdir(parents=True, exist_ok=False)
    pinned = inputs()
    (target / 'tested_sha256.json').write_text(json.dumps(pinned, indent=2) + '\n')
    results = []
    commands = [
        [sys.executable, '-m', 'unittest', 'discover', '-s', 'tools/audit', '-p', 'test_*.py', '-v'],
        [sys.executable, 'tools/audit/qsmc_reference_harness.py'],
        [sys.executable, 'tools/audit/mql5_static_check.py'],
        [sys.executable, '-m', 'compileall', '-q', 'tools/audit'],
        ['git', 'diff', '--check'],
    ]
    for command in commands:
        start = time.monotonic()
        run = subprocess.run(command, cwd=ROOT, text=True, capture_output=True)
        results.append(dict(command=command, exit_code=run.returncode,
                            seconds=round(time.monotonic() - start, 3), stdout=run.stdout, stderr=run.stderr))
        (target / 'checks.json').write_text(json.dumps(results, indent=2) + '\n')
        print(' '.join(command), 'exit', run.returncode, results[-1]['seconds'], flush=True)
        print((run.stderr or run.stdout)[-600:], flush=True)
    stable = pinned == inputs()
    (target / 'stability.json').write_text(json.dumps(dict(stable=stable, file_count=len(pinned)), indent=2) + '\n')
    return 0 if stable and all(r['exit_code'] == 0 for r in results) else 1


if __name__ == '__main__':
    raise SystemExit(main())

# Reproducible source reconstruction — 2026-12-20

The current branch is `arena/be515489-pio`, based on the only locally available
commit `24f947cb8fd15015758adadda2ee9c1e59ee6346`. The historical commit names
`a8e63fb`, `c3deeba`, `15178e3` remain unresolved locally; no historical object
or parent relationship is invented or reconstructed.

The next new checkpoint captures **all surviving modified and untracked project
files**, including prior evidence, two independent validator fixes and six tests.
It is a new content checkpoint, not a recovered historical commit. No prior work
is discarded. It establishes a real parent for subsequent independent changes.
`tools/audit/evidence/final_engineering/reconstruction.json` records identity and
confirms all 132 inputs of the preceding 174-test pinned run still match SHA-256.
The older report's dirty-tree/provenance verdict is historical and remains intact.

Inspect the actual checkpoint and subsequent work with:

```sh
git log --format='%H %P %s'
git status --short
python3 -m unittest discover -s tools/audit -p 'test_*.py' -v
```

All older audit limitations, especially native MQL5 and statistical uncertainty,
remain limitations. Capturing a new source checkpoint does not verify MT5.

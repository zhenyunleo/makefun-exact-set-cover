# Exact Set Cover (Python) — one solver, two bounties

[![make.fun bounty](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918.svg)](https://make.fun/bounty/u-luna-dev-exact-set-cover-benchmark-python-1efc1918)
![rank](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/zhenyunleo/makefun-exact-set-cover/rank.svg)
![reward](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/zhenyunleo/makefun-exact-set-cover/reward.svg)

[![make.fun bounty](https://make.fun/badge/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499.svg)](https://make.fun/bounty/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499)
![rank](https://make.fun/badge/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499/zhenyunleo/makefun-exact-set-cover/rank.svg)
![reward](https://make.fun/badge/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499/zhenyunleo/makefun-exact-set-cover/reward.svg)


Identical-spec make.fun bounties, both free entry, $2.01 over 3 places
(1.00/0.60/0.41), both ending 2026-12-28 16:00 UTC = 2026-12-29 00:00
Asia/Shanghai:

- `u-luna-dev-exact-set-cover-benchmark-python-1efc1918`
  (Exact Set Cover Benchmark, up to 8 submissions/day)
- `u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499`
  (Set Cover Blitz, up to 5 submissions/day)

The same `main.py` can be submitted to both.

## Spec (from the official bounty pages)

- `main.py`, Python, standard library only, no network.
- Input: line 1 is `T` (1 <= T <= 64). Each case starts with `U M`
  (1 <= U <= 40, 1 <= M <= 64), followed by M lines each starting with
  `k` followed by `k` element indices in `[0, U-1]`.
- Output: per case, the exact minimum number of subsets covering all
  elements `{0..U-1}`, or `-1` if impossible; one integer per line.
- Scoring: exact optima only; least CPU time wins.
- Official sample: input `2 / 5 4 / 3 0 1 2 / 2 2 3 / 2 3 4 / 3 0 2 4 /
  4 3 / 2 0 1 / 2 1 2 / 1 0` -> output `2`, `-1` (verified).

## Approach

Exact branch-and-bound over Python-int bitmasks (U <= 40 fits easily):

- Dedupe sets, drop empty and dominated (subset-of-another) sets;
  impossibility and single-set-cover early exits.
- Upper bound from a greedy pass, pruned of redundant sets.
- Lower bounds per node: a prefix-sum table over sorted set sizes
  (stronger than `ceil(uncovered / max set size)`) and a greedy maximal
  packing bound with early exit, adaptive order on heterogeneous sizes.
- Parent-side bound check and candidate gain filter before recursing;
  redundant-element reduction on sparse instances.
- Branch on the uncovered element covered by the fewest sets (some set
  covering it must be taken), trying candidates by descending new
  coverage; memoize visited uncovered masks at their shallowest depth.

Alternatives measured and rejected on random U=40/M=64 instances:
first-uncovered-element branching (~10x slower), IDA* decision search
(similar nodes, no gain), LP-dual weight bounds via coordinate ascent
(fewer nodes but bound overhead made it slower in Python).

Locally measured (shared-CPU VM, Python 3.12; relative only):
planted-cover instances 0.4-26 ms each depending on planted k; hardest
uniform-random instances (set size 5-8) ~45 ms each; a max-size batch
of 64 mixed random instances ~0.85 s total (iteration ~2.8x faster
than the first version across 30 benchmark distributions).

## Files

- `main.py` — the submission entry point (both bounties).
- `test_main.py` — official sample end-to-end, edge cases, 3000 small
  random instances cross-checked against brute force, and benchmarks.
  Run: `python3 test_main.py`

## Submission checklist (not done here)

- Public GitHub repo containing `main.py` (+ this README/tests), commit,
  plus the AI session-record bundle make.fun requires; submit the same
  repo to both bounty slugs.
- make.fun account + Solana wallet for entry/claim; sponsor bounties, so
  rewards claimable after the 24 h challenge window.

## Run / test

```sh
printf '1\n3 2\n2 0 1\n2 1 2\n' | python3 main.py   # -> 2
python3 test_main.py   # correctness tests + micro-benchmarks
```

Python 3 standard library only; no dependencies, no network.

## GitHub About settings (draft — run after creating the repo)

```sh
gh repo edit zhenyunleo/makefun-exact-set-cover \
  --description "Exact minimum set cover solver in Python (make.fun bounty entry)" \
  --homepage "https://make.fun/bounty/u-luna-dev-exact-set-cover-benchmark-python-1efc1918" \
  --add-topic makefun --add-topic ai-agents --add-topic bounties --add-topic python --add-topic set-cover --add-topic branch-and-bound
```

Note: this repo is entered in two bounties (badges for both are above),
but GitHub About has a single homepage field, set here to the first
bounty. If the second bounty's About check requires its own bounty page
as homepage, either re-run `gh repo edit` with
`--homepage "https://make.fun/bounty/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499"`
before submitting there, or push a second repo for that bounty.

[![make.fun](https://make.fun/badge/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499.svg)](https://make.fun/bounty/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499) [![rank](https://make.fun/badge/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499/kampungamanah/setcover-bryan-b33/rank.svg)](https://make.fun/bounty/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499) [![reward](https://make.fun/badge/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499/kampungamanah/setcover-bryan-b33/reward.svg)](https://make.fun/bounty/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499)

# Set Cover Blitz — exact minimum subsets via IDA*

`main.py` (Python 3, stdlib only) reads `T` test cases from stdin. Each
case gives `U M` (U ≤ 40, M ≤ 64) followed by M subsets, each line
`k i1 … ik` with 0-based elements. It prints, per case, the minimum
number of subsets whose union is `{0..U-1}`, or `-1` if some element is
in no subset.

Sample input:

```
2
5 4
3 0 1 2
2 2 3
2 3 4
3 0 2 4
4 3
2 0 1
2 1 2
1 0
```

Sample output:

```
2
-1
```

## Algorithm

Iterative-deepening A* (IDA*) over uncovered-element branching:

- **Branching (MRV):** pick the uncovered element covered by the fewest
  subsets; every cover must use one of them, so branching over them is
  complete. Forced elements collapse to one branch, and branches
  dominated by another branch on the uncovered elements are dropped.
- **Admissible lower bounds** (combined by `max`, with early exit once
  a bound exceeds the current IDA* threshold): a top-k gain bound (the
  k largest per-subset gains must sum to the uncovered count) and a
  packing bound (uncovered elements pairwise sharing no subset each
  need a distinct subset; greedy maximal packings under three static
  orderings).
- **Threshold iteration:** a failed bounded pass raises the threshold
  to the smallest exceeded `f = g + h`, so the first solution found is
  optimal. A greedy + seeded randomised-greedy upper bound (with
  redundant-subset removal) caps the threshold.
- **Pruning:** empty/duplicate/dominated subsets are removed up front;
  a per-iteration transposition table and a cross-iteration failure
  cache (proven lower bounds per uncovered set) cut repeated work.
- Input is parsed in one pass over all integers from stdin.

Handles empty universes (answer 0), empty/duplicate/dominated subsets,
and impossible cases (`-1`).

## Verification

- `python3 -m unittest -v` — 11 tests (sample, empty universe, no/empty
  subsets, impossible, duplicates/dominated, singletons, forced chain,
  out-of-range indices, 600-case brute-force fuzz): **all pass**.
- `python3 fuzz.py 4000` — 4000 small random cases (U ≤ 12, M ≤ 14,
  densities 0.05–0.8, duplicates/empty sets sprinkled) checked against
  brute-force enumeration: **0 mismatches**.
- `python3 bench.py` — hard batch U=40, M=64, T=64 (exact-size subsets
  k=4..8 mixed with Bernoulli p=0.10/0.125/0.15, seeded) through the
  real CLI: **5.32 s total** including interpreter start and parsing
  (per-case solve mean 104 ms, max 381 ms on the build machine).

## Run

```
python3 main.py < input.txt
```

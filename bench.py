#!/usr/bin/env python3
"""Hard benchmark: U=40, M=64, T=64 mixed-density cases via stdin/stdout.

Mixes exact-size subsets (k=4..8, the hardest regime for exact cover
proofs) with Bernoulli subsets (p=0.1/0.15). Reports wall time for the
whole batch through the real CLI entrypoint, plus per-case timing via
solve_one. Deterministic seeds.
"""
import random
import subprocess
import sys
import time

from main import solve_one

U, M, T = 40, 64, 64


def gen_cases():
    rng = random.Random(20261228)
    cases = []
    for i in range(T):
        kind = i % 8
        masks = []
        for _ in range(M):
            if kind < 5:  # exact-size k = 4..8
                k = 4 + kind
                mask = 0
                for e in rng.sample(range(U), k):
                    mask |= 1 << e
            else:  # Bernoulli p = 0.10 / 0.125 / 0.15
                p = (0.10, 0.125, 0.15)[kind - 5]
                mask = 0
                for e in range(U):
                    if rng.random() < p:
                        mask |= 1 << e
            masks.append(mask)
        cases.append(masks)
    return cases


def to_input(cases):
    lines = [str(len(cases))]
    for masks in cases:
        lines.append(f"{U} {len(masks)}")
        for mask in masks:
            elems = [e for e in range(U) if (mask >> e) & 1]
            lines.append(" ".join([str(len(elems))] + [str(e) for e in elems]))
    return "\n".join(lines) + "\n"


def main():
    cases = gen_cases()
    payload = to_input(cases)

    start = time.perf_counter()
    proc = subprocess.run(
        [sys.executable, "main.py"], input=payload,
        capture_output=True, text=True, check=True,
    )
    cli_time = time.perf_counter() - start
    answers = proc.stdout.split()
    assert len(answers) == T, f"expected {T} answers, got {len(answers)}"

    per_case = []
    for masks in cases:
        t0 = time.perf_counter()
        solve_one(U, masks)
        per_case.append(time.perf_counter() - t0)

    print(f"bench: U={U} M={M} T={T}")
    print(f"answers: {' '.join(answers)}")
    print(f"CLI total (incl. interpreter start + parse): {cli_time:.3f}s")
    print(f"per-case solve_one: mean {sum(per_case)/len(per_case)*1000:.1f}ms "
          f"max {max(per_case)*1000:.1f}ms total {sum(per_case):.3f}s")


if __name__ == "__main__":
    main()

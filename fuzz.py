#!/usr/bin/env python3
"""Fuzz solve_one against brute force on >=3000 small random cases."""
import itertools
import random
import sys
import time

from main import solve_one


def brute(u, masks):
    full = (1 << u) - 1
    for r in range(len(masks) + 1):
        for combo in itertools.combinations(masks, r):
            union = 0
            for m in combo:
                union |= m
            if union == full:
                return r
    return -1


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 4000
    rng = random.Random(987654321)
    mismatches = 0
    start = time.perf_counter()
    for case in range(n):
        u = rng.randint(0, 12)
        m = rng.randint(0, 14)
        p = rng.choice((0.05, 0.15, 0.3, 0.5, 0.8))
        masks = []
        for _ in range(m):
            mask = 0
            for e in range(u):
                if rng.random() < p:
                    mask |= 1 << e
            masks.append(mask)
        # Sprinkle duplicates / empty sets.
        if masks and rng.random() < 0.3:
            masks.append(rng.choice(masks))
        if rng.random() < 0.2:
            masks.append(0)
        got, want = solve_one(u, masks), brute(u, masks)
        if got != want:
            mismatches += 1
            print(f"MISMATCH case={case} u={u} masks={masks} got={got} want={want}")
    elapsed = time.perf_counter() - start
    print(f"fuzz: {n} cases, {mismatches} mismatches, {elapsed:.2f}s")
    return 1 if mismatches else 0


if __name__ == "__main__":
    sys.exit(main())

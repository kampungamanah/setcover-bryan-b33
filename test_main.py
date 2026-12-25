#!/usr/bin/env python3
"""Unit tests + small brute-force fuzz for main.py. Run: python3 -m unittest -v"""
import itertools
import random
import unittest

from main import solve_one, solve_text

SAMPLE_IN = (
    "2\n5 4\n3 0 1 2\n2 2 3\n2 3 4\n3 0 2 4\n"
    "4 3\n2 0 1\n2 1 2\n1 0\n"
)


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


class TestSolve(unittest.TestCase):
    def test_sample(self):
        self.assertEqual(solve_text(SAMPLE_IN), "2\n-1\n")

    def test_empty_universe(self):
        self.assertEqual(solve_one(0, []), 0)
        self.assertEqual(solve_text("1\n0 0\n"), "0\n")

    def test_no_subsets(self):
        self.assertEqual(solve_one(3, []), -1)

    def test_empty_subsets_only(self):
        self.assertEqual(solve_one(2, [0, 0, 0]), -1)

    def test_impossible_element(self):
        self.assertEqual(solve_one(4, [0b0011, 0b0110]), -1)

    def test_single_full_set(self):
        self.assertEqual(solve_one(5, [0b11111, 0b00011]), 1)

    def test_duplicates_and_dominated(self):
        masks = [0b011, 0b011, 0b001, 0b110, 0b010, 0b100]
        self.assertEqual(solve_one(3, masks), 2)

    def test_all_singletons(self):
        self.assertEqual(solve_one(6, [1 << e for e in range(6)]), 6)

    def test_forced_chain(self):
        # Each element pair forces overlapping choices; optimum is 3.
        masks = [0b000011, 0b000110, 0b001100, 0b011000, 0b110000]
        self.assertEqual(solve_one(6, masks), 3)

    def test_out_of_range_indices_ignored(self):
        self.assertEqual(solve_text("1\n2 2\n3 0 1 9\n1 0\n"), "1\n")

    def test_fuzz_vs_brute(self):
        rng = random.Random(20261225)
        for _ in range(600):
            u = rng.randint(0, 10)
            m = rng.randint(0, 12)
            masks = []
            for _ in range(m):
                mask = 0
                for e in range(u):
                    if rng.random() < rng.choice((0.15, 0.3, 0.5)):
                        mask |= 1 << e
                masks.append(mask)
            self.assertEqual(solve_one(u, masks), brute(u, masks),
                             f"u={u} masks={masks}")


if __name__ == "__main__":
    unittest.main()

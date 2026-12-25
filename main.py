#!/usr/bin/env python3
"""Exact minimum set cover via iterative-deepening A* (IDA*).

Input (stdin, whitespace separated integers):
    T
    U M                -- per test case: universe size, number of subsets
    k i1 i2 ... ik     -- M lines, elements are 0-based indices < U
Output: one line per case, the minimum number of subsets whose union is
{0..U-1}, or -1 when some element belongs to no subset.

Algorithm (original implementation, stdlib only)
-------------------------------------------------
The search is IDA*: depth-first search bounded by f = g + h, where g is
the number of subsets chosen so far and h is an admissible lower bound on
the subsets still needed.  When a bounded pass fails, the threshold is
raised to the smallest f value that exceeded it (classic IDA*), so the
first solution found is optimal.  A greedy / randomised-greedy upper
bound caps the threshold: if it ever reaches that cap, the incumbent is
optimal and the search stops.

Branching picks the uncovered element covered by the fewest subsets
(minimum-remaining-values): every cover must use one of those subsets,
so branching over them is complete, and forced elements (one covering
subset) collapse to a single branch.  Branches dominated by another
branch (subset of it on the uncovered elements) are dropped.

Admissible lower bounds combined by max():
  * top-k gain bound -- the k largest gains (new elements a subset can
    add) must sum to at least the uncovered count;
  * packing bound -- a set of uncovered elements no two of which share
    a subset needs one distinct subset per element (greedy maximal
    packings under a few orderings, largest kept).

Preprocessing removes empty and duplicate subsets and any subset that
is contained in another.  A transposition table records, per IDA*
iteration, the shallowest depth at which each uncovered-set was seen;
revisits at no smaller depth are pruned.  A failure cache records proven
lower bounds for uncovered-sets across iterations.
"""

import sys

INF = 10 ** 9


def _bits(mask):
    """Yield indices of set bits in mask."""
    while mask:
        low = mask & -mask
        yield low.bit_length() - 1
        mask ^= low


def _preprocess(masks):
    """Drop empty, duplicate and dominated (contained) subsets."""
    uniq = list({m for m in masks if m})
    uniq.sort(key=lambda m: -m.bit_count())
    kept = []
    for m in uniq:
        # m is dominated if an already-kept (no smaller) subset covers it.
        if any(m & ~k == 0 for k in kept):
            continue
        kept.append(m)
    return kept


def _greedy_upper_bound(full, masks):
    """Best cover size found by greedy plus seeded randomised greedy.

    Returns INF if the universe cannot be covered at all.
    """
    union = 0
    for m in masks:
        union |= m
    if union != full:
        return INF
    if full == 0:
        return 0

    def finish(chosen):
        # Remove redundant subsets, last chosen first.
        cover_count = {}
        for m in chosen:
            for e in _bits(m):
                cover_count[e] = cover_count.get(e, 0) + 1
        kept = []
        for m in reversed(chosen):
            if all(cover_count[e] > 1 for e in _bits(m)):
                for e in _bits(m):
                    cover_count[e] -= 1
            else:
                kept.append(m)
        return len(kept)

    def greedy_pick(uncovered, rng_state):
        # Pick among the top few gains; rng_state None means pure greedy.
        gains = [(m & uncovered).bit_count() for m in masks]
        best_gain = max(gains)
        if rng_state is None:
            return masks[gains.index(best_gain)]
        # Accept anything within 80% of the best gain.
        cutoff = max(1, (best_gain * 4 + 4) // 5)
        cands = [m for m, g in zip(masks, gains) if g >= cutoff]
        # Small deterministic LCG so runs are reproducible.
        rng_state[0] = (rng_state[0] * 6364136223846793005 + 1442695040888963407) % (1 << 64)
        return cands[(rng_state[0] >> 33) % len(cands)]

    best = INF
    for trial in range(41):
        rng_state = None if trial == 0 else [0x9E3779B97F4A7C15 ^ (trial * 0x2545F4914F6CDD1D)]
        uncovered = full
        chosen = []
        while uncovered:
            m = greedy_pick(uncovered, rng_state)
            chosen.append(m)
            uncovered &= ~m
            if len(chosen) >= best:  # cannot improve; abandon trial
                break
        else:
            best = min(best, finish(chosen))
    return best


class _IdaStar:
    def __init__(self, universe_size, masks):
        self.u = universe_size
        self.masks = masks
        self.full = (1 << universe_size) - 1
        # elem_sets[e]: indices of subsets containing e.
        self.elem_sets = [[] for _ in range(universe_size)]
        for idx, m in enumerate(masks):
            for e in _bits(m):
                self.elem_sets[e].append(idx)
        # conflict[e]: elements that share some subset with e (incl. e).
        self.conflict = [0] * universe_size
        for e in range(universe_size):
            c = 0
            for idx in self.elem_sets[e]:
                c |= masks[idx]
            self.conflict[e] = c
        # Static element orderings for greedy packings: rarest element
        # first, smallest conflict neighbourhood first, natural order.
        self.pack_orders = (
            sorted(range(universe_size), key=lambda e: len(self.elem_sets[e])),
            sorted(range(universe_size), key=lambda e: self.conflict[e].bit_count()),
            list(range(universe_size)),
        )
        self.fail_lb = {}   # uncovered -> proven lower bound on sets needed
        self.seen = {}      # per-iteration transposition table
        self.threshold = 0
        self.upper = INF

    # -- admissible lower bound -------------------------------------------
    def lower_bound(self, uncovered, gains, cap=INF):
        """Admissible bound; may stop early once it exceeds cap (the
        partial value returned is still admissible)."""
        proven = self.fail_lb.get(uncovered, 0)
        if proven > cap:
            return proven
        need = uncovered.bit_count()
        max_gain = max(gains) if gains else 0
        if max_gain == 0:
            return INF
        # Cheap ceil bound first; often enough to prune.
        bound = -(-need // max_gain)
        if bound > cap:
            return bound
        # Top-k gain bound.
        total = 0
        topk = 0
        for g in sorted(gains, reverse=True):
            if total >= need or g == 0:
                break
            total += g
            topk += 1
            if topk > cap:
                return topk
        if total < need:
            return INF  # remaining subsets cannot cover (shouldn't happen)
        if topk > bound:
            bound = topk
        # Packing bound: greedy maximal sets of pairwise-incompatible
        # uncovered elements under a few static orderings.
        for order in self.pack_orders:
            remaining = uncovered
            packing = 0
            for e in order:
                if (remaining >> e) & 1:
                    packing += 1
                    if packing > cap:
                        return packing
                    remaining &= ~self.conflict[e]
                    if not remaining:
                        break
            if packing > bound:
                bound = packing
        return bound if bound >= proven else proven

    # -- bounded DFS --------------------------------------------------------
    def dfs(self, uncovered, depth):
        """Return (found, next_threshold_candidate)."""
        if uncovered == 0:
            return True, depth
        gains = [(m & uncovered).bit_count() for m in self.masks]
        h = self.lower_bound(uncovered, gains, cap=self.threshold - depth)
        f = depth + h
        if f > self.threshold:
            return False, f
        prev = self.seen.get(uncovered)
        if prev is not None and prev <= depth:
            return False, INF
        self.seen[uncovered] = depth

        # Branch on the uncovered element with fewest covering subsets.
        branch_elem = -1
        branch_sets = None
        for e in _bits(uncovered):
            covering = self.elem_sets[e]
            if branch_sets is None or len(covering) < len(branch_sets):
                branch_elem = e
                branch_sets = covering
                if len(covering) <= 1:
                    break
        if not branch_sets:
            return False, INF  # uncoverable element

        # Order branches by gain descending; drop dominated branches.
        ordered = sorted(branch_sets, key=lambda i: -gains[i])
        branches = []
        for i in ordered:
            mi = self.masks[i] & uncovered
            if any(mi & ~mj == 0 for mj in branches):
                continue
            branches.append(mi)

        next_threshold = INF
        for mi in branches:
            found, cand = self.dfs(uncovered & ~mi, depth + 1)
            if found:
                return True, cand
            if cand < next_threshold:
                next_threshold = cand
        # This uncovered set provably needs more than threshold-depth sets.
        proven = self.threshold - depth + 1
        if proven > self.fail_lb.get(uncovered, 0):
            self.fail_lb[uncovered] = proven
        return False, next_threshold

    def solve(self):
        if self.u == 0:
            return 0
        self.upper = _greedy_upper_bound(self.full, self.masks)
        if self.upper >= INF:
            return -1
        gains = [m.bit_count() for m in self.masks]
        self.threshold = self.lower_bound(self.full, gains)
        while True:
            if self.threshold >= self.upper:
                return self.upper
            self.seen = {}
            found, next_threshold = self.dfs(self.full, 0)
            if found:
                return next_threshold  # dfs propagates the solution depth
            if next_threshold >= INF:
                return self.upper if self.upper < INF else -1
            self.threshold = next_threshold


def solve_one(universe_size, masks):
    """Minimum subsets covering {0..universe_size-1}, or -1."""
    if universe_size == 0:
        return 0
    full = (1 << universe_size) - 1
    masks = [m & full for m in masks]
    union = 0
    for m in masks:
        union |= m
    if union != full:
        return -1
    masks = _preprocess(masks)
    return _IdaStar(universe_size, masks).solve()


def solve_text(text):
    data = list(map(int, text.split()))
    if not data:
        return ""
    pos = 0
    t = data[pos]
    pos += 1
    out = []
    for _ in range(t):
        if pos + 1 >= len(data) + 1 or pos >= len(data):
            break
        u = data[pos]
        m = data[pos + 1] if pos + 1 < len(data) else 0
        pos += 2
        masks = []
        for _ in range(m):
            if pos >= len(data):
                break
            k = data[pos]
            pos += 1
            mask = 0
            for _ in range(k):
                if pos >= len(data):
                    break
                e = data[pos]
                pos += 1
                if 0 <= e < u:
                    mask |= 1 << e
            masks.append(mask)
        out.append(str(solve_one(u, masks)))
    return "\n".join(out) + ("\n" if out else "")


def main():
    sys.stdout.write(solve_text(sys.stdin.buffer.read().decode()))


if __name__ == "__main__":
    main()

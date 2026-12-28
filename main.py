"""Exact minimum set cover solver (make.fun bounty spec).

Input: T cases; each case U M then M lines "k e1 ... ek".
Output: exact minimum cover size per case, or -1 if impossible.
Python standard library only.

Approach: branch-and-bound over Python-int bitmasks.
- Dedupe sets; drop dominated sets (subset of another), checking each
  size group only against strictly larger kept sets.
- Redundant-element reduction on sparse instances with a bound gap:
  element e is redundant if some other element f is only covered by
  sets that also cover e (covering f then covers e automatically).
- Upper bound from two deterministic greedy passes + redundant removal.
- Lower bound table: lb_table[c] = smallest t such that the t largest
  set sizes sum to >= c (stronger than ceil(c / max_size) when set
  sizes vary). Checked in the parent before recursing, so pruned
  children never pay a function call; branch candidates whose gain is
  too small to satisfy the bound are filtered before sorting.
- Greedy maximal-packing lower bound per node with early exit at the
  pruning threshold. Packing order adapts to set-size heterogeneity:
  co-coverage order for Bernoulli-like instances, lowest-bit otherwise.
- Branch on the uncovered element covered by the fewest sets, trying
  candidates by descending new coverage; memoize visited uncovered
  masks at their shallowest depth (checked before the packing bound).
"""
import sys
from bisect import bisect_left

BITS = [1 << e for e in range(64)]


def _drop_dominated(masks):
    """Drop sets that are a subset of another set.

    Input must be deduped and nonzero. Output sorted by descending
    size. Equal-size sets can only dominate each other if equal
    (already deduped), so each size group is only checked against
    strictly larger kept sets.
    """
    masks.sort(key=int.bit_count, reverse=True)
    kept = []
    i = 0
    n = len(masks)
    while i < n:
        sz = masks[i].bit_count()
        j = i
        while j < n and masks[j].bit_count() == sz:
            j += 1
        survivors = []
        for m in masks[i:j]:
            for k in kept:
                if m & ~k == 0:
                    break
            else:
                survivors.append(m)
        kept.extend(survivors)
        i = j
    return kept


def _bounds(masks, nfull):
    """(sizes desc, prefix sums, lb_table) for the given masks."""
    sizes = [m.bit_count() for m in masks]
    pref = [0]
    for s in sizes:
        pref.append(pref[-1] + s)
    lb_table = [bisect_left(pref, c) for c in range(nfull + 1)]
    return sizes, pref, lb_table


def solve_one(U, masks_in):
    """Exact minimum set cover size for universe {0..U-1}, or -1."""
    full = (1 << U) - 1
    if not full:
        return 0
    masks = list({m for m in masks_in if m})
    union = 0
    for m in masks:
        union |= m
    if union != full:
        return -1
    if full in masks:
        return 1
    masks = _drop_dominated(masks)
    bc = int.bit_count
    nfull = U
    sizes, pref, lb_table = _bounds(masks, nfull)

    # --- upper bound: two greedy passes, then remove redundant sets ---
    def greedy(order):
        unc = full
        chosen = []
        while unc:
            best = 0
            bestgain = -1
            for m in order:
                g = bc(m & unc)
                if g > bestgain:
                    bestgain = g
                    best = m
            unc &= ~best
            chosen.append(best)
        return chosen

    cover = greedy(masks)
    if len(masks) > 1:
        c2 = greedy(masks[::-1])
        if len(c2) < len(cover):
            cover = c2
    i = len(cover) - 1
    while i >= 0:
        rest = 0
        for j, x in enumerate(cover):
            if j != i:
                rest |= x
        if rest & full == full:
            del cover[i]
        i -= 1
    ub = len(cover)
    if lb_table[nfull] >= ub:
        return ub

    # --- redundant-element reduction (sparse instances, bound gap) ---
    # inter[f] = intersection of sets covering f; e in inter[f] means
    # every set covering f also covers e, so e is redundant given f.
    # Sequential removal is safe: a removed element's witness, if later
    # removed itself, is implied by a further witness (transitivity),
    # and equivalent elements keep at least one representative.
    if pref[-1] <= 7 * U and ub - lb_table[nfull] >= 2:
        inter = [full] * U
        for m in masks:
            mm = m
            while mm:
                b = mm & -mm
                inter[b.bit_length() - 1] &= m
                mm ^= b
        witness = [0] * U  # witness[e]: bitmask of f implying e
        for f in range(U):
            mm = inter[f] & ~BITS[f]
            bf = BITS[f]
            while mm:
                b = mm & -mm
                witness[b.bit_length() - 1] |= bf
                mm ^= b
        remaining = full
        for e in range(U):
            if witness[e] & remaining & ~BITS[e]:
                remaining &= ~BITS[e]
        if remaining != full:
            full = remaining
            nfull = bc(full)
            masks = _drop_dominated(
                list({m & full for m in masks if m & full}))
            if full in masks:
                return 1
            sizes, pref, lb_table = _bounds(masks, nfull)
            # ub stays valid: the greedy cover also covers the reduced
            # universe. Extend pref so pref[best-...] indexing is safe
            # even if fewer masks remain than ub.
            while len(pref) <= ub:
                pref.append(pref[-1])
            if lb_table[nfull] >= ub:
                return ub

    # --- element -> covering sets, co-coverage masks ---
    elem_sets = [[] for _ in range(U)]
    co = [0] * U
    for m in masks:
        mm = m
        while mm:
            b = mm & -mm
            e = b.bit_length() - 1
            elem_sets[e].append(m)
            co[e] |= m
            mm ^= b
    degs = [len(s) for s in elem_sets]
    elems = [e for e in range(U) if full >> e & 1]
    order_deg = sorted(elems, key=degs.__getitem__)
    _order_co = [None]

    def order_co():
        if _order_co[0] is None:
            co_size = [bc(c) for c in co]
            _order_co[0] = sorted(elems, key=co_size.__getitem__)
        return _order_co[0]

    def packing_bit(limit):
        # Greedy maximal packing of full, lowest-bit order, early exit.
        cnt = 0
        u = full
        while u:
            b = u & -u
            cnt += 1
            if cnt >= limit:
                return cnt
            u &= ~co[b.bit_length() - 1]
        return cnt

    def packing_order(limit, order):
        cnt = 0
        u = full
        for e in order:
            if u & BITS[e]:
                cnt += 1
                if cnt >= limit:
                    return cnt
                u &= ~co[e]
                if not u:
                    break
        return cnt

    # Root packing bound: only useful if it reaches ub (early exit);
    # try the other orders only when the first is close.
    lb = lb_table[nfull]
    p = packing_bit(ub)
    if p > lb:
        lb = p
    if lb < ub and p >= ub - 2:
        for p in (packing_order(ub, order_co()),
                  packing_order(ub, order_deg)):
            if p > lb:
                lb = p
    if lb >= ub:
        return ub

    # Packing order inside the search: co-coverage order is much
    # stronger when set sizes are heterogeneous (Bernoulli-like),
    # lowest-bit order is cheaper when sizes are uniform.
    mean_sz = pref[-1] / len(sizes)
    var = sum(s * s for s in sizes) / len(sizes) - mean_sz * mean_sz
    if sizes[-1] <= 3 and var > 0.09 * mean_sz * mean_sz:
        pack_order = order_co()
    else:
        pack_order = None

    best = ub
    seen = {}

    def dfs(unc, depth, cnt, _co=co, _bits=BITS, _es=elem_sets,
            _lbt=lb_table, _seen=seen, _border=order_deg,
            _porder=pack_order, _bc=bc, _pref=pref):
        # Invariant (checked by caller): depth + lb_table[cnt] < best.
        nonlocal best
        prev = _seen.get(unc)
        if prev is not None and prev <= depth:
            return
        # Packing bound with early exit at the pruning threshold.
        limit = best - depth
        c = 0
        u = unc
        if _porder is None:
            while u:
                b = u & -u
                c += 1
                if c >= limit:
                    return
                u &= ~_co[b.bit_length() - 1]
        else:
            for e in _porder:
                if u & _bits[e]:
                    c += 1
                    if c >= limit:
                        return
                    u &= ~_co[e]
                    if not u:
                        break
        _seen[unc] = depth
        # Branch element: uncovered element covered by fewest sets
        # (first present in min-degree order).
        branch = None
        for e in _border:
            if unc & _bits[e]:
                branch = _es[e]
                break
        nd = depth + 1
        if len(branch) == 1:
            m = branch[0]
            child = unc & ~m
            if not child:
                if nd < best:
                    best = nd
                return
            ccnt = cnt - _bc(m & unc)
            if nd + _lbt[ccnt] < best:
                dfs(child, nd, ccnt)
            return
        # A child can only improve if nd + lb_table[cnt-gain] < best,
        # i.e. cnt-gain <= pref[best-nd-1]; filter before sorting.
        min_gain = cnt - _pref[best - nd - 1]
        cand = [(-g, m) for m in branch
                if (g := _bc(m & unc)) >= min_gain]
        cand.sort()
        for negg, m in cand:
            child = unc & ~m
            if not child:
                if nd < best:
                    best = nd
                continue
            ccnt = cnt + negg
            if nd + _lbt[ccnt] < best:
                dfs(child, nd, ccnt)

    dfs(full, 0, nfull)
    return best


def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    if not data:
        return
    pos = 1
    out = []
    for _ in range(data[0]):
        U = data[pos]
        M = data[pos + 1]
        pos += 2
        masks = []
        for _ in range(M):
            k = data[pos]
            pos += 1
            m = 0
            for j in range(pos, pos + k):
                m |= 1 << data[j]
            pos += k
            masks.append(m)
        out.append(str(solve_one(U, masks)))
    sys.stdout.write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()

import sys


def solve_one(U, masks):
    """Exact minimum set cover size for universe {0..U-1}, or -1."""
    full = (1 << U) - 1
    if not full:
        return 0
    masks = list({m for m in masks if m})
    union = 0
    for m in masks:
        union |= m
    if union != full:
        return -1
    if full in masks:
        return 1
    # Drop dominated sets (subset of another set can never help).
    masks.sort(key=int.bit_count, reverse=True)
    kept = []
    for m in masks:
        for k in kept:
            if m & ~k == 0:
                break
        else:
            kept.append(m)
    masks = kept
    maxcov = masks[0].bit_count()

    elem_sets = [[] for _ in range(U)]  # element -> masks covering it
    co = [0] * U  # element -> elements sharing some set with it
    for m in masks:
        mm = m
        while mm:
            b = mm & -mm
            e = b.bit_length() - 1
            elem_sets[e].append(m)
            co[e] |= m
            mm ^= b
    elem_sets = [tuple(s) for s in elem_sets]
    degs = [len(s) for s in elem_sets]

    def greedy(order):
        unc = full
        cnt = 0
        while unc:
            best = 0
            bestgain = -1
            for m in order:
                g = (m & unc).bit_count()
                if g > bestgain:
                    bestgain = g
                    best = m
            unc &= ~best
            cnt += 1
        return cnt

    ub = greedy(masks)
    if len(masks) > 1:
        ub = min(ub, greedy(masks[::-1]))

    def packing_lb(unc):
        # Greedy maximal packing: picked elements are pairwise not
        # co-coverable by one set, so each needs a distinct set.
        cnt = 0
        u = unc
        while u:
            b = u & -u
            cnt += 1
            u &= ~co[b.bit_length() - 1]
        return cnt

    lb = (U + maxcov - 1) // maxcov
    p = packing_lb(full)
    if p > lb:
        lb = p
    if lb >= ub:
        return ub

    best = [ub]
    seen = {}  # uncovered mask -> shallowest depth already explored
    bc = int.bit_count

    def dfs(unc, depth):
        if not unc:
            if depth < best[0]:
                best[0] = depth
            return
        if depth + (bc(unc) + maxcov - 1) // maxcov >= best[0]:
            return
        if depth + packing_lb(unc) >= best[0]:
            return
        prev = seen.get(unc)
        if prev is not None and prev <= depth:
            return
        seen[unc] = depth
        # Branch on the uncovered element covered by fewest sets:
        # some set covering it must be chosen.
        u = unc
        branch = None
        branch_deg = 1 << 30
        while u:
            b = u & -u
            e = b.bit_length() - 1
            d = degs[e]
            if d < branch_deg:
                branch_deg = d
                branch = elem_sets[e]
                if d <= 2:
                    break
            u ^= b
        nd = depth + 1
        for m in sorted(branch, key=lambda m: bc(m & unc), reverse=True):
            dfs(unc & ~m, nd)

    dfs(full, 0)
    return best[0]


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

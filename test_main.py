"""Correctness tests + benchmarks. Run: python3 test_main.py"""
import itertools
import random
import subprocess
import sys
import time

from main import solve_one

SAMPLE_IN = (
    "2\n5 4\n3 0 1 2\n2 2 3\n2 3 4\n3 0 2 4\n"
    "4 3\n2 0 1\n2 1 2\n1 0\n"
)


def brute(U, masks):
    full = (1 << U) - 1
    for k in range(len(masks) + 1):
        for comb in itertools.combinations(masks, k):
            u = 0
            for m in comb:
                u |= m
            if u == full:
                return k
    return -1


def rand_inst(U, M, sz, rng, coverable=True):
    masks = []
    for _ in range(M):
        m = 0
        for e in rng.sample(range(U), min(sz, U)):
            m |= 1 << e
        masks.append(m)
    if coverable:
        u = 0
        for m in masks:
            u |= m
        for e in range(U):
            if not (u >> e) & 1:
                masks[rng.randrange(M)] |= 1 << e
    return masks


def planted(U, M, plant_k, decoy_sz, rng):
    elems = list(range(U))
    rng.shuffle(elems)
    masks = []
    per = U // plant_k
    for i in range(plant_k):
        chunk = elems[i * per:(i + 1) * per if i < plant_k - 1 else U]
        m = 0
        for e in chunk:
            m |= 1 << e
        for e in rng.sample(range(U), 2):
            m |= 1 << e
        masks.append(m)
    while len(masks) < M:
        m = 0
        for e in rng.sample(range(U), decoy_sz):
            m |= 1 << e
        masks.append(m)
    rng.shuffle(masks)
    return masks


def main():
    # official sample, end to end
    p = subprocess.run(
        [sys.executable, "main.py"], input=SAMPLE_IN.encode(),
        capture_output=True, check=True,
    )
    assert p.stdout == b"2\n-1\n", p.stdout
    # edge cases
    assert solve_one(1, [1]) == 1
    assert solve_one(1, [0]) == -1
    assert solve_one(3, [0b111, 0b001]) == 1
    assert solve_one(3, [0b011, 0b110]) == 2
    assert solve_one(3, [0b011, 0b011]) == -1
    # brute-force cross-check on small random instances
    rng = random.Random(42)
    for _ in range(3000):
        U = rng.randint(1, 12)
        M = rng.randint(1, 14)
        masks = []
        for _ in range(M):
            m = 0
            for e in range(U):
                if rng.random() < 0.35:
                    m |= 1 << e
            masks.append(m)
        assert solve_one(U, masks) == brute(U, masks), (U, masks)
    print("all correctness tests passed (sample + edges + 3000 brute-force)")

    rng = random.Random(7)
    scenarios = []
    for sz in (3, 5, 8, 12):
        scenarios.append((
            f"random U40 M64 set-size {sz}",
            [(40, rand_inst(40, 64, sz, rng)) for _ in range(20)],
        ))
    for pk in (4, 6, 8):
        scenarios.append((
            f"planted cover k={pk}, decoys size 6",
            [(40, planted(40, 64, pk, 6, rng)) for _ in range(20)],
        ))
    scenarios.append((
        "batch of 64 mixed (max-size batch)",
        [(40, rand_inst(40, 64, rng.choice([4, 5, 6, 8]), rng))
         for _ in range(64)],
    ))
    for name, insts in scenarios:
        t0 = time.perf_counter()
        ans = [solve_one(U, m) for U, m in insts]
        dt = time.perf_counter() - t0
        print(f"{name}: {len(insts)} inst, {dt * 1000:.0f} ms total, "
              f"{dt / len(insts) * 1000:.2f} ms/inst, answers {min(ans)}-{max(ans)}")


if __name__ == "__main__":
    main()

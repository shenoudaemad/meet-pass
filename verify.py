"""Checks meet-pass: feasibility on random lines, the exact solver against the
search on small instances, and the simple invariants.

    python3 verify.py
"""
from __future__ import annotations

import random
import sys

from model import Line, Node, Train, check, free_arrival, schedule, solve, solve_exact

failures = []


def line_of(loops, length_km=60.0, headway=3.0):
    n = len(loops)
    step = length_km / (n - 1)
    return Line("random", [Node(f"N{i}", i * step, loops[i]) for i in range(n)], headway)


def random_case(rng):
    n = rng.randint(4, 8)
    loops = [True] + [rng.random() < 0.55 for _ in range(n - 2)] + [True]
    line = line_of(loops, rng.uniform(30, 90), rng.choice([2.0, 3.0, 4.0]))
    trains = []
    for i in range(rng.randint(2, 6)):
        trains.append(Train(f"t{i}", rng.choice([1, -1]), rng.uniform(0, 60),
                            rng.uniform(60, 110), rng.choice([1.0, 1.0, 2.0])))
    return line, trains


# 1. One train never waits.
line = line_of([True, False, True, False, True])
one = [Train("solo", +1, 5.0)]
p = schedule(line, one, ["solo"])
ok = p.feasible and abs(p.total) < 1e-9
print(f"{'PASS' if ok else 'FAIL'}  a single train has zero delay (total {p.total:.3f})")
if not ok:
    failures.append("single train")

# 2. A plan that breaks the rules is rejected by the checker.
bad = schedule(line, one, ["solo"])
bad.legs[0].start -= 2.0
ok, why = check(line, one, bad)
print(f"{'PASS' if not ok else 'FAIL'}  the checker rejects a train leaving early ({why})")
if ok:
    failures.append("checker accepts an early departure")

# 3. Feasibility on many random lines.
rng = random.Random(11)
bad_cases = 0
for i in range(120):
    line_i, trains_i = random_case(rng)
    plan = solve(line_i, trains_i, tries=40, seed=i)
    if not plan.feasible:
        bad_cases += 1
        if bad_cases <= 3:
            print("   infeasible:", plan.reason, [t.id for t in trains_i])
print(f"{'PASS' if bad_cases == 0 else 'FAIL'}  every random case gives a feasible plan ({120 - bad_cases}/120)")
if bad_cases:
    failures.append("infeasible random cases")

# 4. The search matches the exact solver on small instances.
rng = random.Random(5)
worse = 0
for i in range(12):
    line_i, trains_i = random_case(rng)
    trains_i = trains_i[:4]
    exact = solve_exact(line_i, trains_i)
    found = solve(line_i, trains_i, tries=120, seed=i)
    if found.total > exact.total + 1e-6:
        worse += 1
print(f"{'PASS' if worse == 0 else 'FAIL'}  the search matches the exhaustive solver on 12 small cases")
if worse:
    failures.append("search worse than exact")

# 5. Determinism and the weighted total.
line_d = line_of([True, False, True, True, False, True])
trains_d = [Train("a", +1, 0.0), Train("b", -1, 8.0), Train("c", +1, 14.0, weight=2.0)]
p1 = solve(line_d, trains_d, tries=60, seed=3)
p2 = solve(line_d, trains_d, tries=60, seed=3)
ok = abs(p1.total - p2.total) < 1e-9
print(f"{'PASS' if ok else 'FAIL'}  the same seed gives the same plan ({p1.total:.3f} vs {p2.total:.3f})")
if not ok:
    failures.append("determinism")

manual = sum(t.weight * p1.delays[t.id] for t in trains_d)
ok = abs(manual - p1.total) < 1e-6
print(f"{'PASS' if ok else 'FAIL'}  the total is the weighted sum of delays ({manual:.3f})")
if not ok:
    failures.append("weighted total")

# 6. Delays are never negative against the free run.
neg = [tid for tid, d in p1.delays.items() if d < -1e-6]
print(f"{'PASS' if not neg else 'FAIL'}  no train arrives before its free run {neg}")
if neg:
    failures.append("negative delay")

# 7. Adding a train cannot make the plan better.
base = [Train("a", +1, 0.0), Train("b", -1, 8.0)]
extra = base + [Train("c", +1, 12.0)]
t0 = solve(line_d, base, tries=80, seed=1).total
t1 = solve(line_d, extra, tries=80, seed=1).total
ok = t1 >= t0 - 1e-6
print(f"{'PASS' if ok else 'FAIL'}  a third train does not reduce the total delay ({t0:.2f} -> {t1:.2f})")
if not ok:
    failures.append("monotonicity")

print()
if failures:
    print(f"{len(failures)} FAILED: {failures}")
    sys.exit(1)
print("all checks passed")

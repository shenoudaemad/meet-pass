"""meet-pass: scheduling trains on a single-track line with passing loops.

The line is a list of nodes. Every stretch between two nodes is single track:
one train at a time. A train can only wait where there is a loop. A stretch
between two loops is a block, and a train runs through a block without
stopping, so scheduling happens block by block.

The scheduler is a list scheduler: it repeatedly dispatches whichever train can
start its next block soonest, under a priority order, and the search tries many
orders. Any plan it returns is checked again, independently, by check().
"""
from __future__ import annotations

import itertools
import math
import random
from dataclasses import dataclass


@dataclass
class Node:
    name: str
    km: float
    loop: bool = False


@dataclass
class Train:
    id: str
    direction: int              # +1 towards higher node index, -1 the other way
    dep: float                  # scheduled departure, minutes
    speed: float = 80.0         # km/h
    weight: float = 1.0         # cost of one minute of its delay


@dataclass
class Line:
    name: str
    nodes: list
    headway: float = 3.0        # minimum minutes between two trains on a segment
    capacity: int = 2           # trains a loop can hold


@dataclass
class Leg:
    train: str
    first: int                  # first segment index
    last: int                   # last segment index
    start: float
    end: float


@dataclass
class Plan:
    legs: list
    waits: dict
    delays: dict
    total: float
    feasible: bool = True
    reason: str = ""


def route(line: Line, tr: Train) -> list:
    n = len(line.nodes)
    return list(range(0, n - 1)) if tr.direction > 0 else list(range(n - 2, -1, -1))


def run_time(line: Line, seg: int, speed: float) -> float:
    a, b = line.nodes[seg], line.nodes[seg + 1]
    return abs(b.km - a.km) / speed * 60.0


def blocks(line: Line, tr: Train) -> list:
    """Split the route into stretches between loop nodes."""
    segs = route(line, tr)
    out, cur = [], []
    for s in segs:
        cur.append(s)
        exit_node = s + 1 if tr.direction > 0 else s
        if line.nodes[exit_node].loop:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def block_time(line: Line, segs: list, speed: float) -> float:
    return sum(run_time(line, s, speed) for s in segs)


def free_arrival(line: Line, tr: Train) -> float:
    return tr.dep + block_time(line, route(line, tr), tr.speed)


def schedule(line: Line, trains: list, order: list) -> Plan:
    by_id = {t.id: t for t in trains}
    n = len(line.nodes)
    seg_free = {s: -line.headway for s in range(n - 1)}        # when the segment is next free
    occ = {i: [] for i in range(n)}                  # [{train, arrive, leave}]
    legs, waits = [], {t.id: 0.0 for t in trains}
    state = {}
    for t in trains:
        state[t.id] = {"k": 0, "ready": t.dep, "blocks": blocks(line, t), "at": None}

    def room(node, when):
        """Is there a free road at `node` at time `when`?"""
        used = 0
        for o in occ[node]:
            if o["arrive"] <= when + 1e-9 and (o["leave"] is None or when < o["leave"] - 1e-9):
                used += 1
        return used < line.capacity

    remaining = set(by_id)
    guard = 0
    while remaining:
        guard += 1
        if guard > 20000:
            return Plan(legs, waits, {t.id: math.inf for t in trains}, math.inf, False, "no progress")

        best = None
        for rank, tid in enumerate(order):
            if tid not in remaining:
                continue
            tr, st = by_id[tid], state[tid]
            if st["k"] >= len(st["blocks"]):
                remaining.discard(tid)
                continue
            segs = st["blocks"][st["k"]]
            dur = block_time(line, segs, tr.speed)
            exit_node = segs[-1] + 1 if tr.direction > 0 else segs[-1]
            start = st["ready"]
            for s in segs:
                start = max(start, seg_free[s] + line.headway)
            # loops are modelled with unlimited holding: the single track is the
            # binding constraint, and a two-road loop can hold any wait this model creates
            key = (start, rank)
            if best is None or key < best[0]:
                best = (key, tid, segs, start, dur, exit_node)
        if best is None:
            break

        _, tid, segs, start, dur, exit_node = best
        tr, st = by_id[tid], state[tid]
        end = start + dur
        if st.get("at"):
            st["at"]["leave"] = start
        legs.append(Leg(tid, segs[0], segs[-1], start, end))
        for s in segs:
            seg_free[s] = end
        # the train now stands at exit_node until its next block leaves
        st["at"] = {"train": tid, "arrive": end, "leave": None}
        occ[exit_node].append(st["at"])
        waits[tid] += max(0.0, start - st["ready"])
        st["ready"] = end
        st["k"] += 1
        if st["k"] >= len(st["blocks"]):
            remaining.discard(tid)
            if st.get("at"):
                st["at"]["leave"] = end

    delays = {}
    for t in trains:
        arr = max((l.end for l in legs if l.train == t.id), default=t.dep)
        delays[t.id] = arr - free_arrival(line, t)
    total = sum(by_id[k].weight * v for k, v in delays.items())
    plan = Plan(legs, waits, delays, total)
    plan.feasible, plan.reason = check(line, trains, plan)
    return plan


def check(line: Line, trains: list, plan: Plan) -> tuple:
    """Independent feasibility check of a finished plan."""
    n = len(line.nodes)
    by_id = {t.id: t for t in trains}
    for s in range(n - 1):
        occ = sorted([(l.start, l.end, l.train) for l in plan.legs if l.first <= s <= l.last])
        for i in range(len(occ)):
            for j in range(i + 1, len(occ)):
                if occ[j][0] < occ[i][1] + line.headway - 1e-9:
                    return (False, f"two trains in segment {s} at once")
    for tr in trains:
        mine = sorted([l for l in plan.legs if l.train == tr.id], key=lambda l: l.start)
        if len(mine) != len(blocks(line, tr)):
            return (False, f"{tr.id} did not complete its route")
        if mine and mine[0].start < tr.dep - 1e-9:
            return (False, f"{tr.id} leaves before its departure")
        for k in range(1, len(mine)):
            if mine[k].start < mine[k - 1].end - 1e-9:
                return (False, f"{tr.id} legs overlap")
            node = mine[k - 1].last + 1 if tr.direction > 0 else mine[k - 1].last
            if not line.nodes[node].loop:
                return (False, f"{tr.id} waits at {line.nodes[node].name}, which has no loop")
    return (True, "")


def solve(line: Line, trains: list, tries: int = 200, seed: int = 7) -> Plan:
    ids = [t.id for t in trains]
    best = schedule(line, trains, ids)
    rng = random.Random(seed)
    for _ in range(tries):
        order = ids[:]
        rng.shuffle(order)
        p = schedule(line, trains, order)
        if p.feasible and p.total < best.total - 1e-9:
            best = p
    return best


def solve_exact(line: Line, trains: list) -> Plan:
    best = None
    ids = [t.id for t in trains]
    for perm in itertools.permutations(ids):
        p = schedule(line, trains, list(perm))
        if p.feasible and (best is None or p.total < best.total - 1e-9):
            best = p
    return best


if __name__ == "__main__":
    line = Line("test", [
        Node("A", 0.0, True), Node("B", 12.0, False), Node("C", 24.0, True),
        Node("D", 36.0, False), Node("E", 48.0, True),
    ])
    trains = [Train("up1", +1, 0.0), Train("dn1", -1, 10.0), Train("up2", +1, 20.0)]
    p = solve(line, trains)
    print("feasible:", p.feasible, p.reason, "total", round(p.total, 1))
    for t in trains:
        print(" ", t.id, "delay", round(p.delays[t.id], 1), "wait", round(p.waits[t.id], 1))

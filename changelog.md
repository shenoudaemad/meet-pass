# changelog

## v1.0.0 — 2026-12-14

First release.

- Single-track scheduling model: a line of stations and loops, blocks between
  loops, one train per segment at a time, and waiting only where there is a loop.
- A list scheduler that dispatches the train that can start soonest under a
  priority order, a search over 400 orders, and an exhaustive solver for five
  trains or fewer.
- An independent feasibility checker: no two trains in a segment, no waiting at
  a station without a loop, no train leaving before its departure.
- A stringline chart (distance against time) that shows every run and every wait.
- `model.py` runs the same model from the command line; `verify.py` checks
  feasibility on 120 random lines, the search against the exhaustive solver, and
  the basic invariants.

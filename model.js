/* meet-pass: scheduling trains on a single-track line with passing loops.
 *
 * A line is a list of nodes. Every stretch between two nodes is single track:
 * one train at a time. A train may only wait where there is a loop. A stretch
 * between two loops is a block, and a train runs through a block without
 * stopping, so the scheduler works block by block.
 *
 * Same model as model.py. Loops are modelled with unlimited holding: the
 * single track is the binding constraint.
 */
(function (root) {
  'use strict';

  function route(line, tr) {
    var n = line.nodes.length, out = [], i;
    if (tr.direction > 0) { for (i = 0; i < n - 1; i++) out.push(i); }
    else { for (i = n - 2; i >= 0; i--) out.push(i); }
    return out;
  }

  function runTime(line, seg, speed) {
    var a = line.nodes[seg], b = line.nodes[seg + 1];
    return Math.abs(b.km - a.km) / speed * 60.0;
  }

  function blocks(line, tr) {
    var segs = route(line, tr), out = [], cur = [], i, s, exitNode;
    for (i = 0; i < segs.length; i++) {
      s = segs[i];
      cur.push(s);
      exitNode = tr.direction > 0 ? s + 1 : s;
      if (line.nodes[exitNode].loop) { out.push(cur); cur = []; }
    }
    if (cur.length) out.push(cur);
    return out;
  }

  function blockTime(line, segs, speed) {
    var t = 0, i;
    for (i = 0; i < segs.length; i++) t += runTime(line, segs[i], speed);
    return t;
  }

  function freeArrival(line, tr) {
    return tr.dep + blockTime(line, route(line, tr), tr.speed);
  }

  function schedule(line, trains, order) {
    var byId = {}, i, t, n = line.nodes.length;
    for (i = 0; i < trains.length; i++) byId[trains[i].id] = trains[i];
    var segFree = {}, legs = [], waits = {}, delays = {}, state = {};
    for (i = 0; i < n - 1; i++) segFree[i] = -line.headway;
    for (i = 0; i < trains.length; i++) {
      t = trains[i];
      waits[t.id] = 0;
      state[t.id] = { k: 0, ready: t.dep, blocks: blocks(line, t) };
    }

    var remaining = {};
    for (i = 0; i < trains.length; i++) remaining[trains[i].id] = true;
    var guard = 0, left = trains.length;

    while (left > 0) {
      guard++;
      if (guard > 20000) return { legs: legs, waits: waits, delays: delays, total: Infinity, feasible: false, reason: 'no progress' };

      var best = null;
      for (var rank = 0; rank < order.length; rank++) {
        var tid = order[rank];
        if (!remaining[tid]) continue;
        var tr = byId[tid], st = state[tid];
        if (st.k >= st.blocks.length) { remaining[tid] = false; left--; continue; }
        var segs = st.blocks[st.k], dur = blockTime(line, segs, tr.speed);
        var start = st.ready, s;
        for (i = 0; i < segs.length; i++) {
          s = segs[i];
          start = Math.max(start, segFree[s] + line.headway);
        }
        var key = [start, rank];
        if (best === null || key[0] < best.key[0] || (key[0] === best.key[0] && key[1] < best.key[1])) {
          best = { key: key, tid: tid, segs: segs, start: start, dur: dur };
        }
      }
      if (best === null) break;

      var t2 = byId[best.tid], st2 = state[best.tid];
      var end = best.start + best.dur;
      legs.push({ train: best.tid, first: best.segs[0], last: best.segs[best.segs.length - 1], start: best.start, end: end });
      for (i = 0; i < best.segs.length; i++) segFree[best.segs[i]] = end;
      waits[best.tid] += Math.max(0, best.start - st2.ready);
      st2.ready = end;
      st2.k++;
      if (st2.k >= st2.blocks.length) { remaining[best.tid] = false; left--; }
    }

    var total = 0;
    for (i = 0; i < trains.length; i++) {
      t = trains[i];
      var arr = t.dep, j;
      for (j = 0; j < legs.length; j++) if (legs[j].train === t.id && legs[j].end > arr) arr = legs[j].end;
      delays[t.id] = arr - freeArrival(line, t);
      total += t.weight * delays[t.id];
    }
    var plan = { legs: legs, waits: waits, delays: delays, total: total, feasible: true, reason: '' };
    var res = check(line, trains, plan);
    plan.feasible = res.ok;
    plan.reason = res.reason;
    return plan;
  }

  function check(line, trains, plan) {
    var n = line.nodes.length, i, j, s, k;
    for (s = 0; s < n - 1; s++) {
      var occ = [];
      for (i = 0; i < plan.legs.length; i++) {
        var l = plan.legs[i];
        if (l.first <= s && s <= l.last) occ.push(l);
      }
      occ.sort(function (a, b) { return a.start - b.start; });
      for (i = 0; i < occ.length; i++) {
        for (j = i + 1; j < occ.length; j++) {
          if (occ[j].start < occ[i].end + line.headway - 1e-9) {
            return { ok: false, reason: 'two trains in segment ' + s + ' at once' };
          }
        }
      }
    }
    for (i = 0; i < trains.length; i++) {
      var tr = trains[i], mine = [];
      for (j = 0; j < plan.legs.length; j++) if (plan.legs[j].train === tr.id) mine.push(plan.legs[j]);
      mine.sort(function (a, b) { return a.start - b.start; });
      if (mine.length !== blocks(line, tr).length) return { ok: false, reason: tr.id + ' did not complete its route' };
      if (mine.length && mine[0].start < tr.dep - 1e-9) return { ok: false, reason: tr.id + ' leaves before its departure' };
      for (k = 1; k < mine.length; k++) {
        if (mine[k].start < mine[k - 1].end - 1e-9) return { ok: false, reason: tr.id + ' legs overlap' };
        var node = tr.direction > 0 ? mine[k - 1].last + 1 : mine[k - 1].last;
        if (!line.nodes[node].loop) return { ok: false, reason: tr.id + ' waits at ' + line.nodes[node].name + ', which has no loop' };
      }
    }
    return { ok: true, reason: '' };
  }

  // deterministic shuffle so the same seed gives the same plan
  function shuffle(arr, seed) {
    var out = arr.slice(), x = seed, i, j, tmp;
    for (i = out.length - 1; i > 0; i--) {
      x = (x * 1103515245 + 12345) & 0x7fffffff;
      j = x % (i + 1);
      tmp = out[i]; out[i] = out[j]; out[j] = tmp;
    }
    return out;
  }

  function solve(line, trains, tries, seed) {
    tries = tries === undefined ? 200 : tries;
    seed = seed === undefined ? 7 : seed;
    var ids = trains.map(function (t) { return t.id; });
    var best = schedule(line, trains, ids), i, p;
    for (i = 0; i < tries; i++) {
      p = schedule(line, trains, shuffle(ids, seed + i * 7919));
      if (p.feasible && p.total < best.total - 1e-9) best = p;
    }
    return best;
  }

  function permutations(arr) {
    if (arr.length <= 1) return [arr.slice()];
    var out = [], i, rest, sub;
    for (i = 0; i < arr.length; i++) {
      rest = arr.slice(0, i).concat(arr.slice(i + 1));
      sub = permutations(rest);
      for (var k = 0; k < sub.length; k++) out.push([arr[i]].concat(sub[k]));
    }
    return out;
  }

  function solveExact(line, trains) {
    var ids = trains.map(function (t) { return t.id; });
    var perms = permutations(ids), best = null, i, p;
    for (i = 0; i < perms.length; i++) {
      p = schedule(line, trains, perms[i]);
      if (p.feasible && (best === null || p.total < best.total - 1e-9)) best = p;
    }
    return best;
  }

  var api = {
    route: route, runTime: runTime, blocks: blocks, blockTime: blockTime,
    freeArrival: freeArrival, schedule: schedule, check: check,
    solve: solve, solveExact: solveExact
  };
  if (typeof module !== 'undefined' && module.exports) { module.exports = api; }
  root.MeetPass = api;
})(typeof window !== 'undefined' ? window : globalThis);

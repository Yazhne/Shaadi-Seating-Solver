"""Pure-Python seating solver (no Django). Plain dicts in, plain dicts out -> Lambda-ready."""
import random

def seats(g): return 2 if g['needs_wheelchair'] else 1
def elder(g): return g['is_grandparent'] or g['age_group'] == 'senior'

def _ok(t, m, sep):  # HARD rules
    if sum(seats(g) for g in m) > t['capacity']: return False
    if not t['wheelchair_friendly'] and any(g['needs_wheelchair'] for g in m): return False
    ids = {g['id'] for g in m}
    return not any(a in ids and b in ids for a, b in sep)

def _score(plan, G, T, tog):  # SOFT rules
    s = 0; by = {}
    for gid, tid in plan.items():
        g = G[gid]; z = T[tid]['zone']; by.setdefault(tid, []).append(g)
        if z == 'draughty' and g['is_grandparent']: s -= 10
        if z == 'warm': s += 3 if elder(g) else (0 if g['is_late'] else 1)
    for m in by.values():
        for i, a in enumerate(m):
            for b in m[i + 1:]:
                if a['party_id'] == b['party_id']: s += 2
    return s + 5 * sum(1 for a, b in tog if a in plan and b in plan and plan[a] == plan[b])

def solve(guests, tables, constraints, locked=None, iters=2500, seed=1):
    rnd = random.Random(seed)
    G = {g['id']: g for g in guests}; T = {t['id']: t for t in tables}
    sep = [(c['a'], c['b']) for c in constraints if c['type'] == 'separate']
    tog = [(c['a'], c['b']) for c in constraints if c['type'] == 'together']
    tset = set(tog) | {(b, a) for a, b in tog}
    plan = {g: t for g, t in (locked or {}).items() if g in G and t in T}
    lock = set(plan); at = {t: [] for t in T}
    for g, t in plan.items(): at[t].append(G[g])
    pk = {}
    for g in guests:
        k = pk.setdefault(g['party_id'], [1, g['is_late'], g['rsvp']])
        if elder(g): k[0] = 0
    todo = sorted((g for g in guests if g['id'] not in plan),
                  key=lambda g: (*pk[g['party_id']], g['party_id'], -g['needs_wheelchair']))
    unseated = []
    for g in todo:  # 1) greedy: elders/early parties first, best table by quick score
        best, bs = None, -1e9
        for tid, t in T.items():
            if not _ok(t, at[tid] + [g], sep): continue
            sc = 0.05 * sum(seats(o) for o in at[tid]) - (0.5 if t['wheelchair_friendly'] and not g['needs_wheelchair'] else 0)
            if t['zone'] == 'draughty' and g['is_grandparent']: sc -= 10
            if t['zone'] == 'warm': sc += 3 if elder(g) else (0 if g['is_late'] else 1)
            sc += 2 * sum(o['party_id'] == g['party_id'] for o in at[tid]) + 5 * sum((o['id'], g['id']) in tset for o in at[tid])
            if sc > bs: best, bs = tid, sc
        if best is None: unseated.append(g['id'])
        else: plan[g['id']] = best; at[best].append(g)
    cur = _score(plan, G, T, tog)
    free = [g for g in plan if g not in lock]
    for _ in range(iters if len(free) > 1 else 0):  # 2) local search: swap pairs if score improves
        a, b = rnd.sample(free, 2); ta, tb = plan[a], plan[b]
        if ta == tb: continue
        ma = [g for g in at[ta] if g['id'] != a] + [G[b]]
        mb = [g for g in at[tb] if g['id'] != b] + [G[a]]
        if not (_ok(T[ta], ma, sep) and _ok(T[tb], mb, sep)): continue
        plan[a], plan[b] = tb, ta
        s = _score(plan, G, T, tog)
        if s > cur: cur = s; at[ta], at[tb] = ma, mb
        else: plan[a], plan[b] = ta, tb
    w = [f"Could not seat {G[i]['name']}" for i in unseated]
    w += [f"{G[g]['name']} (grandparent) is on a draughty table" for g, t in plan.items() if G[g]['is_grandparent'] and T[t]['zone'] == 'draughty']
    return {'assignments': plan, 'warnings': w, 'unseated': unseated}

def resolve(guests, tables, constraints, existing, pinned=None):
    """Late RSVP: keep every existing seat, place only newcomers; reshuffle only if stuck."""
    r = solve(guests, tables, constraints, existing, iters=0)
    if r['unseated']:
        r = solve(guests, tables, constraints, pinned or {})
        r['warnings'].append('Late party needed a reshuffle of existing guests')
    return r

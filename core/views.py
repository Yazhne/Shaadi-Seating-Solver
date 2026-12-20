import json
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from .models import Table, Party, Guest, Constraint, Assignment
from solver.engine import solve, resolve

def booking(r): return render(r, 'booking.html')
def admin_page(r): return render(r, 'admin.html')
def view3d(r): return render(r, 'view3d.html')
def body(r): return json.loads(r.body or '{}')
def gdict(g): return dict(id=g.id, party_id=g.party_id, name=g.name, age_group=g.age_group, is_grandparent=g.is_grandparent, needs_wheelchair=g.needs_wheelchair, is_late=g.party.is_late, rsvp=g.party.rsvp_time.timestamp())
def tdict(t): return dict(id=t.id, name=t.name, capacity=t.capacity, zone=t.zone, wheelchair_friendly=t.wheelchair_friendly, x=t.x, y=t.y)

@csrf_exempt
def rsvp(r):
    d = body(r)
    p = Party.objects.create(name=d['name'], size=len(d['guests']), is_late=bool(d.get('is_late')))
    for g in d['guests']:
        gu = Guest.objects.create(party=p, name=g['name'], age_group=g.get('age_group', 'adult'), is_grandparent=bool(g.get('is_grandparent')), needs_wheelchair=bool(g.get('needs_wheelchair')))
        if g.get('avoid'):
            o = Guest.objects.filter(name__icontains=g['avoid']).exclude(party=p).first()
            if o: Constraint.objects.create(guest_a=gu, guest_b=o, type='separate')
    # Seat the family right away so the booking page can show their table.
    # Once anyone is seated we only add the newcomers ('late' mode), so nobody who already
    # has a table number is moved. The very first run seats everyone from scratch.
    try:
        run_solver('late' if Assignment.objects.exists() else 'full')
    except Exception:
        pass  # never lose an RSVP because seating failed; the admin can still run the solver
    return JsonResponse({'party_id': p.id})

def party(r, pid):
    a = Assignment.objects.filter(guest__party_id=pid).select_related('guest', 'table')
    fam = Party.objects.filter(id=pid).values_list('name', flat=True).first() or ''
    return JsonResponse({'family': fam, 'seats': [{'guest': x.guest.name, 'guest_id': x.guest_id, 'table': x.table.name, 'table_id': x.table_id} for x in a]})

@csrf_exempt
def tables(r):
    if r.method == 'POST':
        d = body(r)
        Table.objects.create(name=d['name'], capacity=int(d.get('capacity', 10)), zone=d.get('zone', 'neutral'), wheelchair_friendly=bool(d.get('wheelchair_friendly')), x=int(d.get('x', 0)), y=int(d.get('y', 0)))
    return JsonResponse({'tables': [tdict(t) for t in Table.objects.all()]})

@csrf_exempt
def constraints(r):
    err = None
    if r.method == 'POST':
        d = body(r)
        a = Guest.objects.filter(name__icontains=d['a']).first(); b = Guest.objects.filter(name__icontains=d['b']).first()
        if a and b: Constraint.objects.create(guest_a=a, guest_b=b, type=d.get('type', 'separate'))
        else: err = 'Guest not found'
    return JsonResponse({'error': err, 'constraints': [{'a': c.guest_a.name, 'b': c.guest_b.name, 'type': c.type} for c in Constraint.objects.select_related('guest_a', 'guest_b')]})

def state(warn=None, moves=None):
    asg = {a.guest_id: a for a in Assignment.objects.all()}
    tabs = [dict(tdict(t), guests=[], used=0) for t in Table.objects.all()]
    idx = {t['id']: t for t in tabs}; un = []
    for g in Guest.objects.select_related('party'):
        a = asg.get(g.id)
        d = dict(id=g.id, name=g.name, wheelchair=g.needs_wheelchair, grandparent=g.is_grandparent, late=g.party.is_late, locked=bool(a and a.locked))
        if a:
            t = idx[a.table_id]; t['guests'].append(d); t['used'] += 2 if g.needs_wheelchair else 1
        else: un.append(d)
    return JsonResponse({'tables': tabs, 'unseated': un, 'warnings': warn or [], 'moves': moves,
        'stats': {'guests': Guest.objects.count(), 'late': Guest.objects.filter(party__is_late=True).count(), 'unseated': len(un), 'wheelchair': Guest.objects.filter(needs_wheelchair=True).count()}})

def assignments(r): return state()

def run_solver(mode):
    """Run the solver and save the result. Returns (solver result, number of guests that moved)."""
    gs = [gdict(g) for g in Guest.objects.select_related('party')]; ts = [tdict(t) for t in Table.objects.all()]
    cs = [dict(a=c.guest_a_id, b=c.guest_b_id, type=c.type) for c in Constraint.objects.all()]
    old = {a.guest_id: a.table_id for a in Assignment.objects.all()}
    pinned = {a.guest_id: a.table_id for a in Assignment.objects.filter(locked=True)}
    res = resolve(gs, ts, cs, old, pinned) if mode == 'late' else solve(gs, ts, cs, pinned)
    plan = res['assignments']
    Assignment.objects.filter(locked=False).delete()
    Assignment.objects.bulk_create([Assignment(guest_id=g, table_id=t) for g, t in plan.items() if g not in pinned])
    moves = sum(1 for g, t in plan.items() if g in old and old[g] != t)
    return res, moves

@csrf_exempt
def solve_view(r):
    res, moves = run_solver(body(r).get('mode', 'full'))
    return state(res['warnings'], moves)

@csrf_exempt
def swap(r):
    d = body(r)
    Assignment.objects.update_or_create(guest_id=d['guest_id'], defaults=dict(table_id=d['table_id'], locked=bool(d.get('locked', True))))
    t = Table.objects.get(id=d['table_id'])
    used = sum(2 if a.guest.needs_wheelchair else 1 for a in t.assignment_set.select_related('guest'))
    return state([f'{t.name} is over capacity'] if used > t.capacity else [])
import random
from django.core.management.base import BaseCommand
from core.models import Table, Party, Guest, Constraint, Assignment

class Command(BaseCommand):
    help = 'Seed 40 tables and ~400 guests'
    def handle(self, *a, **k):
        for M in (Assignment, Constraint, Guest, Party, Table): M.objects.all().delete()
        R = random.Random(7)
        for i in range(40):
            Table.objects.create(name=f'T{i+1}', capacity=12, zone='warm' if i < 10 else 'draughty' if i >= 30 else 'neutral',
                                 wheelchair_friendly=i % 4 == 0, x=i % 8, y=i // 8)
        names = ['Arun', 'Priya', 'Karthik', 'Divya', 'Suresh', 'Meena', 'Ravi', 'Lakshmi', 'Vijay', 'Anita']
        n = 0
        while n < 396:
            k = R.choice([2, 3, 4, 5, 6]); p = Party.objects.create(name=f'{R.choice(names)} Family', size=k)
            for j in range(k):
                gp = j == 0 and R.random() < .25
                Guest.objects.create(party=p, name=f'{R.choice(names)} {n+1}', age_group='senior' if gp else R.choice(['adult', 'adult', 'child']),
                                     is_grandparent=gp, needs_wheelchair=R.random() < .03)
                n += 1
        a = Guest.objects.create(party=Party.objects.create(name='Raj Family'), name='Uncle Raj', age_group='senior')
        b = Guest.objects.create(party=Party.objects.create(name='Mani Family'), name='Uncle Mani', age_group='senior')
        Constraint.objects.create(guest_a=a, guest_b=b, type='separate')
        self.stdout.write(f'Seeded {Guest.objects.count()} guests, {Table.objects.count()} tables')

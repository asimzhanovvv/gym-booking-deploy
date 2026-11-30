"""python manage.py rebuild_flames  ·  Bakhyt (week 13): count all flames again from visits and classes."""
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from booking import gamification


class Command(BaseCommand):
    help = "Recalculate flames of every member from the history"

    def handle(self, *args, **opts):
        users = User.objects.filter(profile__role="member")
        for u in users:
            gamification.rebuild(u)
        self.stdout.write(f"flames rebuilt for {users.count()} members")

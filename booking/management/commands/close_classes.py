"""python manage.py close_classes  ·  Ruslan (week 13)
On the server it runs every 15 minutes (cron): ended classes get attended / no-show from the pass scans."""
from django.core.management.base import BaseCommand

from booking.services import close_finished_classes


class Command(BaseCommand):
    help = "Mark attended / no-show for ended classes from the pass scans"

    def handle(self, *args, **opts):
        r = close_finished_classes()
        self.stdout.write(f"attended: {r['attended']}, no-show: {r['no-show']}")

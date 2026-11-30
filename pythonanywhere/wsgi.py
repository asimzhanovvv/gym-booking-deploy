# Template for the WSGI file of the Web tab (/var/www/YOURNAME_pythonanywhere_com_wsgi.py).
# Open that file in the Web tab, delete everything in it, paste this, replace YOURNAME, Save, Reload.
import os
import sys

path = "/home/YOURNAME/gym-booking-deploy"          # folder with manage.py
if path not in sys.path:
    sys.path.insert(0, path)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "gym.settings")   # settings read .env from this folder

from django.core.wsgi import get_wsgi_application  # noqa: E402
application = get_wsgi_application()

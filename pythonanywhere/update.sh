#!/usr/bin/env bash
# Update the site after a new push to GitHub. Run in a PythonAnywhere Bash console:
#   bash ~/gym-booking-deploy/pythonanywhere/update.sh
set -e
APP="$HOME/gym-booking-deploy"
VENV="$HOME/.virtualenvs/gym"
cd "$APP"
git pull --ff-only
"$VENV/bin/pip" install -q -r requirements.txt
"$VENV/bin/python" manage.py migrate --noinput
"$VENV/bin/python" manage.py collectstatic --noinput
"$VENV/bin/python" manage.py check --deploy --fail-level ERROR || true
# reload the web app = touch its WSGI file
touch /var/www/"$(whoami)"_pythonanywhere_com_wsgi.py
echo "updated to: $(git log -1 --oneline)"

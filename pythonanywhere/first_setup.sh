#!/usr/bin/env bash
# First install on PythonAnywhere (after the repo is cloned to ~/gym-booking-deploy). Bash console:
#   bash ~/gym-booking-deploy/pythonanywhere/first_setup.sh
set -e
APP="$HOME/gym-booking-deploy"
VENV="$HOME/.virtualenvs/gym"
cd "$APP"
# Django 6 needs Python 3.12+. The Web tab must use the SAME Python version.
if [ ! -d "$VENV" ]; then
  PY=$(command -v python3.13 || command -v python3.12 || true)
  [ -n "$PY" ] || { echo "Python 3.12 or 3.13 not found: Account -> System image -> choose the newest"; exit 1; }
  "$PY" -m venv "$VENV"
fi
"$VENV/bin/pip" install -q --upgrade pip
"$VENV/bin/pip" install -q -r requirements.txt
if [ ! -f .env ]; then
  cp .env.example .env
  KEY=$("$VENV/bin/python" -c "import secrets; print(secrets.token_urlsafe(50))")
  sed -i "s|DJANGO_SECRET_KEY=change-me|DJANGO_SECRET_KEY=$KEY|; s|YOURNAME|$(whoami)|g" .env
  chmod 600 .env
  echo ">>> .env created. Put the OpenRouter key into it:  nano $APP/.env"
fi
"$VENV/bin/python" manage.py migrate --noinput
"$VENV/bin/python" manage.py collectstatic --noinput
if [ ! -f .seeded ]; then "$VENV/bin/python" manage.py seed && touch .seeded; fi
echo ">>> Done. Now the Web tab: see DEPLOY_PYTHONANYWHERE.md, step 4."

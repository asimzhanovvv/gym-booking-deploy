#!/usr/bin/env bash
# Render build step: install, collect static, create the database with demo data
set -o errexit
pip install -r requirements.txt
python manage.py collectstatic --noinput
python manage.py migrate
python manage.py seed
python manage.py rebuild_flames

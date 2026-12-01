@echo off
cd /d "%~dp0"
set PY=python
where python >nul 2>nul || set PY=py
%PY% --version || (echo Python not found. Install it from python.org and tick "Add to PATH". & pause & exit /b)
%PY% -m pip install -q "django>=5.2" "segno>=1.6"
if not exist db.sqlite3 (
  %PY% manage.py migrate
  %PY% manage.py seed
) else (
  %PY% manage.py migrate
)
start "" http://127.0.0.1:8000
%PY% manage.py runserver
pause

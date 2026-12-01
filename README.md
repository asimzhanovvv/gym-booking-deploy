# Gym Booking System · QUAT gym · Team 10 (BIS, KBTU)

Gym membership with entry by QR code (turnstile tablet), group classes with a waiting list and ratings, personal training with an AI trainer, flames (gamification), statistics.
Python, Django, SQLite. Installs on a phone as an app (PWA). Languages: EN, RU, KZ, 中文.

## Start (Windows)
Double click **run.bat**. It installs Django and segno (QR codes), creates the database with test data and opens http://127.0.0.1:8000
AI trainer: put `OPENROUTER_API_KEY=...` into a file `.env` next to manage.py (never commit it). Without it the app works, the AI button gives another variant.

Other systems: `pip install -r requirements.txt`, `python manage.py migrate`, `python manage.py seed`, `python manage.py runserver`.

- `run_tests.bat`: 90 automated tests
- `reset_data.bat`: restore the test data (with 5 weeks of visit history)
- Logins and demo: [LOGINS.md](LOGINS.md)
- Server (Oracle Cloud): [docs/bakhyt_week13_deploy_oracle.md](docs/bakhyt_week13_deploy_oracle.md)

## What works
| Function | Where |
|---|---|
| Register with body data, log in, password hashing, 5 wrong passwords = 5 minute lock | /register/, /login/ |
| Buy membership: Kaspi / card (demo) or cash at the front desk; cancel reservation, refund within 3 days | /plans/, /checkout/, /profile/?tab=membership |
| Member app: Home, Training, Pass (QR, works offline), Flames, Profile; phone: Liquid Glass tab bar, computer: tabs in the header; dark / light theme | /home/, /, /pass/, /flames/, /profile/ |
| Gym entry by signed QR: turnstile tablet (green / red), camera scanner at the front desk; one counted visit per day; the scan also marks class attendance | /gate/, /desk/ |
| Classes managed by the manager: weekly classes, co-trainers, change trainer, cancel, replace a blocked trainer | /classes/ |
| Personal training: program by days per week, workout of the day, AI trainer (OpenRouter, DeepSeek) with 3 redos a day, exercise library with photos and favorites | /workouts/ |
| Live class ring with motivating lines, class ratings, trainer statistics, month report with advice | /my/, /profile/ (trainer), /report/month/ |
| Group classes: book, cancel (2 hour rule), no overbooking, waiting list with automatic booking + notification | /, /my/, /notifications/ |
| Flames: +1 gym day, +1 class, +2 weekly goal; weekly streak; levels; monthly rating men / women | /flames/ |
| Statistics: activity calendar, month numbers, 12 week chart, weight history | /profile/ |
| Roles: member, trainer, front desk, manager / admin (403 for a wrong role) | every page |
| Staff accounts with temporary password | /staff/ |
| Reports: dashboard, fill and show rate, no-shows, revenue, season winners | /report/ |
| Admin panel: CRUD for every table | /admin/ |
| 4 languages with search in every language | switch in the header |

## Team
| Member | Role | Week 14 |
|---|---|---|
| Radmir Assimzhanov | Application & Development | OpenRouter AI trainer, light theme, language fix, navigation for computer / phone, trainer "My classes" |
| Bakhyt Assan | Architecture & Security | signed QR pass, camera scanner, turnstile tablet |
| Ruslan Myrzabayev | Data & Database | class management: trainers, co-trainers, cancel, replace |
| Askhat Aushet | Systems Analysis & Requirements | Training tab, workout of the day, program, exercise library, requirements FR-28..35 |
| Nizhat Yussupzhanov | Testing, Analytics & Integration | live class ring, class ratings, trainer statistics, month report, test report |

Details: [WHO_DID_WHAT.md](WHO_DID_WHAT.md) · Week 14 report: [docs/WEEK14_TEAM_REPORT.md](docs/WEEK14_TEAM_REPORT.md) · Week 13 report and speaking notes: [docs/WEEK13_TEAM_REPORT.md](docs/WEEK13_TEAM_REPORT.md) · Week 12: [docs/WEEK12_TEAM_REPORT.md](docs/WEEK12_TEAM_REPORT.md)

Payments are a demo, no real money is charged.
Exercise photos: free-exercise-db (public domain). QR reader for iPhone: jsQR (Apache 2.0).

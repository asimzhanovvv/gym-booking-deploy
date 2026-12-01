# Gym Booking System · QUAT gym · Team 10 (BIS, KBTU)

Gym membership with entry by QR code (turnstile tablet), group classes with a waiting list and ratings, personal training with an AI trainer, flames (gamification), statistics.
Python, Django, SQLite. Installs on a phone as an app (PWA). Languages: EN, RU, KZ, 中文.

## Start (Windows)
Double click **run.bat**. It installs Django and segno (QR codes), creates the database with test data and opens http://127.0.0.1:8000
AI trainer: copy `.env.example` to `.env` next to manage.py and put the key in `OPENROUTER_API_KEY=` (never commit `.env`). Without it the app works, the AI button gives another variant.

Other systems: `pip install -r requirements.txt`, `python manage.py migrate`, `python manage.py seed`, `python manage.py runserver`.

- `run_tests.bat`: 92 automated tests
- `reset_data.bat`: restore the test data (with 5 weeks of visit history)
- Logins and demo: [LOGINS.md](LOGINS.md)
- Live server: https://quatgym.pythonanywhere.com (PythonAnywhere, deploy copy of the code). Older plan for our own server: [docs/bakhyt_week13_deploy_oracle.md](docs/bakhyt_week13_deploy_oracle.md)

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
Lecture: Monday 16:00-19:00 · Team 10 · Project: Gym Booking System (QUAT gym) · Live: https://quatgym.pythonanywhere.com

| Student ID | GitHub | Role | My contribution |
|---|---|---|---|
| 24B031653 | [asimzhanovvv](https://github.com/asimzhanovvv) | Application & Development | whole frontend (pages, design, PWA), payments, waiting list, AI trainer (OpenRouter) with wish check, theme / language, trainer "My classes", deploy |
| 24B031652 | [Assan-Bakhyt](https://github.com/Assan-Bakhyt) | Architecture & Security | roles and 403, login attempt limit, gamification, server settings, dynamic QR pass, camera scanner, turnstile tablet |
| 24B031910 | [Rusikkooo](https://github.com/Rusikkooo) | Data & Database | membership + payment transaction, one visit per day, staff accounts, attendance by scan, classes and trainers management, ER diagram |
| 24B031660 | [AushetAskhat](https://github.com/AushetAskhat) | Systems Analysis & Requirements | requirements FR-01..35, use-case diagram, KZ / ZH languages, AI research table, prompts, Training tab and exercise library |
| 24B030323 | [Nizhatt](https://github.com/Nizhatt) | Testing, Analytics & Integration | tests and test reports, statistics and dashboard, live class ring, class ratings, trainer statistics, month report |

**Our GitHub history.** In the first weeks most members had problems with GitHub (Git not set up, no access to the repository yet), so they sent their parts as zip archives in our Telegram chat and Radmir uploaded everything. That is why all week 12 commits (16.11) are from asimzhanovvv. From week 13 every member commits his own part from his own account. AI use: [AI_USAGE.md](AI_USAGE.md).

## Project documents
Aim, objectives, competitors, SWOT: [docs/project_overview.md](docs/project_overview.md) · Use-case diagram: [docs/use_case_diagram.svg](docs/use_case_diagram.svg) · ER diagram: [docs/er_diagram.svg](docs/er_diagram.svg) · Architecture: [docs/architecture.svg](docs/architecture.svg) · Requirements: [docs/askhat_requirements.md](docs/askhat_requirements.md)

## Demo components
| Component | Status |
|---|---|
| 5+ functions: login with lock, membership purchase, dynamic QR entry, group classes with waiting list and ratings, personal training with AI, class management, statistics and reports | Works |
| Multi-language: EN / RU / KZ / 中文 | Works |
| Search: classes, trainers, plans in any language; exercise library search and filters | Works |
| Admin panel: CRUD for every table, staff accounts, roles (403) | Works |

Details: [WHO_DID_WHAT.md](WHO_DID_WHAT.md) · Week 14 report: [docs/WEEK14_TEAM_REPORT.md](docs/WEEK14_TEAM_REPORT.md) · Week 13 report and speaking notes: [docs/WEEK13_TEAM_REPORT.md](docs/WEEK13_TEAM_REPORT.md) · Week 12: [docs/WEEK12_TEAM_REPORT.md](docs/WEEK12_TEAM_REPORT.md)

Payments are a demo, no real money is charged.
Exercise photos: free-exercise-db (public domain). QR reader for iPhone: jsQR (Apache 2.0).

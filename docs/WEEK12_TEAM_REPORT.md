# Week 12 · Team 10 · Gym Booking System (QUAT gym)
Weekly status check, 16.11.2026. In this week the code of the whole team was uploaded by Radmir (see README: GitHub history).

## What each member did
| Member | Role | Done in week 12 | Evidence |
|---|---|---|---|
| Radmir | Application & Development | new design on every page, Plans and Checkout (Kaspi / card / cash, demo), pages connected to the backend, booking transaction from week 11 | `booking/templates/booking/`, `booking/static/booking/app.css`, `checkout_view` in `views.py` |
| Bakhyt | Architecture & Security | roles member / trainer / front desk / admin, `role_required` (wrong role gets 403), trainer marks only his own classes, access matrix | [bakhyt_week12_endpoints_roles.md](bakhyt_week12_endpoints_roles.md) |
| Ruslan | Data & Database | `buy_membership()` (membership + payment in one transaction), one visit per day, every action on the site -> rows in the database | [ruslan_week12_database_actions.md](ruslan_week12_database_actions.md) |
| Askhat | Systems Analysis & Requirements | use-case diagram, requirements FR-12..FR-17, 5 manual test cases, Russian texts of every page | [askhat_week12_usecases_tests_languages.md](askhat_week12_usecases_tests_languages.md) |
| Nizhat | Testing, Analytics & Integration | reports: no-shows, fill rate, revenue by plan and method, checked by hand; 28 automated tests | [nizhat_week12_test_report.md](nizhat_week12_test_report.md) |

## Known limits of week 12
- Payments are a demo: no money is taken. Cash is confirmed at the front desk.
- Database: SQLite (one file), enough for one gym.
- Languages: English and Russian (Kazakh and Chinese are planned).

## Plan for week 13
| Member | Plan week 13 |
|---|---|
| Radmir | mobile PWA version, statistics dashboard |
| Bakhyt | deploy with a public link, login attempts limit |
| Ruslan | membership and visit history queries, test records |
| Askhat | competitor analysis, acceptance criteria, Kazakh language |
| Nizhat | 10 new tests, test on a phone, defect log |

# Week 14 · Team 10 · Gym Booking System (QUAT gym)
Weekly status check, 30.11.2026. Live site: https://quatgym.pythonanywhere.com

## What each member did
| Member | Done in week 14 | Evidence |
|---|---|---|
| Radmir | AI trainer through OpenRouter (DeepSeek): rebuilds the workout of the day as checked JSON, 3 redos a day with a wish, the wish is checked by code; light / dark / system theme; language kept after log out; computer header and phone tab bar; trainer "My classes" by the scan; fast tabs; deploy on PythonAnywhere | [radmir_week14_openrouter_ai.md](radmir_week14_openrouter_ai.md), [radmir_week14_theme_language_nav.md](radmir_week14_theme_language_nav.md), [radmir_week14_trainer_classes.md](radmir_week14_trainer_classes.md) |
| Bakhyt | QR pass (signed, then dynamic: a new code every 30 s, one entry per code), camera scanner at the front desk, turnstile tablet (green / red), scan log | [bakhyt_week14_qr_turnstile.md](bakhyt_week14_qr_turnstile.md), [architecture.svg](architecture.svg) |
| Ruslan | classes managed by the manager: once or every week, main trainer and co-trainers, busy trainer and hall checks, change / replace a trainer, cancel with a reason; ER diagram | [ruslan_week14_class_management.md](ruslan_week14_class_management.md), [er_diagram.svg](er_diagram.svg) |
| Askhat | Training tab (group classes first, personal training), program by days with split advice, workout of the day, rating after a workout, exercise library with photos and favorites; requirements FR-28..FR-35; project overview and use-case diagram | [askhat_week14_training_library.md](askhat_week14_training_library.md), [askhat_requirements.md](askhat_requirements.md), [project_overview.md](project_overview.md), [use_case_diagram.svg](use_case_diagram.svg) |
| Nizhat | live class ring with time left and 100 motivating lines, end-of-class notice and 1-5 star class rating, trainer statistics with weekly trend and advice, monthly report; test report | [nizhat_week14_live_class_ratings.md](nizhat_week14_live_class_ratings.md), [nizhat_week14_test_report.md](nizhat_week14_test_report.md) |

Tests: 92 automated tests, all pass (`run_tests.bat`).

## Known limits of week 14
- The turnstile tablet shows green / red; a real turnstile relay is not connected yet.
- Exercise photos come from the open database free-exercise-db (public domain).
- The AI trainer gives no medical advice; with pain it removes risky exercises and suggests asking a trainer.

## Plan for week 15
| Member | Plan week 15 |
|---|---|
| All | fix the points from the end-term feedback, final demo |
| Radmir | OpenRouter key on the server, live AI test |
| Bakhyt | research a relay for a real turnstile |
| Ruslan | database backup and restore |
| Askhat | final slides with the 7 required items, user guide |
| Nizhat | load test of many scans, final test report |

# Who did what · gym_django · Weeks 12-14

Standard Django layout: `gym/` = project settings, `booking/` = our app. Search the function name in the file.

## Radmir · Application & Development (frontend + connection to backend + payment pages)
| File | What |
|---|---|
| `booking/static/booking/app.css` | whole design: dark + red, poster type, phone layout with bottom tab bar |
| `booking/templates/booking/*.html` | every page: home, login, register (with body data and plan choice), plans, checkout (Kaspi / card / cash), my pass with barcode, profile, my bookings, trainers, workouts, attendance, front desk, reports, 403 |
| `booking/templatetags/gym_tags.py` | `barcode`: draws the member code as an ITF barcode (SVG) |
| `booking/views.py` | views that connect the pages to the services: `schedule`, `register_view`, `login_view`, `checkout_view`, `pass_view`, `profile_view`, `book_view`, `cancel_view` |
| `booking/services.py` | `register_member()`, `book_class()` (transaction, from week 11) |

## Bakhyt · Architecture & Security (roles and access)
| File | What |
|---|---|
| `booking/models.py` | `MemberProfile.role` (member / trainer / reception / admin), `Trainer.user` |
| `booking/services.py` | `get_role()`, `mark_attendance()`: trainer marks only own classes |
| `booking/views.py` | `role_required()`: wrong role gets 403; `trainer_view`, `mark_view` |
| `booking/admin.py` | admin gives roles, CRUD for every table |
| `docs/bakhyt_week12_endpoints_roles.md` | access matrix with real server answers, list of endpoints |

## Ruslan · Data & Database (everything that is added / changed in the database)
| File | What |
|---|---|
| `booking/models.py` | `GymVisit` + `uq_one_visit_per_day`, status "pending", `visits_used()`, `visits_left()` |
| `booking/services.py` | `buy_membership()` (Membership + Payment in one transaction), `activate_cash()`, `check_in()`, `find_member()`, `delete_account()`, `cancel_booking()` |
| `docs/ruslan_week12_database_actions.md` | every action on the site -> rows changed in the database |
| `booking/views.py` | front desk: `desk_view`, `desk_checkin`, `desk_activate` |
| `booking/migrations/0002_...py`, `management/commands/seed.py` | new columns and tables, test data |

## Nizhat · Testing, Analytics & Integration
| File | What |
|---|---|
| `booking/views.py` `report_view` + `templates/booking/report.html` | no-show report + statistics: active memberships, visits today, revenue by plan and method |
| `booking/tests.py` | 28 automated tests (13 from week 11 + 15 new) |
| `docs/nizhat_week12_test_report.md` | written test report: statistics check, test list, defects |

## Askhat · Systems Analysis & Requirements
| File | What |
|---|---|
| `docs/askhat_requirements.md` | all requirements FR-01..FR-21 with acceptance criteria, status and test name |
| `docs/use_case_diagram.svg` | use-case diagram: 5 actors, 15 use cases |
| `docs/askhat_week12_usecases_tests_languages.md` | FR-12..FR-17, 5 manual test cases with results |
| `booking/i18n.py` | Russian texts of the interface (dictionary `RU`); EN / RU switch |


---
# Week 13
| Member | Files | Explanation |
|---|---|---|
| Radmir | `services.py`: `join_waitlist()`, `promote_waitlist()`, `cancel_membership()`, `refund_info()`; models `WaitlistEntry`, `Notification`, `AiAdvice`; `ai_coach.py`; all templates of the new design (`home`, `pass`, `flames`, `profile`, `notifications`, `offline`, `workouts`); `app.css` (Liquid Glass); PWA: `views.manifest_view`, `service_worker_view`, `static/booking/sw.js`, `static/booking/icons/`; `seed.py` history | `docs/radmir_week13_waitlist.md`, `..._payment_cancel.md`, `..._app_design_pwa.md`, `..._ai_coach.md` |
| Bakhyt | `security.py` (LockoutBackend, signals), model `LoginAttempt`; `gamification.py`, model `FlameEvent`, command `rebuild_flames`; `settings.py` (env), `requirements.txt`, `deploy/` | `docs/bakhyt_week13_login_limit.md`, `..._gamification.md`, `..._deploy_oracle.md` |
| Ruslan | `services.py`: `create_staff()`, `set_staff_active()`, `reset_staff_password()`, `mark_by_scan()`, `close_finished_classes()`; `middleware.py`; `views.staff_view`, `staff_action`, `password_change_view`; `templates/staff.html`, `password_change.html`; `admin.py` (user admin with role); command `close_classes`; `Booking.attendance_source` | `docs/ruslan_week13_staff_accounts.md`, `..._attendance_by_scan.md` |
| Askhat | `i18n_kk.py`, `i18n_zh.py`, engine for 4 languages in `i18n.py`; `docs/ai_research/AI_Research_Exercises.xlsx`, `data/exercises.json`; `ai_prompts.py` | `docs/askhat_week13_languages.md`, `..._ai_research.md`, `..._prompt_engineering.md` |
| Nizhat | `stats.py`, model `WeightLog`, `templates/report.html` (dashboard), tests FR-18..FR-26 checked, test report | `docs/nizhat_week13_statistics.md`, `docs/nizhat_week13_test_report.md` |


## Week 14
| Member | Files | What |
|---|---|---|
| Radmir | `context.py`, `base.html`, `app.css`, `app.js`, `i18n.py` (`get_lang`, `remember_lang`), `views.py` (`set_theme`, `trainer_view`), `ai_coach.py`, `ai_prompts.py` (v4), `templates/booking/trainer.html` | light theme, language kept, header tabs on computer, smooth phone tab bar, glass dropdowns, trainer "My classes", OpenRouter AI trainer with wish, seed data |
| Bakhyt | `passcode.py`, `templatetags/gym_tags.py` (`qrcode`), `static/booking/scanner.js`, `templates/booking/gate.html`, `desk.html`, `services.py` (`gate_check`, `reissue_pass`), `models.py` (`ScanLog`, role gate) | signed QR pass, camera scanner, turnstile tablet, scan log |
| Ruslan | `models.py` (`co_trainers`, class status), `services.py` (`save_class`, `cancel_class`, `reassign_trainer`), `views.py` (`classes_view`, `class_edit_view`), `classes.html`, `class_edit.html` | class and trainer management |
| Askhat | `workout_plan.py`, `data/exercises.json` (v2), `static/booking/ex/`, `workouts.html`, `workout_program.html`, `exercises.html`, `_training_nav.html`, `i18n_week14.py`, `docs/askhat_requirements.md` | Training tab, program, workout of the day, library, favorites, requirements |
| Nizhat | `class_live.py`, `data/quotes.json`, `my_bookings.html`, `month_report.html`, `report.html`, `profile.html` (trainer part), `tests_week14.py`, `docs/nizhat_week14_test_report.md` | live ring, ratings, trainer statistics, month report, tests |

# Project overview · Gym Booking System (QUAT gym) · Team 10
Askhat (Systems Analysis & Requirements). Used in the end-term report and the final presentation.

## Problem and users
Users: gym members, trainers, front desk workers (cashiers), the gym manager.
In many small gyms entry is checked by paper cards or a member number that anybody can say or copy, group classes are booked by phone or in chats, full classes have no fair queue, trainers do not see who really came, and the manager has no numbers to decide which classes and trainers to keep. Members also do not know what to do in the gym on their own day.

## Aim
Build a working web app (PWA) for one gym where a member buys a membership, enters with a QR code that cannot be copied, books group classes with a waiting list and gets a personal workout from an AI trainer, while staff and the manager see attendance, ratings and monthly advice; ready for the demo in week 15.

## Objectives (each can be checked)
| # | Objective | How we check |
|---|---|---|
| O1 | Entry only with a fresh QR from the app (new code every 30 s, one code opens the turnstile once); one visit per day | `test_bakhyt_FR30_*` |
| O2 | A class is never overbooked; full class = waiting list, first in the queue is booked after a cancel | `test_radmir_FR05_*`, `test_radmir_FR25_*` |
| O3 | Manager creates classes and trainers (co-trainers) without time conflicts; trainer sees scanned people at once | `test_ruslan_FR29_*`, `test_radmir_FR35_*` |
| O4 | Workout of the day from our research table; AI redo 3 times a day, never outside our list or against the wish | `test_radmir_FR33_*`, `test_askhat_FR32_*` |
| O5 | 4 languages, 90+ automated tests pass, works on a phone and on a public HTTPS server | `run_tests.bat` = 92 OK |

## Competitor analysis
| Competitor | What they do well | Weak points | How we are different |
|---|---|---|---|
| Invictus app (Invictus Fitness / Invictus GO, Kazakhstan) | check-in with the app, group class schedule, gamified program with bonuses | only inside their chain; no public description of an AI workout that follows the wish of the day | one small gym runs its own system; QR every 30 s; AI workout from a checked research table; month report |
| 1Fit (Kazakhstan, one membership for many studios) | one subscription for many gyms, booking, QR check-in at the studio, installments | a marketplace for members, not a tool for the gym: no trainer view, no staff accounts, no trainer management | front desk, turnstile tablet, trainer "My classes", classes with co-trainers, reports |
| PerfectGym (club management software, used by Invictus) | memberships, recurring payments, booking, waiting lists, notifications, member app | paid professional software, complex for a small gym | free, starts with one file, simple rules, Kazakh language |

## SWOT
| Strengths | Weaknesses |
|---|---|
| QR pass that cannot be shared; full process from purchase to reports; AI limited to our list with a code check; 4 languages, PWA, 92 tests | demo payments (no real Kaspi / card API); turnstile is a screen, no relay; SQLite and a free slow server; AI depends on a paid external service |
| **Opportunities** | **Threats** |
| many small gyms still use paper; real relay and Kaspi; simple SaaS for one gym; schedule planning from ratings | big chains and 1Fit have strong apps; personal data law; AI price or limits can change; free hosting stops if not extended |

**Decision:** keep the product for one small gym (not a marketplace), protect the strongest point (entry that cannot be shared), keep the AI optional with a working variant from our own table.

## Diagrams
- Use cases: [use_case_diagram.svg](use_case_diagram.svg) (7 actors, 22 use cases)
- Database: [er_diagram.svg](er_diagram.svg) (20 tables, PK / FK / UNIQUE / CHECK)
- Architecture: [architecture.svg](architecture.svg)

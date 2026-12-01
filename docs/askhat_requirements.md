# Requirements · Gym Booking System (QUAT gym) · Askhat · updated in week 13

## Problem
A gym sells memberships and runs group classes with a limited number of places. Without a system the administrator keeps lists by hand: people come without a paid membership, classes get overbooked, nobody knows who did not come.

## Actors
Guest, Member, Trainer, Front desk (cashier), Manager / Admin, AI service (external). Diagram: `use_case_diagram.svg`.

## Functional requirements
The test column is the name of the automated test in `booking/tests.py` (it contains the same ID).

| ID | Requirement | Acceptance criteria | Owner | Status | Test |
|---|---|---|---|---|---|
| FR-01 | A new member can register | Unique email, password 8+ characters, optional gender / height / weight / goal; otherwise a clear error | Radmir | Done | radmir_FR01 |
| FR-02 | A member can log in | Wrong password is denied; passwords are stored only as salted hashes | Radmir | Done | radmir_FR02 (2 tests) |
| FR-03 | Everyone sees the class schedule | Class, trainer, room, time, taken / all places | Radmir | Done | nizhat_FR03 |
| FR-04 | Only a member with an active membership can book | Expired, pending or missing membership: "You need an active membership to book" | Radmir | Done | radmir_FR04 |
| FR-05 | A class is never overbooked | When the class is full the next booking gets "Class is full" | Radmir | Done | radmir_FR05 (2 tests) |
| FR-06 | One member cannot book the same class twice | Second booking rejected; after a cancel booking again is allowed | Ruslan | Done | ruslan_FR06 (2 tests) |
| FR-07 | A member can cancel a booking | Only own, only "booked", at least 2 hours before; the place becomes free | Ruslan | Done | ruslan_FR07 (2 tests) |
| FR-08 | A member sees own bookings | List with status and a Cancel button | Radmir | Done | radmir_FR15 pages |
| FR-09 | Plans are stored once | A price change is one update; old payments keep the old amount | Bakhyt | Done | bakhyt_FR09 |
| FR-10 | Manager sees no-shows and statistics | Bookings, no-shows, percent per class; revenue by plan; visits today | Nizhat | Done | checked by hand, see `nizhat_week12_test_report.md` |
| FR-11 | Admin panel | CRUD for every table; a member cannot open admin pages | Bakhyt | Done | bakhyt_FR11 |
| FR-12 | Member buys a membership | Kaspi / card: active + paid in one transaction. Cash: pending until the front desk accepts it. No second active membership | Ruslan | Done | ruslan_FR12 (3 tests) |
| FR-13 | Gym entry by barcode | One counted visit per day; plans with a visits limit; no membership or 0 visits: rejected | Ruslan | Done | ruslan_FR13 (3 tests) |
| FR-14 | Roles | member, trainer, front desk, admin; wrong role gets 403; trainer marks only own classes | Bakhyt | Done | bakhyt_FR14 (2 tests) |
| FR-15 | Pages of the main process | Register -> choose plan -> pay -> pass with barcode; front desk flow; all pages open | Radmir | Done | radmir_FR15 (3 tests) |
| FR-16 | Four languages | EN / RU / KZ / ZH switch, every page fully translated, search with words of any language | Askhat | Done (KZ, ZH in week 13) | askhat_FR16 (6 tests) |
| FR-17 | Member deletes the account | Account closed, future bookings cancelled, history stays | Ruslan | Done | ruslan_FR17 |
| FR-18 | Search | One field finds classes, trainers and plans | Ruslan / Radmir | Done | askhat_FR16 search, radmir_FR15 pages |
| FR-19 | Statistics for the member and the manager | Member: activity calendar, month numbers, attendance rate, 12 week chart, weight history. Manager: visits per day, busiest hours, fill and show rate, revenue and refunds | Nizhat | Done | nizhat_FR19 (4 tests) |
| FR-20 | Mobile app (PWA) | Installs on a phone, opens full screen, the pass with the barcode works offline; bottom tab bar | Radmir | Done | radmir_FR20 (2 tests) |
| FR-21 | Workout advice by goal (AI) | Plan of 3 days only from the research table; beginner without barbell; AI answer optional, 3 per day, saved | Radmir, Askhat | Done | radmir_FR21 (3 tests) |
| FR-22 | Limited password attempts | 5 wrong passwords in a row lock the email for 5 minutes; 30 from one IP in 15 minutes lock the IP; admin can unlock | Bakhyt | Done | bakhyt_FR22 (3 tests) |
| FR-23 | Staff accounts | Manager creates trainer / cashier / manager; temporary password shown once; must be changed at first login; block / unblock | Ruslan | Done | ruslan_FR23 (4 tests) |
| FR-24 | Attendance by the pass scan | Scan = class within 2 hours is attended; class ended without a scan = no-show; trainer can change; source is saved | Ruslan | Done | ruslan_FR24 (3 tests) |
| FR-25 | Waiting list | Full class: join the queue (until 2 hours before); a cancel books the first in the queue automatically + notification; members without a membership are skipped | Radmir | Done | radmir_FR25 (4 tests) |
| FR-26 | Cancelled payment | Cash reservation can be cancelled; paid membership refunded within 3 days if not used; future bookings cancelled | Radmir | Done | radmir_FR26 (3 tests) |
| FR-27 | Gamification | +1 flame per gym day, +1 per class, +2 weekly goal (3 days); streak in weeks; levels; monthly rating men / women | Bakhyt | Done | bakhyt_FR27 (4 tests) |
| FR-28 | Light theme, language kept | Dark / light / system theme; the chosen language stays after log out and on a new device; computer: tabs in the header, phone: tab bar | Radmir | Done (week 14) | radmir_FR28 (3 tests) |
| FR-29 | Classes and trainers managed by the manager | Create a class once or every week; main trainer + co-trainers; change trainer / time with notifications; trainer and hall cannot be busy twice; cancel a class; move classes of a blocked trainer | Ruslan | Done (week 14) | ruslan_FR29 (7 tests) |
| FR-30 | QR pass and turnstile | Signed QR in the pass; the turnstile accepts only signed QR: green = visit counted, red = reason; front desk scans with the camera; new QR code stops the old one; every scan is logged | Bakhyt | Done (week 14) | bakhyt_FR30 (4 tests) |
| FR-31 | Exercise library | 45 exercises with photo, description in 4 languages, muscles, level, equipment, stars for the goal; filters; favorites | Askhat | Done (week 14) | askhat_FR31 (2 tests) |
| FR-32 | Personal training | One tab with group classes; group classes suggested first; program by days per week (split advice); workout of the day from the research table with favorites and variety; start, tick, finish with 1-5 stars | Askhat | Done (week 14) | askhat_FR32 (4 tests) |
| FR-33 | AI trainer (OpenRouter) | AI rebuilds the workout of the day only from our exercise list, checked JSON; up to 3 redos a day with the member's wish; works without AI | Radmir | Done (week 14) | radmir_FR33 (3 tests) |
| FR-34 | Live class and ratings | Ring with time left + a motivating line every 5 minutes; at the end "well done" + 1-5 stars; trainer statistics with weekly trend and advice; month report with advice for the manager | Nizhat | Done (week 14) | nizhat_FR34 (4 tests) |
| FR-35 | Trainer sees who came | "My classes": the pass scan of every booked person at once, manual change only without a scan | Radmir | Done (week 14) | radmir_FR35 (1 test) |

## Non-functional requirements
| ID | Requirement |
|---|---|
| NFR-01 Security | Passwords hashed (PBKDF2-SHA256 with salt); CSRF token in every form; pages checked by role |
| NFR-02 Integrity | Booking, payment and entry rules run inside database transactions; unique constraints in the database |
| NFR-03 Usability | Every error is a human message in the chosen language; works on a phone screen |
| NFR-04 Testability | 90 automated tests (week 14), one click run, about 3 seconds |
| NFR-05 Availability | Public HTTPS server (Oracle Cloud), restarts by itself (systemd), nightly database copy; the pass works offline |
| NFR-06 Privacy | The rating shows only first name + first letter of the last name; secret keys only in .env on the server |

## Business rules
1. One active membership per member at a time.
2. A visit is counted once per day, however many times the member enters.
3. A plan with a visits limit stops gym entry and class booking at 0 visits left.
4. Cancellation of a class closes 2 hours before the start.
5. Nothing with money or attendance is deleted: statuses change, history stays.
6. The waiting list is first come, first served and closes together with cancellation (2 hours before the class).
7. Money back only within 3 days after the payment and only if the membership was not used.
8. One flame per gym day, like one counted visit per day.
9. A staff password made by the manager is temporary and must be changed at the first login.
10. (week 14) A trainer and a hall cannot have two classes at the same time.
11. (week 14) The turnstile opens only for a signed QR code of the app; a lost pass is replaced by a new QR code.
12. (week 14) The AI may choose only exercises from our list; at most 3 AI redos of the workout per member per day.
13. (week 14) A group class can be rated once, after the member attended it, during 3 days.

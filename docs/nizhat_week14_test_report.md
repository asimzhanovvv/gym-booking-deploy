# Week 14 · Nizhat · Test report

Run: `run_tests.bat` or `python manage.py test booking -v 2` · **90 tests, OK, about 3 seconds**
Files: `booking/tests.py` (weeks 11-13, 62 tests) and `booking/tests_week14.py` (week 14, 28 tests).
Every week 14 commit was checked separately: after each step all tests pass.

## New tests by requirement
| FR | Owner | Tests | What is checked |
|---|---|---|---|
| FR-28 | Radmir | 3 | language after log out and on a new device, theme switch with fallback |
| FR-29 | Ruslan | 7 | weekly classes + co-trainer, busy trainer / hall, change trainer + notifications, capacity + waiting list, cancel, blocked trainer, access + translation |
| FR-30 | Bakhyt | 4 | signed QR, fake signature, gate green / red + scan log, desk scan marks a class, new QR stops the old one, translated JSON answer |
| FR-31 | Askhat | 2 | 45 exercises with photo, 4 languages, muscles; favorites change the points |
| FR-32 | Askhat | 4 | split advice, program save, start / tick / finish with rating, variety, beginner without barbell, group classes first, translation of 6 pages in 3 languages |
| FR-33 | Radmir | 3 | OpenRouter request (mocked), wish in the prompt, fake ids dropped, 3 per day, no internet, fallback without a key |
| FR-34 | Nizhat | 4 | live ring only after the scan, 100 quotes x 4 languages, rating once + notification once, month report rules, trainer page |
| FR-35 | Radmir | 1 | trainer sees a scan 5 hours before the class |

## Changed old tests
`test_radmir_FR21_*`: the Workouts page and the AI changed in week 14 (OpenRouter + Training tab), the tests now check the new page; the AI is tested in FR-33.

## Checked by hand (browser, phone 390 px and computer 1280 px, dark and light)
| Check | Result |
|---|---|
| Computer: tabs in the header, no bottom bar | OK |
| Phone: tab bar, drag the lens, Pass tab red glass | OK |
| Light theme on every member page, photo blocks stay dark | OK |
| Dropdowns are glass, keyboard arrows work | OK |
| Gate: green / red screen, sound, back to scanning after 2-3 s | OK (camera needs https or localhost) |
| Live ring counts down, new line every 5 min, window at 00:00 | OK |

## Known limits (not bugs)
- Camera scanning needs HTTPS on the server (certbot), on http only the USB scanner / typing works.
- "Notify me at the end" works while the app is open or in the background; real push from the server is not done.
- OpenRouter was tested with a mock in the tests; the real key works only on the server / local `.env`.

# Week 14 · Nizhat · Live class, class ratings, trainer statistics, month report (FR-34)

## Live class (Training -> My bookings)
When the member is in a group class (marked by the pass scan, or booked + scanned today):
- ring with the time until the end (mm:ss), red progress; before the start: "Starts in";
- a motivating line every 5 minutes: 100 short lines of our own in 4 languages (`booking/data/quotes.json`), random order per class;
- at 00:00: "Well done! Keep it up!" + 1-5 stars + comment; vibration and a phone notification if the member allowed it ("Notify me at the end").
After the class the bell also has "Well done! How was Boxing? Rate the class." (once per class, rating open for 3 days).

## Ratings
Table `classrating` (migration 0015): booking (one rating per booking), stars 1-5, comment. Only an attended, finished class can be rated.

## Trainer sees his results (Profile of a trainer)
Advice of the month (praise or what to improve), a motivating line, rating, classes, fill rate, show rate, rating by week (8 weeks) with the trend, comments of members.

## Manager
- Reports: table "Trainers · 30 days" (classes, fill, show, stars, waiting list).
- **Month report** /report/month/ (and a notification for every manager at the start of the month):
| Rule | Advice |
|---|---|
| 2+ people in the waiting list per class, or 85%+ full | add classes / bigger hall |
| below 40% full (3+ classes) and rating below 3.5 | close or change the format |
| below 40% full | fewer classes or another time |
| rating below 3.5 (3+ ratings) | check the program with the trainer |
| trainer rating 4.5+ and 70%+ full | top trainer: more classes, bonus |
| trainer rating below 3.5 and below 40% full | fewer hours or replace |
| trainer rating below 3.5 or show rate below 60% | talk to the trainer |

## Tests
`test_nizhat_FR34_*` (4): live ring after the scan + 100 quotes, rating once + notification, month report rules + notification, trainer page.

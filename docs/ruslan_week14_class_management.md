# Week 14 · Ruslan · Group classes and trainers managed by the admin (FR-29)

## Problem of week 13
The admin could create a trainer account, but could not give him classes: classes were made only in /admin/, one trainer per class, no way to change a trainer.

## New page: Classes (tab for the manager), /classes/
| Scenario | What the system does |
|---|---|
| New class | name, hall, day, start, duration, places, trainer, co-trainers. "Repeat every week" for 1-12 weeks |
| Big class with 2 trainers | main trainer + co-trainers (`ClassSession.co_trainers`, many-to-many). Both see the class in "My classes" and can change attendance |
| Change the trainer / time | booked members get a notification "Yoga changed: trainer: ...". New trainer: "New class for you", old trainer: "You no longer lead ..." |
| More places | the waiting list gets them at once (`promote_waitlist`) |
| Fewer places than booked | refused: "5 people are already booked: places cannot be fewer" |
| Trainer or hall busy at the same time | refused with the name of the other class (checked for main and co-trainers) |
| Trainer is ill / left | "Replace a trainer": all his future classes go to another trainer. Classes where the new one is busy stay and are listed |
| Trainer account blocked | his classes are shown on top: "Needs a trainer" |
| Class cancelled | status `cancelled` + reason; bookings cancelled, waiting list closed, members and trainers notified. Nothing is deleted |
| Booking a cancelled class | refused: "This class is cancelled" |
Only a manager can do it (`get_role() == "admin"`, checked in the service, not only on the page).

## Database (migration 0012)
| Table | New columns |
|---|---|
| booking_classsession | status (scheduled / cancelled), cancel_reason |
| booking_classsession_co_trainers (new) | classsession_id, trainer_id |
Statistics count only scheduled classes.

## Code
`services.py`: `save_class()`, `cancel_class()`, `reassign_trainer()`, `_busy()` (time overlap of trainer / hall), `trainer_classes()`.
Days and times in the form are our dropdowns (60 days, every 15 minutes), not the system date picker.

## Tests
`test_ruslan_FR29_*` (7 tests): weekly classes with a co-trainer, busy trainer / hall, change trainer + notifications, capacity and waiting list, cancel, blocked trainer, only admin + translation.

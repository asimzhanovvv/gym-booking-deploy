# Week 14 · Askhat · Training tab: group + personal (AI trainer), exercise library (FR-31, FR-32)

## One tab "Training"
| Part | Inside |
|---|---|
| Group classes | All classes · My bookings (with the live ring of Nizhat) |
| Personal · AI | Today · Program · Exercises |
On top of "Today" the app first suggests **group classes** of the next 3 days with free places (the ones for the member's goal first, e.g. "lose weight" -> CrossFit, Boxing, Functional): a class with a trainer is better than training alone. Book in one click.

## Program (/workouts/program/)
Member chooses days per week (2-6). The code recommends: 2-3 days -> **Full body** (A / B), 4 -> **Upper / lower**, 5-6 -> **Push / pull / legs**. Any type can be chosen. Week preview shows the muscle groups of every day.

## Workout of the day (booking/workout_plan.py)
Day of the program = the next after the last finished workout. Every exercise gets points:
| Part | Points |
|---|---|
| tier for the goal (research table, week 13) | x 10 |
| favorite (♥ in the library) | +8 |
| in the last workout / the one before | -12 / -5 (variety) |
| workouts with it were rated 4-5 / 1-2 stars | +3 / -6 |
| beginner (< 4 gym days in 30 days) | no barbell |
Sets and reps from the prescription of the goal. Start -> tap exercises when done (progress bar) -> Finish -> **1-5 stars + optional comment**. The rating changes the next suggestions. Radmir's AI can rebuild the day (see `radmir_week14_openrouter_ai.md`).

## Exercise library (/workouts/exercises/)
45 exercises: photo, short description in 4 languages, muscles, level, equipment, stars for the member's goal. Filters without reloading: search, muscle group, equipment, ♥ favorites. The "Favorite exercises" card opens the library filtered to favorites (manage the list: tap ♥ to remove).
Photos: free-exercise-db (public domain), 480 px WebP, 0.7 MB for all 45.

## Database (migration 0014)
| Table | Columns |
|---|---|
| favoriteexercise | user, exercise (id from exercises.json), unique per user |
| trainingprogram | user, days_per_week, split |
| workoutsession | user, day, program_day, items (JSON: id, sets, done), status planned / started / finished, source plan / ai, note, rating 1-5, comment |

## Tests
`test_askhat_FR31_*` (2) and `test_askhat_FR32_*` (4): library data and photos, favorites, split advice, start / tick / finish with rating, variety, group classes first, every page translated.

# Week 14 · Radmir · Answer: why trainers still had "Attendance" and did not see the scanned people (FR-35)

## Question of the team
"Why do trainers still have the attendance tab, and why are the people scanned at the turnstile not shown?"

## Answer
1. The page showed only the booking status. A scan marks a class "attended" only if the class runs now or starts within 2 hours (Ruslan's rule, so a member who came at 9:00 is not marked for a class at 19:00). Before the class the status stayed "booked", so the trainer saw nobody.
2. The tab is still needed, but not to mark people: the trainer needs the list of his classes.

## What changed
- Tab renamed: **My classes** (manager: "Trainer classes").
- Every person shows the scan of the day: green dot "In the gym · scan 17:42", grey "Not in the gym yet", red "Did not come".
- Counter "8 of 12 in the gym", the running class has a red frame, the page refreshes itself every 30 seconds.
- Buttons only in a small menu and only for people without a scan ("Came without a scan" / "Did not come").
- Main trainer and co-trainers see the class (Ruslan's co-trainers).

## Test
`test_radmir_FR35_trainer_sees_scanned_people_at_once`.

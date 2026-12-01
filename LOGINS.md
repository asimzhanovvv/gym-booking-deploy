# Logins · Gym Booking System (test data) · Week 14

Site: http://127.0.0.1:8000 · Admin panel: /admin · password for everyone except admin: **gym12345**
Run `reset_data.bat` first: test data has 8 weeks of classes with ratings, visits, flames, weights, a waiting list, workouts.

| Role | Login | Opens after login | What to show |
|---|---|---|---|
| Member, active, lose weight, favorites, 2 rated workouts | member1@gym.kz | Home | Training -> Personal · AI: workout of the day, Redo with AI, Program, Exercises (♥). Pass: QR |
| Member booked in Boxing today | member2@gym.kz | Home | scan at the gate -> Training -> My bookings: ring with the time left + lines |
| Member in the waiting list of Pilates | member12@gym.kz | Home | My bookings: "#1 in queue" |
| Member booked in Pilates (full 2/2) | member10@gym.kz | Home | cancel Pilates -> member12 gets the place + notification |
| Member without membership | member18@gym.kz | Home | gate: red "No active membership" |
| Member waiting for cash | member20@gym.kz | Home | front desk activates or cancels |
| Trainer, high ratings | aliya@gym.kz | My classes | Profile: advice, rating trend, comments |
| Trainer, Boxing today | daniyar@gym.kz | My classes | who is in the gym by the scan (green dots) |
| Trainer, co-trainer of Functional | marat@gym.kz | My classes | HIIT every week + Functional as co-trainer |
| Front desk / cashier | reception@gym.kz | Front desk | Scan with camera, Turnstile screen, cash |
| Turnstile tablet | gate@gym.kz | Gate | full screen camera: green / red |
| Manager | manager@gym.kz | Reports | Classes (create / change trainer / cancel), Month report, Staff |
| Admin | admin / admin12345 | Reports | everything |

Member code = 10000000 + user id, printed under the QR code (front desk can type it; the turnstile needs the QR).
Camera: works on http://127.0.0.1:8000 on this computer and on the https server. Phone on http://<ip>:8000 = no camera (browser rule).

## Demo in 5 minutes
1. member2 opens Pass on the phone -> gate@gym.kz tablet (or reception -> Turnstile screen) -> green. daniyar: My classes -> green dot.
2. member2: Training -> My bookings: ring + lines. (After the end: "Well done!" + stars.)
3. member1: Training -> Personal · AI -> Redo with AI -> "The machine is busy" -> new workout. Start, tick, finish, 5 stars.
4. manager: Classes -> new class every week with a co-trainer; change the trainer of Yoga -> booked members get a notification.
5. manager: Reports -> Month report: add / change / remove, best trainers. aliya: Profile -> advice and trend.
6. Theme: globe -> Light. Language RU -> log out -> still RU.

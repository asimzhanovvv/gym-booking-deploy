"""
Test report · Nizhat (Testing, Analytics & Integration)
Run:  python manage.py test booking -v 2
Each test name starts with the owner and the requirement ID.
"""
from datetime import date, timedelta

from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone

from .models import Booking, ClassSession, GymVisit, Membership, MembershipPlan, Payment, Trainer
from .services import (BookingError, activate_cash, active_membership, book_class, buy_membership, cancel_booking,
                       check_in, delete_account, mark_attendance, register_member)


class GymTests(TestCase):
    def setUp(self):
        self.plan = MembershipPlan.objects.create(name="Monthly", price=15000, duration_days=30)
        t = Trainer.objects.create(full_name="Aliya")
        now = timezone.now()
        self.yoga = ClassSession.objects.create(trainer=t, class_name="Yoga", start_time=now + timedelta(days=2), capacity=3)
        self.soon = ClassSession.objects.create(trainer=t, class_name="Boxing", start_time=now + timedelta(hours=1), capacity=5)
        self.past = ClassSession.objects.create(trainer=t, class_name="Old", start_time=now - timedelta(hours=1), capacity=5)
        self.m = [self.member(i) for i in range(1, 6)]

    def member(self, i, active=True):
        u = register_member(f"Member {i}", f"m{i}@gym.kz", "gym12345")
        Membership.objects.create(user=u, plan=self.plan, status="active" if active else "expired",
                                  start_date=date.today() - timedelta(days=0 if active else 60),
                                  end_date=date.today() + timedelta(days=30 if active else -30))
        return u

    def err(self, fn, *a):
        with self.assertRaises(BookingError) as c:
            fn(*a)
        return c.exception.code

    # ---------------- Radmir: hash (FR-01, FR-02)
    def test_radmir_FR02_password_is_hashed_and_salted(self):
        h1, h2 = self.m[0].password, self.m[1].password
        self.assertTrue(h1.startswith("pbkdf2_sha256$"))
        self.assertNotIn("gym12345", h1)
        self.assertNotEqual(h1, h2)          # same password, different hash

    def test_radmir_FR02_login_correct_and_wrong(self):
        self.assertTrue(self.client.login(username="m1@gym.kz", password="gym12345"))
        self.assertFalse(self.client.login(username="m1@gym.kz", password="wrong"))

    def test_radmir_FR01_weak_password_and_email_taken(self):
        self.assertEqual(self.err(register_member, "A", "a@gym.kz", "123"), "WEAK_PASSWORD")
        self.assertEqual(self.err(register_member, "A", "M1@GYM.KZ", "gym12345"), "EMAIL_TAKEN")

    # ---------------- Radmir: booking transaction (FR-04, FR-05)
    def test_radmir_FR05_no_overbooking(self):
        for u in self.m[:3]:
            book_class(u, self.yoga.id)
        self.assertEqual(self.err(book_class, self.m[3], self.yoga.id), "CLASS_FULL")
        self.assertEqual(self.yoga.booked_count(), 3)

    def test_radmir_FR04_expired_membership_cannot_book(self):
        u = self.member(9, active=False)
        self.assertEqual(self.err(book_class, u, self.yoga.id), "NO_ACTIVE_MEMBERSHIP")

    def test_radmir_FR05_past_class_and_missing_class(self):
        self.assertEqual(self.err(book_class, self.m[0], self.past.id), "SESSION_IN_PAST")
        self.assertEqual(self.err(book_class, self.m[0], 999), "SESSION_NOT_FOUND")

    # ---------------- Ruslan: double booking + cancel (FR-06, FR-07)
    def test_ruslan_FR06_double_booking_rejected(self):
        book_class(self.m[0], self.yoga.id)
        self.assertEqual(self.err(book_class, self.m[0], self.yoga.id), "ALREADY_BOOKED")

    def test_ruslan_FR06_database_constraint_also_blocks(self):
        Booking.objects.create(user=self.m[0], session=self.yoga)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Booking.objects.create(user=self.m[0], session=self.yoga)

    def test_ruslan_FR07_cancel_frees_place_and_rebook_allowed(self):
        b = book_class(self.m[0], self.yoga.id)
        cancel_booking(self.m[0], b.id)
        self.assertEqual(self.yoga.booked_count(), 0)
        book_class(self.m[0], self.yoga.id)                   # allowed again after cancel
        self.assertEqual(self.yoga.booked_count(), 1)

    def test_ruslan_FR07_cancel_rules(self):
        b = book_class(self.m[0], self.yoga.id)
        self.assertEqual(self.err(cancel_booking, self.m[1], b.id), "NOT_YOUR_BOOKING")
        cancel_booking(self.m[0], b.id)
        self.assertEqual(self.err(cancel_booking, self.m[0], b.id), "CANNOT_CANCEL")
        late = book_class(self.m[0], self.soon.id)
        self.assertEqual(self.err(cancel_booking, self.m[0], late.id), "CANCEL_TOO_LATE")

    # ---------------- Bakhyt: plans table + admin access (FR-09, FR-11)
    def test_bakhyt_FR09_price_change_is_one_update(self):
        n = MembershipPlan.objects.filter(name="Monthly").update(price=16000)
        self.assertEqual(n, 1)
        self.assertEqual(Membership.objects.filter(plan__price=16000).count(), 5)

    def test_bakhyt_FR11_member_cannot_open_admin(self):
        self.client.login(username="m1@gym.kz", password="gym12345")
        self.assertEqual(self.client.get("/admin/").status_code, 302)       # redirected to admin login
        self.assertEqual(self.client.get("/report/").status_code, 302)
        User.objects.create_superuser("admin", "a@a.kz", "admin12345")
        self.client.login(username="admin", password="admin12345")
        self.assertEqual(self.client.get("/report/").status_code, 200)

    # ---------------- Radmir + Nizhat: pages work end to end
    def test_nizhat_FR03_full_process_in_browser(self):
        r = self.client.post("/register/", {"full_name": "Dana K", "email": "dana@gym.kz", "password": "secret123"}, follow=True)
        self.assertContains(r, "Account created")
        self.client.logout()
        self.client.login(username="m1@gym.kz", password="gym12345")
        self.assertContains(self.client.get("/"), "Yoga")
        r = self.client.post(f"/book/{self.yoga.id}/", follow=True)
        self.assertContains(r, "Booked!")
        b = Booking.objects.get(user=self.m[0])
        r = self.client.post(f"/cancel/{b.id}/", follow=True)
        self.assertContains(r, "Booking cancelled")

    # ================= Week 12 =================
    def new_user(self, email="new@gym.kz", role="member"):
        u = register_member("New User", email, "gym12345", gender="m", height_cm=180, weight_kg=75.5, goal="muscle")
        u.profile.role = role
        u.profile.save()
        return u

    # ---------------- Ruslan: buy membership + payment (FR-12)
    def test_ruslan_FR12_card_payment_creates_membership_and_payment(self):
        u = self.new_user()
        m = buy_membership(u, self.plan.id, "card")
        self.assertEqual(m.status, "active")
        self.assertEqual(Payment.objects.get(membership=m).status, "paid")
        self.assertEqual(self.err(buy_membership, u, self.plan.id, "kaspi"), "ALREADY_ACTIVE")
        self.assertEqual(Membership.objects.filter(user=u).count(), 1)

    def test_ruslan_FR12_cash_waits_until_front_desk_activates(self):
        u, desk = self.new_user(), self.new_user("desk@gym.kz", "reception")
        m = buy_membership(u, self.plan.id, "cash")
        self.assertEqual(m.status, "pending")
        self.assertIsNone(active_membership(u))
        self.assertEqual(self.err(book_class, u, self.yoga.id), "NO_ACTIVE_MEMBERSHIP")
        activate_cash(desk, m.id)
        self.assertEqual(Payment.objects.get(membership=m).status, "paid")
        book_class(u, self.yoga.id)                                    # now allowed
        self.assertEqual(self.err(activate_cash, desk, m.id), "NOT_PENDING")

    def test_ruslan_FR12_bad_method_and_bad_plan(self):
        u = self.new_user()
        self.assertEqual(self.err(buy_membership, u, self.plan.id, "bitcoin"), "BAD_METHOD")
        self.assertEqual(self.err(buy_membership, u, 999, "card"), "PLAN_NOT_FOUND")

    # ---------------- Ruslan: gym entry by barcode (FR-13)
    def test_ruslan_FR13_one_visit_per_day(self):
        desk = self.new_user("desk@gym.kz", "reception")
        code = self.m[0].profile.code
        _, counted = check_in(desk, code)
        self.assertTrue(counted)
        _, counted = check_in(desk, code)                              # came back the same day
        self.assertFalse(counted)
        self.assertEqual(GymVisit.objects.filter(user=self.m[0]).count(), 1)

    def test_ruslan_FR13_visits_limit(self):
        desk = self.new_user("desk@gym.kz", "reception")
        two = MembershipPlan.objects.create(name="2 visits", price=3000, duration_days=30, visits_limit=2)
        u = self.new_user()
        m = buy_membership(u, two.id, "card")
        for d in (2, 1):
            GymVisit.objects.create(user=u, membership=m, day=date.today() - timedelta(days=d))
        self.assertEqual(m.visits_left(), 0)
        self.assertEqual(self.err(check_in, desk, u.profile.code), "NO_VISITS_LEFT")
        self.assertEqual(self.err(book_class, u, self.yoga.id), "NO_VISITS_LEFT")

    def test_ruslan_FR13_no_membership_and_unknown_code(self):
        desk = self.new_user("desk@gym.kz", "reception")
        u = self.new_user()
        self.assertEqual(self.err(check_in, desk, u.profile.code), "NO_ACTIVE_MEMBERSHIP")
        self.assertEqual(self.err(check_in, desk, "99999999"), "MEMBER_NOT_FOUND")
        self.assertEqual(self.err(check_in, desk, "abc"), "MEMBER_NOT_FOUND")

    # ---------------- Bakhyt: roles (FR-14)
    def test_bakhyt_FR14_pages_by_role(self):
        self.new_user("desk@gym.kz", "reception")
        self.client.login(username="m1@gym.kz", password="gym12345")
        self.assertEqual(self.client.get("/pass/").status_code, 200)
        self.assertEqual(self.client.get("/desk/").status_code, 403)
        self.assertEqual(self.client.get("/trainer/").status_code, 403)
        self.client.login(username="desk@gym.kz", password="gym12345")
        self.assertEqual(self.client.get("/desk/").status_code, 200)
        self.assertEqual(self.client.get("/pass/").status_code, 403)
        self.client.logout()
        self.assertEqual(self.client.get("/desk/").status_code, 302)

    def test_bakhyt_FR14_trainer_marks_only_own_class(self):
        t1, t2 = self.new_user("t1@gym.kz", "trainer"), self.new_user("t2@gym.kz", "trainer")
        Trainer.objects.filter(full_name="Aliya").update(user=t1)
        b = book_class(self.m[0], self.yoga.id)
        self.assertEqual(self.err(mark_attendance, t2, b.id, "no-show"), "NOT_YOUR_CLASS")
        self.assertEqual(mark_attendance(t1, b.id, "no-show").status, "no-show")

    # ---------------- Radmir: pages, register -> pay -> pass with barcode (FR-15)
    def test_radmir_FR15_register_pay_and_see_barcode(self):
        r = self.client.post("/register/", {"full_name": "Dana K", "email": "dana@gym.kz", "password": "secret123",
                                            "gender": "f", "height_cm": "165", "weight_kg": "58", "goal": "fit",
                                            "plan": self.plan.id})
        self.assertRedirects(r, f"/checkout/{self.plan.id}/")
        r = self.client.post(f"/checkout/{self.plan.id}/", {"method": "kaspi"}, follow=True)
        self.assertContains(r, "Payment accepted")
        dana = User.objects.get(username="dana@gym.kz")
        self.assertContains(r, dana.profile.code)
        self.assertContains(r, "<svg")
        self.assertEqual(dana.profile.height_cm, 165)

    def test_radmir_FR15_all_pages_open(self):
        for url in ("/", "/login/", "/register/", "/plans/", "/trainers/", "/?q=yoga"):
            self.assertEqual(self.client.get(url).status_code, 200, url)
        self.client.login(username="m1@gym.kz", password="gym12345")
        for url in ("/", "/pass/", "/profile/", "/my/", "/plans/", "/workouts/", "/trainers/", f"/checkout/{self.plan.id}/"):
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_radmir_FR15_front_desk_flow_in_browser(self):
        self.new_user("desk@gym.kz", "reception")
        u = self.new_user()
        m = buy_membership(u, self.plan.id, "cash")
        self.client.login(username="desk@gym.kz", password="gym12345")
        self.assertContains(self.client.get(f"/desk/?code={u.profile.code}"), "Cash accepted, activate")
        r = self.client.post(f"/desk/activate/{m.id}/", {"code": u.profile.code}, follow=True)
        self.assertContains(r, "Cash accepted.")
        r = self.client.post("/desk/checkin/", {"code": u.profile.code}, follow=True)
        self.assertContains(r, "Visit counted for today")
        r = self.client.post("/desk/checkin/", {"code": u.profile.code}, follow=True)
        self.assertContains(r, "Already counted today")

    # ---------------- Askhat: two languages (FR-16)
    def test_askhat_FR16_russian_switch(self):
        self.assertContains(self.client.get("/"), "Join the gym")
        self.client.get("/lang/ru/")
        r = self.client.get("/")
        self.assertContains(r, "Вступить в клуб")
        self.assertNotContains(r, "Join the gym")
        self.assertContains(self.client.get("/login/"), "Пароль")
        r = self.client.post("/login/", {"email": "m1@gym.kz", "password": "wrong"})
        self.assertContains(r, "Неверный email или пароль")
        self.client.get("/lang/en/")
        self.assertContains(self.client.get("/"), "Join the gym")

    # ---------------- Ruslan: user deletes the account (FR-17)
    def test_ruslan_FR17_delete_account_keeps_history(self):
        b = book_class(self.m[0], self.yoga.id)
        self.client.login(username="m1@gym.kz", password="gym12345")
        r = self.client.post("/profile/delete/", follow=True)
        self.assertContains(r, "Your account is closed")
        b.refresh_from_db()
        self.assertEqual(b.status, "cancelled")                       # the place is free again
        self.assertEqual(self.yoga.booked_count(), 0)
        self.assertFalse(self.client.login(username="m1@gym.kz", password="gym12345"))   # cannot log in
        self.assertTrue(Membership.objects.filter(user=self.m[0]).exists())               # history stays

    # ---------------- Askhat: full Russian translation (FR-16)
    def test_askhat_FR16_no_english_left_on_main_pages(self):
        for lang in ("ru", "kk", "zh"):                     # week 13: Kazakh and Chinese too
            with self.subTest(lang=lang):
                self.check_no_english(lang)

    def check_no_english(self, lang):
        import re
        self.client.login(username="m1@gym.kz", password="gym12345")
        self.client.get(f"/lang/{lang}/")
        allowed = {"English", "QUAT", "Email", "CVC", "Kaspi.kz", "Visa, Mastercard", "EN", "RU", "BIS", "Aliya", "Monthly"}  # last two: names from this test
        for url in ("/", "/home/", "/pass/", "/flames/", "/profile/", "/profile/?tab=membership", "/profile/?tab=edit",
                    "/my/", "/plans/", "/workouts/", "/trainers/", "/notifications/", "/offline/"):
            html = self.client.get(url).content.decode()
            html = re.sub(r"<script.*?</script>|<svg.*?</svg>", "", html, flags=re.S)
            for text in re.findall(r">([^<>]+)<", html):
                for part in text.split(" · "):
                    part = part.strip()
                    if re.search(r"[A-Za-z]{3,}", re.sub(r"iPhone|Android", "", part)) and part not in allowed and "@" not in part and "QUAT" not in part:
                        self.fail(f"not translated on {url}: {part!r}")

    def test_askhat_FR16_search_in_russian(self):
        self.client.get("/lang/ru/")
        r = self.client.get("/", {"q": "йога"})
        self.assertContains(r, "Йога")
        self.assertNotContains(r, "Бокс")

    # ================= Week 13 =================
    # ---------------- Bakhyt: limited password attempts (FR22)
    def test_bakhyt_FR22_five_wrong_passwords_lock_the_email(self):
        from .models import LoginAttempt
        for i in range(4):
            r = self.client.post("/login/", {"email": "m1@gym.kz", "password": "wrong"})
            self.assertContains(r, "Wrong email or password")
        self.assertContains(r, "Attempts left before a 5 minute pause: 1")
        r = self.client.post("/login/", {"email": "m1@gym.kz", "password": "wrong"})
        self.assertContains(r, "Too many wrong passwords")
        # even the correct password is refused while the email is locked
        r = self.client.post("/login/", {"email": "m1@gym.kz", "password": "gym12345"})
        self.assertContains(r, "Too many wrong passwords")
        self.assertFalse(self.client.login(username="m1@gym.kz", password="gym12345"))
        self.assertEqual(LoginAttempt.objects.filter(username="m1@gym.kz", success=False).count(), 6)
        # other members are not affected
        self.assertTrue(self.client.login(username="m2@gym.kz", password="gym12345"))

    def test_bakhyt_FR22_lock_ends_after_5_minutes_and_success_resets(self):
        from .models import LoginAttempt
        from .security import attempts_left, lock_seconds
        for i in range(5):
            self.client.post("/login/", {"email": "m1@gym.kz", "password": "wrong"})
        self.assertGreater(lock_seconds("m1@gym.kz"), 250)
        LoginAttempt.objects.update(created_at=timezone.now() - timedelta(minutes=6))   # 6 minutes later
        self.assertEqual(lock_seconds("m1@gym.kz"), 0)
        r = self.client.post("/login/", {"email": "m1@gym.kz", "password": "gym12345"})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(attempts_left("m1@gym.kz"), 5)                 # a correct login starts the count again

    def test_bakhyt_FR22_admin_unlock(self):
        from .models import LoginAttempt
        from .security import lock_seconds
        for i in range(5):
            self.client.post("/login/", {"email": "m1@gym.kz", "password": "wrong"})
        User.objects.create_superuser("admin", "a@a.kz", "admin12345")
        self.client.login(username="admin", password="admin12345")
        ids = list(LoginAttempt.objects.filter(username="m1@gym.kz").values_list("id", flat=True))
        self.client.post("/admin/booking/loginattempt/", {"action": "unlock", "_selected_action": ids})
        self.assertEqual(lock_seconds("m1@gym.kz"), 0)

    # ---------------- Ruslan: staff accounts (FR23)
    def admin_login(self):
        User.objects.create_superuser("admin", "a@a.kz", "admin12345")
        self.client.login(username="admin", password="admin12345")

    def test_ruslan_FR23_admin_creates_trainer_and_cashier(self):
        self.admin_login()
        r = self.client.post("/staff/", {"full_name": "Arman Trainer", "email": "Arman@gym.kz", "role": "trainer",
                                         "phone": "+7 700 1", "specialization": "Boxing"})
        self.assertContains(r, "Account created")
        arman = User.objects.get(username="arman@gym.kz")
        self.assertEqual(arman.profile.role, "trainer")
        self.assertTrue(arman.profile.must_change_password)
        self.assertEqual(Trainer.objects.get(user=arman).specialization, "Boxing")      # trainer row linked
        r = self.client.post("/staff/", {"full_name": "Dana Cash", "email": "dana@gym.kz", "role": "reception"})
        dana = User.objects.get(username="dana@gym.kz")
        self.assertEqual(dana.profile.role, "reception")
        self.assertFalse(Trainer.objects.filter(user=dana).exists())
        r = self.client.post("/staff/", {"full_name": "Copy", "email": "dana@gym.kz", "role": "reception"})
        self.assertContains(r, "This email is already registered")

    def test_ruslan_FR23_temporary_password_must_be_changed(self):
        from .services import create_staff
        admin = User.objects.create_superuser("admin", "a@a.kz", "admin12345")
        u, password = create_staff(admin, "Dana Cash", "dana@gym.kz", "reception")
        self.assertNotIn(password, u.password)                               # stored only as a hash
        r = self.client.post("/login/", {"email": "dana@gym.kz", "password": password})
        self.assertRedirects(r, "/password/")
        self.assertRedirects(self.client.get("/desk/"), "/password/")        # nothing else opens
        r = self.client.post("/password/", {"current": password, "new": "mypass123", "again": "mypass123"})
        self.assertRedirects(r, "/desk/")
        self.assertEqual(self.client.get("/desk/").status_code, 200)

    def test_ruslan_FR23_block_and_only_admin_opens_staff(self):
        from .services import create_staff
        admin = User.objects.create_superuser("admin", "a@a.kz", "admin12345")
        u, password = create_staff(admin, "Dana Cash", "dana@gym.kz", "reception")
        self.client.login(username="m1@gym.kz", password="gym12345")
        self.assertEqual(self.client.get("/staff/").status_code, 403)
        self.client.login(username="admin", password="admin12345")
        self.client.post(f"/staff/{u.id}/", {"action": "block"})
        self.assertFalse(User.objects.get(pk=u.id).is_active)
        self.assertFalse(self.client.login(username="dana@gym.kz", password=password))
        r = self.client.post(f"/staff/{u.id}/", {"action": "reset"})
        self.assertContains(r, "New temporary password")

    def test_ruslan_FR23_manager_opens_admin_panel(self):
        from .services import create_staff
        admin = User.objects.create_superuser("admin", "a@a.kz", "admin12345")
        u, password = create_staff(admin, "Aigerim Manager", "boss@gym.kz", "admin")
        self.client.post("/login/", {"email": "boss@gym.kz", "password": password})
        self.client.post("/password/", {"current": password, "new": "manager123", "again": "manager123"})
        self.assertEqual(self.client.get("/report/").status_code, 200)
        self.assertEqual(self.client.get("/admin/booking/classsession/").status_code, 200)

    # ---------------- Ruslan: attendance from the pass scan (FR24)
    def test_ruslan_FR24_scan_marks_class_attended(self):
        desk = self.new_user("desk@gym.kz", "reception")
        b = book_class(self.m[0], self.soon.id)            # Boxing starts in 1 hour
        y = book_class(self.m[0], self.yoga.id)            # Yoga in 2 days: not touched
        check_in(desk, self.m[0].profile.code)
        b.refresh_from_db(); y.refresh_from_db()
        self.assertEqual((b.status, b.attendance_source), ("attended", "scan"))
        self.assertEqual(y.status, "booked")

    def test_ruslan_FR24_class_end_without_scan_is_no_show(self):
        from .services import close_finished_classes
        b1, b2 = book_class(self.m[0], self.soon.id), book_class(self.m[1], self.soon.id)
        GymVisit.objects.create(user=self.m[1], membership=self.m[1].memberships.get(), day=date.today())
        ClassSession.objects.filter(pk=self.soon.pk).update(start_time=timezone.now() - timedelta(hours=2))
        self.assertEqual(close_finished_classes(), {"attended": 1, "no-show": 1})
        b1.refresh_from_db(); b2.refresh_from_db()
        self.assertEqual((b1.status, b1.attendance_source), ("no-show", "auto"))
        self.assertEqual((b2.status, b2.attendance_source), ("attended", "scan"))

    def test_ruslan_FR24_trainer_can_still_change(self):
        t = self.new_user("t1@gym.kz", "trainer")
        Trainer.objects.filter(full_name="Aliya").update(user=t)
        b = book_class(self.m[0], self.soon.id)
        b = mark_attendance(t, b.id, "attended")
        self.assertEqual(b.attendance_source, "trainer")

    # ---------------- Radmir: waiting list (FR25)
    def fill_yoga(self):
        for u in self.m[:3]:                                   # capacity 3
            book_class(u, self.yoga.id)

    def test_radmir_FR25_cancel_gives_place_to_first_in_queue(self):
        from .models import Notification, WaitlistEntry
        from .services import join_waitlist
        self.fill_yoga()
        self.assertEqual(self.err(book_class, self.m[3], self.yoga.id), "CLASS_FULL")
        first = join_waitlist(self.m[3], self.yoga.id)
        second = join_waitlist(self.m[4], self.yoga.id)
        self.assertEqual((first.position(), second.position()), (1, 2))
        b = Booking.objects.get(user=self.m[0], session=self.yoga)
        cancel_booking(self.m[0], b.id)
        self.assertTrue(Booking.objects.filter(user=self.m[3], session=self.yoga, status="booked").exists())
        self.assertEqual(self.yoga.booked_count(), 3)                   # the place did not stay empty
        first.refresh_from_db(); second.refresh_from_db()
        self.assertEqual((first.status, second.status), ("promoted", "waiting"))
        self.assertEqual(second.position(), 1)
        self.assertIn("You got a place in Yoga", Notification.objects.get(user=self.m[3]).text)

    def test_radmir_FR25_queue_rules(self):
        from .services import join_waitlist
        self.assertEqual(self.err(join_waitlist, self.m[3], self.yoga.id), "HAS_PLACES")
        self.fill_yoga()
        self.assertEqual(self.err(join_waitlist, self.m[0], self.yoga.id), "ALREADY_BOOKED")
        join_waitlist(self.m[3], self.yoga.id)
        self.assertEqual(self.err(join_waitlist, self.m[3], self.yoga.id), "ALREADY_WAITING")
        expired = self.member(9, active=False)
        self.assertEqual(self.err(join_waitlist, expired, self.yoga.id), "NO_ACTIVE_MEMBERSHIP")
        self.assertEqual(self.err(join_waitlist, self.m[3], self.soon.id), "QUEUE_CLOSED")   # < 2 hours left

    def test_radmir_FR25_member_without_membership_is_skipped(self):
        from .models import WaitlistEntry
        from .services import join_waitlist
        self.fill_yoga()
        e3, e4 = join_waitlist(self.m[3], self.yoga.id), join_waitlist(self.m[4], self.yoga.id)
        Membership.objects.filter(user=self.m[3]).update(status="expired")       # m4 ended while waiting
        cancel_booking(self.m[0], Booking.objects.get(user=self.m[0], session=self.yoga).id)
        e3.refresh_from_db(); e4.refresh_from_db()
        self.assertEqual((e3.status, e4.status), ("expired", "promoted"))

    def test_radmir_FR25_waitlist_in_browser(self):
        self.fill_yoga()
        self.client.login(username="m4@gym.kz", password="gym12345")
        self.assertContains(self.client.get("/"), "Join waiting list")
        r = self.client.post(f"/waitlist/{self.yoga.id}/", follow=True)
        self.assertContains(r, "You are number 1 in the waiting list")
        self.assertContains(self.client.get("/my/"), "Leave queue")
        self.client.login(username="m1@gym.kz", password="gym12345")
        self.client.post(f"/cancel/{Booking.objects.get(user=self.m[0], session=self.yoga).id}/")
        self.client.login(username="m4@gym.kz", password="gym12345")
        self.assertContains(self.client.get("/notifications/"), "You got a place in Yoga")

    # ---------------- Radmir: payment cancelled / refund (FR26)
    def test_radmir_FR26_refund_within_3_days_frees_places(self):
        from .services import cancel_membership, join_waitlist
        u = self.new_user()
        m = buy_membership(u, self.plan.id, "kaspi")
        self.fill_yoga()
        b = Booking.objects.get(user=self.m[0], session=self.yoga)
        join_waitlist(self.m[3], self.yoga.id)
        m0 = self.m[0].memberships.get()
        Payment.objects.create(membership=m0, amount=15000, method="card")          # m1 paid today by card
        cancel_membership(self.m[0], m0.id)
        m0.refresh_from_db(); b.refresh_from_db()
        self.assertEqual(m0.status, "cancelled")
        self.assertEqual(Payment.objects.get(membership=m0).status, "refunded")
        self.assertEqual(b.status, "cancelled")
        self.assertTrue(Booking.objects.filter(user=self.m[3], session=self.yoga, status="booked").exists())
        self.assertIsNone(active_membership(self.m[0]))

    def test_radmir_FR26_no_refund_after_use_or_3_days(self):
        from .services import cancel_membership
        u = self.new_user()
        m = buy_membership(u, self.plan.id, "card")
        GymVisit.objects.create(user=u, membership=m, day=date.today())
        self.assertEqual(self.err(cancel_membership, u, m.id), "CANNOT_REFUND")
        u2 = self.new_user("two@gym.kz")
        m2 = buy_membership(u2, self.plan.id, "card")
        Payment.objects.filter(membership=m2).update(paid_at=timezone.now() - timedelta(days=4))
        self.assertEqual(self.err(cancel_membership, u2, m2.id), "CANNOT_REFUND")
        self.assertEqual(self.err(cancel_membership, self.m[1], m2.id), "NOT_YOURS")

    def test_radmir_FR26_cash_reservation_cancel(self):
        u, desk = self.new_user(), self.new_user("desk@gym.kz", "reception")
        m = buy_membership(u, self.plan.id, "cash")
        self.client.login(username="desk@gym.kz", password="gym12345")
        r = self.client.post(f"/desk/cancel/{m.id}/", {"code": u.profile.code}, follow=True)
        self.assertContains(r, "Reservation cancelled")
        m.refresh_from_db()
        self.assertEqual((m.status, m.payments.get().status), ("cancelled", "cancelled"))
        m2 = buy_membership(u, self.plan.id, "cash")                  # can reserve again later
        self.assertEqual(m2.status, "pending")

    # ---------------- Bakhyt: gamification (FR27)
    def test_bakhyt_FR27_visit_gives_one_flame_per_day(self):
        from . import gamification
        desk = self.new_user("desk@gym.kz", "reception")
        check_in(desk, self.m[0].profile.code)
        check_in(desk, self.m[0].profile.code)                 # came back the same day: no second flame
        self.assertEqual(gamification.total(self.m[0]), 1)

    def test_bakhyt_FR27_weekly_goal_and_streak(self):
        from . import gamification
        u, m = self.m[0], self.m[0].memberships.get()
        Membership.objects.filter(pk=m.pk).update(start_date=date.today() - timedelta(days=30))
        today = date.today()
        this_monday = gamification.monday(today)
        for week in (3, 2, 1):                                 # 3 full weeks before this one
            for d in range(3):
                v = GymVisit.objects.create(user=u, membership=m, day=this_monday - timedelta(days=7 * week) + timedelta(days=d))
                gamification.on_visit(v)
        self.assertEqual(gamification.streak(u, today), 3)    # this week is not over: streak still 3
        self.assertEqual(gamification.total(u), 9 * 1 + 3 * 2)
        self.assertEqual(gamification.level(15)["name"], "Bronze")
        self.assertEqual(gamification.level(0)["name"], "Start")
        # a missed week breaks the streak
        gamification.rebuild(u)
        u.flames.filter(kind="week_goal", day=this_monday - timedelta(days=14)).delete()
        self.assertEqual(gamification.streak(u, today), 1)

    def test_bakhyt_FR27_class_flame_taken_back_on_no_show(self):
        from . import gamification
        t = self.new_user("t1@gym.kz", "trainer")
        Trainer.objects.filter(full_name="Aliya").update(user=t)
        b = book_class(self.m[0], self.soon.id)
        mark_attendance(t, b.id, "attended")
        self.assertEqual(gamification.total(self.m[0]), 1)
        mark_attendance(t, b.id, "no-show")
        self.assertEqual(gamification.total(self.m[0]), 0)

    def test_bakhyt_FR27_season_rating_by_gender(self):
        from . import gamification
        from .models import FlameEvent
        for i, (u, g, pts) in enumerate([(self.m[0], "m", 5), (self.m[1], "f", 7), (self.m[2], "m", 9)]):
            u.profile.gender = g; u.profile.save()
            FlameEvent.objects.create(user=u, kind="visit", amount=pts, day=date.today())
        men = gamification.leaderboard("m")
        self.assertEqual([r["flames"] for r in men], [9, 5])
        self.assertEqual(gamification.my_place(self.m[0]), 2)
        self.assertEqual(gamification.leaderboard("f")[0]["name"], "Member 2.")

    # ---------------- Nizhat: statistics (FR19)
    def test_nizhat_FR19_month_calendar_and_numbers(self):
        from . import stats
        u, m = self.m[0], self.m[0].memberships.get()
        today = timezone.localdate()
        GymVisit.objects.create(user=u, membership=m, day=today)
        b1 = book_class(u, self.soon.id)
        b2 = book_class(self.m[0], self.yoga.id)
        Booking.objects.filter(pk=b1.pk).update(status="attended")
        Booking.objects.filter(pk=b2.pk).update(status="no-show")
        ClassSession.objects.filter(pk=self.yoga.pk).update(start_time=timezone.now() - timedelta(minutes=5))
        n = stats.month_numbers(u, today.year, today.month)
        self.assertEqual((n["visits"], n["classes"], n["noshows"], n["rate"]), (1, 1, 1, 50))
        cells = [c for w in stats.month_calendar(u, today.year, today.month) for c in w]
        cell = next(c for c in cells if c["day"] == today)
        self.assertTrue(cell["gym"] and cell["cls"] and cell["today"])
        self.assertTrue(all(len(w) == 7 for w in stats.month_calendar(u, today.year, today.month)))

    def test_nizhat_FR19_weeks_chart_and_weight_history(self):
        from . import stats
        u, m = self.m[0], self.m[0].memberships.get()
        GymVisit.objects.create(user=u, membership=m, day=timezone.localdate())
        bars = stats.weeks_chart(u)
        self.assertEqual(len(bars), 12)
        self.assertEqual(bars[-1]["value"], 1)
        self.client.login(username="m1@gym.kz", password="gym12345")
        self.client.post("/profile/", {"full_name": "Member 1", "weight_kg": "80.5"})
        self.client.post("/profile/", {"full_name": "Member 1", "weight_kg": "79"})       # same day: updated
        self.assertEqual(list(u.weights.values_list("weight_kg", flat=True)), [79])

    def test_nizhat_FR19_club_dashboard_numbers(self):
        from . import stats
        desk = self.new_user("desk@gym.kz", "reception")
        for u in self.m[:3]:
            check_in(desk, u.profile.code)
        d = stats.club_dashboard()
        self.assertEqual(d["visits"][-1]["value"], 3)
        self.assertEqual(d["visits_total"], 3)
        self.assertEqual(d["active_members"], 5)

    # ---------------- Radmir: new app design + PWA (FR20)
    def test_radmir_FR20_pwa_files(self):
        r = self.client.get("/manifest.webmanifest")
        self.assertEqual(r["Content-Type"], "application/manifest+json")
        self.assertEqual(r.json()["display"], "standalone")
        r = self.client.get("/sw.js")
        self.assertEqual(r["Service-Worker-Allowed"], "/")
        self.assertContains(r, "caches.open")
        self.assertEqual(self.client.get("/offline/").status_code, 200)
        self.assertContains(self.client.get("/"), 'rel="manifest"')

    def test_radmir_FR20_member_tabs(self):
        self.client.login(username="m1@gym.kz", password="gym12345")
        r = self.client.post("/login/", {"email": "m1@gym.kz", "password": "gym12345"})
        self.assertRedirects(r, "/home/")
        for url in ("/home/", "/flames/", "/flames/?g=f", "/profile/?tab=stats", "/profile/?tab=membership",
                    "/profile/?tab=edit", "/profile/?tab=stats&y=2026&m=1"):
            self.assertEqual(self.client.get(url).status_code, 200, url)
        self.assertContains(self.client.get("/home/"), "QUAT Burn")
        self.assertContains(self.client.get("/profile/"), 'class="calendar"')

    def test_nizhat_FR19_dashboard_page(self):
        User.objects.create_superuser("admin", "a@a.kz", "admin12345")
        desk = self.new_user("desk@gym.kz", "reception")
        check_in(desk, self.m[0].profile.code)
        self.client.login(username="admin", password="admin12345")
        r = self.client.get("/report/")
        self.assertContains(r, "Gym visits per day")
        self.assertContains(r, "Season winners")
        self.client.get("/lang/ru/")
        self.assertContains(self.client.get("/report/"), "Заполняемость")

    # ---------------- Radmir + Askhat: AI coach (FR21)
    def test_radmir_FR21_plan_from_research_table(self):
        from . import ai_coach
        from .ai_prompts import load_exercises
        ids = {e["name"]["en"]: e for e in load_exercises()["exercises"]}
        p = self.m[0].profile
        p.goal = "muscle"; p.save()
        plan = ai_coach.build_plan(p, "en", visits=10)
        self.assertEqual([d["key"] for d in plan["days"]], ["push", "pull", "legs"])
        names = [e["name"] for d in plan["days"] for e in d["items"]]
        self.assertEqual(len(names), len(set(names)))                     # no exercise twice
        self.assertTrue(all(n in ids for n in names))                     # only from the table
        self.assertIn("Barbell bench press", names)
        beginner = ai_coach.build_plan(p, "ru", visits=0)
        self.assertTrue(beginner["beginner"])
        self.assertFalse(any(ids_ru["equipment"] == "barbell" for ids_ru in load_exercises()["exercises"]
                             if ids_ru["name"]["ru"] in [e["name"] for d in beginner["days"] for e in d["items"]]))
        p.goal = "lose"; p.save()
        lose = ai_coach.build_plan(p, "en", visits=10)
        self.assertTrue(all(d["items"][-1]["group"] == "cardio" for d in lose["days"]))

    def test_radmir_FR21_ai_answer_saved_and_limited(self):
        import json
        import os
        from unittest import mock
        from . import ai_coach
        os.environ["ANTHROPIC_API_KEY"] = "test-key"
        try:
            class Fake:
                def __enter__(self): return self
                def __exit__(self, *a): return False
                def read(self): return json.dumps({"content": [{"type": "text", "text": "Day 1: Push-ups 3 x 12"}]}).encode()
            with mock.patch("urllib.request.urlopen", return_value=Fake()) as call:
                # week 14: the Workouts page changed (Askhat), the coach is checked directly
                for i in range(3):
                    ai_coach.ask_ai(self.m[0], "en", 0)
                with self.assertRaisesRegex(RuntimeError, "Daily limit reached"):
                    ai_coach.ask_ai(self.m[0], "en", 0)
                self.assertEqual(call.call_count, 3)
                sent = json.loads(call.call_args[0][0].data)
                self.assertIn("Use ONLY exercises from the EXERCISES list", sent["system"])
            self.assertEqual(self.m[0].ai_advice.count(), 3)
        finally:
            del os.environ["ANTHROPIC_API_KEY"]

    def test_radmir_FR21_without_key_plan_still_shown(self):
        self.client.login(username="m1@gym.kz", password="gym12345")
        r = self.client.get("/workouts/")
        self.assertContains(r, "Start workout")               # week 14: workout of the day without AI
        self.assertContains(r, 'class="exlist')


    # ---------------- Askhat: Kazakh and Chinese (FR-16, week 13)
    def test_askhat_FR16_kazakh_and_chinese(self):
        self.client.get("/lang/kk/")
        r = self.client.get("/")
        self.assertContains(r, "Клубқа кіру")
        self.assertContains(r, 'lang="kk"')
        self.client.get("/lang/zh/")
        self.assertContains(self.client.get("/"), "加入健身房")
        r = self.client.post("/login/", {"email": "m1@gym.kz", "password": "wrong"})
        self.assertContains(r, "邮箱或密码错误")
        self.client.get("/lang/xx/")                         # unknown code -> English
        self.assertContains(self.client.get("/"), "Join the gym")

    def test_askhat_FR16_search_in_kazakh_and_chinese(self):
        self.assertContains(self.client.get("/", {"q": "瑜伽"}), "Yoga")
        self.client.get("/lang/kk/")
        r = self.client.get("/", {"q": "йога"})
        self.assertContains(r, "Йога")

    def test_askhat_FR16_all_dictionaries_have_the_same_texts(self):
        from .i18n import KK, RU, RULES, RULES_KK, RULES_ZH, ZH
        self.assertEqual(set(RU), set(KK))
        self.assertEqual(set(RU), set(ZH))
        self.assertEqual(len(RULES), len(RULES_KK))
        self.assertEqual(len(RULES), len(RULES_ZH))


    # ---------------- Radmir: one tab bar for every page of a role (bug: /staff/ showed the guest bar)
    def test_radmir_FR20_same_tab_bar_on_every_page(self):
        import re
        User.objects.create_superuser("admin", "a@a.kz", "admin12345")
        self.client.login(username="admin", password="admin12345")
        bars = set()
        for url in ("/report/", "/staff/", "/staff/?role=trainer", "/desk/", "/trainer/", "/", "/password/"):
            html = self.client.get(url).content.decode()
            bar = re.search(r'<nav class="tabbar.*?</nav>', html, re.S).group(0)
            bars.add(tuple(re.findall(r'href="([^"]+)"', bar)))
            self.assertNotIn("/login/", bar, url)
        self.assertEqual(len(bars), 1)                        # the same tabs everywhere
        self.client.login(username="m1@gym.kz", password="gym12345")
        html = self.client.get("/flames/").content.decode()
        self.assertIn('aria-current="page"', re.search(r'<nav class="tabbar.*?</nav>', html, re.S).group(0))

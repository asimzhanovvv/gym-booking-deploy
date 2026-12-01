"""
Week 14 tests · Nizhat (Testing, Analytics & Integration) + the author of each feature
Run:  python manage.py test booking -v 2      (this file and booking/tests.py)
Each test name starts with the owner and the requirement ID (FR28-FR35, docs/askhat_requirements.md).
"""
from datetime import date, timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone

from .models import ClassSession, Membership, MembershipPlan, Trainer
from .services import BookingError, register_member


class Base(TestCase):
    def setUp(self):
        self.plan = MembershipPlan.objects.create(name="Monthly", price=15000, duration_days=30)
        self.trainer = Trainer.objects.create(full_name="Aliya")
        now = timezone.now()
        self.yoga = ClassSession.objects.create(trainer=self.trainer, class_name="Yoga", room="Hall A",
                                                start_time=now + timedelta(days=2), capacity=3)
        self.m = [self.member(i) for i in range(1, 4)]

    def member(self, i, active=True):
        u = register_member(f"Member {i}", f"m{i}@gym.kz", "gym12345", gender="m", height_cm=180, weight_kg=80,
                            goal="muscle")
        if active:
            Membership.objects.create(user=u, plan=self.plan, status="active", start_date=date.today(),
                                      end_date=date.today() + timedelta(days=30))
        return u

    def new_user(self, email="new@gym.kz", role="member", name="New User"):
        u = register_member(name, email, "gym12345")
        u.profile.role = role
        u.profile.save()
        return u

    def admin(self):
        User.objects.create_superuser("admin", "admin@gym.kz", "admin12345")
        self.client.login(username="admin", password="admin12345")

    def err(self, fn, *a, **kw):
        with self.assertRaises(BookingError) as c:
            fn(*a, **kw)
        return c.exception.code


class Week14Tests(Base):
    # ---------------- Radmir: language is not lost, light theme (FR28)
    def test_radmir_FR28_language_survives_logout_and_login(self):
        self.client.login(username="m1@gym.kz", password="gym12345")
        self.client.get("/lang/ru/")
        self.assertEqual(User.objects.get(username="m1@gym.kz").profile.lang, "ru")
        self.client.get("/logout/")                                 # the session is cleared here
        self.assertContains(self.client.get("/"), "Вступить в клуб")  # the cookie keeps Russian
        self.client.post("/login/", {"email": "m1@gym.kz", "password": "gym12345"})
        self.assertContains(self.client.get("/home/"), "Профиль")

    def test_radmir_FR28_new_device_takes_language_of_the_account(self):
        p = self.m[0].profile
        p.lang = "kk"; p.save()
        self.client.post("/login/", {"email": "m1@gym.kz", "password": "gym12345"})   # no cookie = new phone
        self.assertEqual(self.client.cookies["lang"].value, "kk")
        self.assertContains(self.client.get("/home/"), 'lang="kk"')

    def test_radmir_FR28_theme_switch(self):
        self.assertContains(self.client.get("/"), 'data-theme="dark"')
        r = self.client.get("/theme/light/", HTTP_REFERER="http://testserver/plans/")
        self.assertEqual(r.url, "http://testserver/plans/")
        self.assertContains(self.client.get("/"), 'data-theme="light"')
        self.client.get("/theme/auto/")
        self.assertContains(self.client.get("/"), 'data-theme="auto"')
        self.client.get("/theme/purple/")                            # unknown -> dark
        self.assertContains(self.client.get("/"), 'data-theme="dark"')
        self.client.get("/lang/ru/")
        self.assertContains(self.client.get("/"), "Светлая")

    # ---------------- Ruslan: classes and trainers managed by the admin (FR29)
    def class_data(self, **kw):
        start = timezone.localtime() + timedelta(days=3)
        data = {"class_name": "Boxing", "room": "Hall B", "day": start.date().isoformat(), "time": "18:00",
                "duration_min": "60", "capacity": "10", "trainer": str(self.trainer.id), "repeat": "1"}
        data.update(kw)
        return data

    def test_ruslan_FR29_admin_creates_class_every_week_with_co_trainer(self):
        dan = Trainer.objects.create(full_name="Daniyar")
        self.admin()
        r = self.client.post("/classes/", {**self.class_data(repeat="4"), "co_trainers": [dan.id]}, follow=True)
        self.assertContains(r, "Saved: 4 classes.")
        boxing = ClassSession.objects.filter(class_name="Boxing").order_by("start_time")
        self.assertEqual(boxing.count(), 4)
        self.assertEqual((boxing[1].start_time - boxing[0].start_time).days, 7)
        self.assertEqual(boxing[0].trainers_label(), "Aliya + Daniyar")
        self.assertContains(self.client.get("/"), "Aliya + Daniyar")         # the schedule shows both trainers

    def test_ruslan_FR29_trainer_and_hall_cannot_be_busy_twice(self):
        self.admin()
        self.client.post("/classes/", self.class_data())
        r = self.client.post("/classes/", self.class_data(time="18:30", room="Hall C"), follow=True)
        self.assertContains(r, "Aliya already has Boxing")
        other = Trainer.objects.create(full_name="Daniyar")
        r = self.client.post("/classes/", self.class_data(time="18:30", trainer=str(other.id)), follow=True)
        self.assertContains(r, "Hall B is taken by Boxing")
        self.assertEqual(ClassSession.objects.filter(class_name="Boxing").count(), 1)

    def test_ruslan_FR29_change_trainer_notifies_members_and_trainers(self):
        from .services import book_class
        dan_user = self.new_user("dan@gym.kz", "trainer", "Daniyar Seitov")
        dan = Trainer.objects.create(full_name="Daniyar Seitov", user=dan_user)
        book_class(self.m[0], self.yoga.id)
        self.admin()
        local = timezone.localtime(self.yoga.start_time)
        r = self.client.post(f"/classes/{self.yoga.id}/", {
            "class_name": "Yoga", "room": "Hall A", "day": local.date().isoformat(), "time": f"{local:%H:%M}",
            "duration_min": "60", "capacity": "3", "trainer": str(dan.id)}, follow=True)
        self.assertContains(r, "Class saved.")
        self.yoga.refresh_from_db()
        self.assertEqual(self.yoga.trainer, dan)
        self.assertTrue(self.m[0].notifications.filter(text__contains="trainer: Daniyar Seitov").exists())
        self.assertTrue(dan_user.notifications.filter(text__startswith="New class for you: Yoga").exists())
        self.client.login(username="dan@gym.kz", password="gym12345")
        self.assertContains(self.client.get("/trainer/"), "Yoga")           # the new trainer sees the class

    def test_ruslan_FR29_capacity_rules_and_waiting_list(self):
        from .services import book_class, join_waitlist, save_class
        for u in self.m:
            book_class(u, self.yoga.id)
        extra = self.member(9)
        join_waitlist(extra, self.yoga.id)
        admin = User.objects.create_superuser("admin", "admin@gym.kz", "admin12345")
        data = {"class_name": "Yoga", "room": "Hall A", "start_time": self.yoga.start_time, "duration_min": 60,
                "trainer": self.trainer.id, "capacity": 2}
        self.assertEqual(self.err(save_class, admin, data, self.yoga.id), "CAPACITY_BELOW_BOOKED")
        save_class(admin, {**data, "capacity": 4}, self.yoga.id)
        self.assertTrue(extra.bookings.filter(session=self.yoga, status="booked").exists())   # queue got the place

    def test_ruslan_FR29_cancel_class(self):
        from .services import book_class
        book_class(self.m[0], self.yoga.id)
        self.admin()
        r = self.client.post(f"/classes/{self.yoga.id}/", {"action": "cancel", "reason": "The trainer is ill"}, follow=True)
        self.assertContains(r, "Class cancelled.")
        self.assertEqual(self.m[0].bookings.get().status, "cancelled")
        self.assertTrue(self.m[0].notifications.filter(text__contains="is cancelled. The trainer is ill").exists())
        self.assertNotContains(self.client.get("/"), "Yoga")                # not in the schedule any more
        self.assertEqual(self.err(book_class, self.m[1], self.yoga.id), "CLASS_CANCELLED")

    def test_ruslan_FR29_blocked_trainer_classes_go_to_another(self):
        t_user = self.new_user("aliya@gym.kz", "trainer", "Aliya")
        Trainer.objects.filter(pk=self.trainer.pk).update(user=t_user)
        dan = Trainer.objects.create(full_name="Daniyar")
        t_user.is_active = False; t_user.save()
        self.admin()
        self.assertContains(self.client.get("/classes/"), "Needs a trainer")
        r = self.client.post("/classes/reassign/", {"from": self.trainer.id, "to": dan.id}, follow=True)
        self.assertContains(r, "Moved: 1 classes.")
        self.yoga.refresh_from_db()
        self.assertEqual(self.yoga.trainer, dan)
        self.assertNotContains(self.client.get("/classes/"), "Needs a trainer")

    def test_ruslan_FR29_only_admin_and_translation(self):
        self.client.login(username="m1@gym.kz", password="gym12345")
        self.assertEqual(self.client.get("/classes/").status_code, 403)
        self.admin()
        self.client.get("/lang/ru/")
        r = self.client.get("/classes/")
        self.assertContains(r, "Новое занятие")
        self.assertContains(self.client.get(f"/classes/{self.yoga.id}/"), "Отменить занятие")

    # ---------------- Bakhyt: QR pass with a signature, scanners, turnstile (FR30)
    def test_bakhyt_FR30_pass_shows_signed_qr(self):
        from .passcode import qr_payload, read_scan
        p = self.m[0].profile
        payload = qr_payload(p)
        self.assertTrue(payload.startswith(f"QUAT1.{p.code}."))
        self.assertEqual(read_scan(payload), (p.code, True))
        with self.assertRaises(ValueError):
            read_scan(payload[:-2] + "AA")                                  # fake signature
        self.client.login(username="m1@gym.kz", password="gym12345")
        r = self.client.get("/pass/")
        self.assertContains(r, 'class="qr"')
        self.assertContains(r, p.code)

    def test_bakhyt_FR30_gate_green_and_red(self):
        from .models import GymVisit, ScanLog
        from .passcode import qr_payload
        gate = self.new_user("gate@gym.kz", "gate", "Gate Tablet")
        self.client.login(username="gate@gym.kz", password="gym12345")
        self.assertRedirects(self.client.post("/login/", {"email": "gate@gym.kz", "password": "gym12345"}), "/gate/",
                             fetch_redirect_response=False)
        self.assertContains(self.client.get("/gate/"), "Scan your QR code")
        r = self.client.post("/gate/check/", {"code": qr_payload(self.m[0].profile)}).json()
        self.assertTrue(r["ok"])
        self.assertEqual(r["detail"], "Visit counted")
        self.assertTrue(GymVisit.objects.filter(user=self.m[0]).exists())     # the day of the membership is used
        self.assertFalse(self.client.post("/gate/check/", {"code": self.m[0].profile.code}).json()["ok"])   # digits only: no
        no_plan = self.member(7, active=False)
        r = self.client.post("/gate/check/", {"code": qr_payload(no_plan.profile)}).json()
        self.assertFalse(r["ok"])
        self.assertEqual(r["title"], "No active membership. Entry is not allowed")
        self.assertEqual(ScanLog.objects.filter(place="gate", ok=False).count(), 2)
        self.assertEqual(self.client.get("/desk/").status_code, 403)           # the tablet opens only the gate

    def test_bakhyt_FR30_scan_marks_class_and_new_qr_stops_old(self):
        from .models import Booking
        from .passcode import qr_payload
        from .services import reissue_pass
        boxing = ClassSession.objects.create(trainer=self.trainer, class_name="Boxing",
                                             start_time=timezone.now() + timedelta(minutes=30), capacity=5)
        b = Booking.objects.create(user=self.m[0], session=boxing)
        old = qr_payload(self.m[0].profile)
        self.new_user("desk@gym.kz", "reception", "Front Desk")
        self.client.login(username="desk@gym.kz", password="gym12345")
        r = self.client.post("/desk/checkin/", {"code": old}, follow=True)      # camera at the front desk
        self.assertContains(r, "Visit counted for today")
        b.refresh_from_db()
        self.assertEqual(b.status, "attended")
        reissue_pass(self.m[0])
        self.m[0].profile.refresh_from_db()
        r = self.client.post("/desk/checkin/", {"code": old}, follow=True)
        self.assertContains(r, "This QR code is not valid")
        r = self.client.post("/gate/check/", {"code": qr_payload(self.m[0].profile)}).json()
        self.assertTrue(r["ok"])
        self.assertEqual(r["detail"], "Already counted today")

    def test_bakhyt_FR30_gate_answer_is_translated(self):
        from .passcode import qr_payload
        self.new_user("gate@gym.kz", "gate", "Gate Tablet")
        self.client.login(username="gate@gym.kz", password="gym12345")
        self.client.get("/lang/ru/")
        r = self.client.post("/gate/check/", {"code": qr_payload(self.m[0].profile)}).json()
        self.assertTrue(r["title"].startswith("Добро пожаловать, "))
        self.assertEqual(r["detail"], "Посещение засчитано")

    # ---------------- Radmir: trainer sees who is in the gym by the scan (FR35)
    def test_radmir_FR35_trainer_sees_scanned_people_at_once(self):
        from .models import Booking
        from .services import check_in
        t_user = self.new_user("aliya@gym.kz", "trainer", "Aliya")
        Trainer.objects.filter(pk=self.trainer.pk).update(user=t_user)
        evening = ClassSession.objects.create(trainer=self.trainer, class_name="Stretching", capacity=5,
                                              start_time=timezone.now() + timedelta(hours=5))
        for u in self.m[:2]:
            Booking.objects.create(user=u, session=evening)
        desk = self.new_user("desk@gym.kz", "reception", "Front Desk")
        check_in(desk, self.m[0].profile.code)              # 5 hours before the class: status is still "booked"
        self.client.login(username="aliya@gym.kz", password="gym12345")
        r = self.client.get("/trainer/")
        self.assertContains(r, "In the gym · scan")
        self.assertContains(r, "Not in the gym yet")
        self.assertContains(r, "of 2 in the gym")
        self.assertContains(r, "My classes")

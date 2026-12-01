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


    ALLOWED = {"English", "QUAT", "Email", "EN", "RU", "BIS", "Aliya", "Monthly", "Yoga", "Member"}

    def untranslated(self, urls, lang):
        """Texts on the pages that are still in English (same idea as Askhat's week 13 test)."""
        import re
        self.client.get(f"/lang/{lang}/")
        left = set()
        for url in urls:
            html = self.client.get(url).content.decode()
            html = re.sub(r"<script.*?</script>|<svg.*?</svg>", "", html, flags=re.S)
            for text in re.findall(r">([^<>]+)<|placeholder=\"([^\"]+)\"", html):
                for part in " ".join(text).split(" · "):
                    part = part.strip()
                    if (re.search(r"[A-Za-z]{3,}", re.sub(r"iPhone|Android|QUAT|free-exercise-db|AI|QR", "", part))
                            and part not in self.ALLOWED and "@" not in part):
                        left.add((url, part))
        return left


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
        from .passcode import pass_seed, qr_payload, read_scan
        p = self.m[0].profile
        payload = qr_payload(p)
        self.assertTrue(payload.startswith(f"QUAT2.{p.code}."))
        self.assertEqual(read_scan(payload), (p.code, True))
        with self.assertRaises(ValueError):
            read_scan(payload[:-2] + "AA")                                  # fake signature
        self.client.login(username="m1@gym.kz", password="gym12345")
        r = self.client.get("/pass/")
        self.assertContains(r, 'class="qr"')
        self.assertContains(r, p.code)
        self.assertContains(r, f'data-seed="{pass_seed(p).hex()}"')           # the phone makes the next codes itself
        self.assertContains(r, "pass.js")

    def test_bakhyt_FR30_dynamic_qr_expires_and_opens_the_gate_once(self):
        from .models import ScanLog
        from .passcode import OLD_PREFIX, STEP, qr_payload, read_scan, window_now
        p = self.m[0].profile
        now = window_now()
        self.assertEqual(read_scan(qr_payload(p, now - 2))[1], True)           # about a minute: still fine
        with self.assertRaisesRegex(ValueError, "expired"):
            read_scan(qr_payload(p, now - 4))                                # 2 minutes old: screenshot
        with self.assertRaisesRegex(ValueError, "expired"):
            read_scan(qr_payload(p, now + 5))
        self.assertEqual(STEP, 30)
        with self.assertRaisesRegex(ValueError, "old"):
            read_scan(f"{OLD_PREFIX}.{p.code}.ABCDEFGHIJKL")                    # fixed QR of the first version
        self.new_user("gate@gym.kz", "gate", "Gate Tablet")
        self.client.login(username="gate@gym.kz", password="gym12345")
        code = qr_payload(p)
        self.assertTrue(self.client.post("/gate/check/", {"code": code}).json()["ok"])
        r = self.client.post("/gate/check/", {"code": code}).json()              # the same code again: photo
        self.assertFalse(r["ok"])
        self.assertEqual(r["title"], "This QR code was already used")
        r = self.client.post("/gate/check/", {"code": qr_payload(p, now - 4)}).json()
        self.assertFalse(r["ok"])
        self.assertEqual(r["title"], "QR code is out of date")
        self.assertEqual(ScanLog.objects.filter(result="OLD_QR").count(), 1)
        self.assertTrue(self.client.post("/gate/check/", {"code": qr_payload(p, now + 1)}).json()["ok"])   # next code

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
        # fixed time 10:00 local, so the class at +5 hours is always on the same day
        from unittest import mock
        ten = timezone.localtime().replace(hour=10, minute=0, second=0, microsecond=0)
        with mock.patch("django.utils.timezone.now", return_value=ten):
            self._trainer_sees_scanned_people()

    def _trainer_sees_scanned_people(self):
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

    # ---------------- Askhat: exercise library and favorites (FR31)
    def test_askhat_FR31_library_has_all_exercises_with_photo_and_description(self):
        from .ai_prompts import load_exercises
        from pathlib import Path
        rows = load_exercises()["exercises"]
        self.assertEqual(len(rows), 45)
        static = Path(__file__).resolve().parent / "static" / "booking" / "ex"
        for e in rows:
            self.assertTrue((static / e["photo"]).exists(), e["id"])
            self.assertEqual(set(e["desc"]), {"en", "ru", "kk", "zh"}, e["id"])
            self.assertTrue(e["muscles"], e["id"])
        self.client.login(username="m1@gym.kz", password="gym12345")
        r = self.client.get("/workouts/exercises/")
        self.assertEqual(r.content.decode().count('class="excard"'), 45)
        self.assertContains(r, "/static/booking/ex/back_squat.webp")

    def test_askhat_FR31_favorite_toggle_and_more_often_in_workout(self):
        from . import workout_plan as wp
        self.client.login(username="m1@gym.kz", password="gym12345")
        r = self.client.post("/workouts/favorite/leg_extension/", HTTP_X_REQUESTED_WITH="fetch")
        self.assertEqual(r.json(), {"ok": True, "fav": True})
        self.assertEqual(self.client.post("/workouts/favorite/nope/", HTTP_X_REQUESTED_WITH="fetch").status_code, 404)
        p = wp.scores(self.m[0], "muscle")
        self.m[0].favorites.all().delete()
        self.assertGreater(p["leg_extension"] - wp.scores(self.m[0], "muscle")["leg_extension"], 7)

    # ---------------- Askhat: personal workout of the day, program, rating (FR32)
    def test_askhat_FR32_program_recommendation(self):
        from .workout_plan import recommend_split
        self.assertEqual([recommend_split(d) for d in (2, 3, 4, 5, 6)], ["full", "full", "upper_lower", "ppl", "ppl"])
        self.client.login(username="m1@gym.kz", password="gym12345")
        self.assertContains(self.client.get("/workouts/program/?days=5"), "Push / pull / legs")
        self.client.post("/workouts/program/", {"days": "4", "split": "upper_lower"})
        p = self.m[0].program
        self.assertEqual((p.days_per_week, p.split), (4, "upper_lower"))
        self.assertContains(self.client.get("/workouts/"), "Upper body")

    def test_askhat_FR32_start_tick_finish_and_next_day_is_different(self):
        from . import workout_plan as wp
        self.client.login(username="m1@gym.kz", password="gym12345")
        self.assertContains(self.client.get("/workouts/"), "Full body A")
        w = self.m[0].workouts.get()
        first = [i["id"] for i in w.items]
        self.assertEqual(len(first), len(set(first)))
        self.assertTrue(all(wp.exercises_by_id()[i]["equipment"] != "barbell" for i in first))   # beginner: no barbell
        self.client.post(f"/workouts/{w.id}/start/")
        r = self.client.post(f"/workouts/{w.id}/item/", {"i": "0"}, HTTP_X_REQUESTED_WITH="fetch")
        self.assertEqual(r.json()["done"], 1)
        r = self.client.post(f"/workouts/{w.id}/finish/", {"rating": "9"}, follow=True)
        self.assertContains(r, "Choose from 1 to 5 stars")
        r = self.client.post(f"/workouts/{w.id}/finish/", {"rating": "5", "comment": "great"}, follow=True)
        self.assertContains(r, "Workout done")
        w.refresh_from_db()
        self.assertEqual((w.status, w.rating), ("finished", 5))
        self.assertEqual(wp.next_program_day(self.m[0], wp.get_program(self.m[0])), "full_b")
        nxt = wp.build_day(self.m[0], "full_a")                    # variety: last exercises lose points
        self.assertLess(len(set(first) & {i["id"] for i in nxt}), len(first))

    def test_askhat_FR32_group_classes_suggested_first(self):
        self.client.login(username="m1@gym.kz", password="gym12345")
        r = self.client.get("/workouts/")
        self.assertContains(r, "Try a group class")
        self.assertContains(r, "Yoga")
        r = self.client.post(f"/book/{self.yoga.id}/", {"back": "/workouts/"})
        self.assertRedirects(r, "/workouts/", fetch_redirect_response=False)

    def test_askhat_FR32_training_pages_translated(self):
        from .workout_plan import start_workout, today_workout
        self.client.login(username="m1@gym.kz", password="gym12345")
        start_workout(self.m[0], today_workout(self.m[0]).id)
        urls = ["/", "/my/", "/workouts/", "/workouts/program/", "/workouts/program/?days=5", "/workouts/exercises/"]
        for lang in ("ru", "kk", "zh"):
            with self.subTest(lang=lang):
                self.assertEqual({p for _, p in self.untranslated(urls, lang) if "QUAT" not in p}, set())

    # ---------------- Radmir: AI trainer through OpenRouter, redo 3 times a day with a wish (FR33)
    def fake_ai(self, items, note="Rows instead of the bench."):
        import json
        answer = json.dumps({"items": items, "note": note})

        class Fake:
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def read(self): return json.dumps({"model": "deepseek/deepseek-v4-flash-0731",
                                               "choices": [{"message": {"content": answer}}]}).encode()
        return Fake()

    def test_radmir_FR33_ai_redo_with_wish_only_known_exercises(self):
        import json
        import os
        from unittest import mock
        os.environ["OPENROUTER_API_KEY"] = "test-key"
        try:
            self.client.login(username="m1@gym.kz", password="gym12345")
            self.client.get("/workouts/")
            w = self.m[0].workouts.get()
            items = [{"id": "goblet_squat", "sets": "3 x 12"}, {"id": "db_row", "sets": "3 x 12"},
                     {"id": "push_up", "sets": "3 x 10"}, {"id": "made_up_exercise", "sets": "3 x 10"},
                     {"id": "plank", "sets": "<script>"}]
            with mock.patch("urllib.request.urlopen", return_value=self.fake_ai(items)) as call:
                r = self.client.post(f"/workouts/{w.id}/ai/", {"wish": "The bench press is busy"}, follow=True)
                self.assertContains(r, "QUAT Coach rebuilt your workout.")
                sent = json.loads(call.call_args[0][0].data)
                req = call.call_args[0][0]
                self.assertEqual(req.full_url, "https://openrouter.ai/api/v1/chat/completions")
                self.assertEqual(req.headers["Authorization"], "Bearer test-key")
                self.assertTrue(sent["model"].startswith("deepseek/"))
                self.assertIn("WISH FOR TODAY: The bench press is busy", sent["messages"][1]["content"])
                self.assertIn("Use ONLY exercise ids", sent["messages"][0]["content"])
            w.refresh_from_db()
            self.assertEqual([i["id"] for i in w.items], ["goblet_squat", "db_row", "push_up", "plank"])   # fake id dropped
            self.assertNotEqual(w.items[3]["sets"], "<script>")                                         # bad sets replaced
            self.assertEqual((w.source, w.note), ("ai", "Rows instead of the bench."))
            self.assertContains(self.client.get("/workouts/"), "Made by QUAT Coach")
        finally:
            del os.environ["OPENROUTER_API_KEY"]

    def test_radmir_FR33_wish_no_barbell_is_checked_by_code(self):
        """The AI ignored "штанги нету" and gave the deadlift: now the code removes it before and after the AI."""
        import json
        import os
        from unittest import mock
        from . import ai_coach
        from .wish import excluded_by_wish
        from .workout_plan import today_workout
        banned, _ = excluded_by_wish("Тут штанги нету")
        self.assertTrue({"deadlift", "barbell_row", "back_squat", "romanian_deadlift"} <= banned)
        self.assertFalse(banned & {"db_row", "goblet_squat", "lat_pulldown"})
        self.assertEqual(excluded_by_wish("становая занята")[0], {"deadlift"})
        self.assertEqual(excluded_by_wish("жим штанги лёжа занят")[0], {"bench_press"})   # only this one
        self.assertEqual(excluded_by_wish("хочу со штангой")[0], set())
        self.assertIn("jump_rope", excluded_by_wish("без прыжков")[0])
        self.assertIn("walking_lunge", excluded_by_wish("knee hurts a bit")[0])
        os.environ["OPENROUTER_API_KEY"] = "test-key"
        try:
            w = today_workout(self.m[0])
            items = [{"id": x, "sets": "3 x 8"} for x in ("deadlift", "barbell_row", "db_row", "lat_pulldown")]
            with mock.patch("urllib.request.urlopen", return_value=self.fake_ai(items)) as call:
                ai_coach.redo_workout(self.m[0], w, "ru", "штанги нету")
                prompt = json.loads(call.call_args[0][0].data)["messages"][1]["content"]
            exercises = prompt.split("EXERCISES")[1]
            self.assertNotIn("deadlift |", exercises)                       # the AI does not even see it
            self.assertIn("FORBIDDEN TODAY", prompt)
            w.refresh_from_db()
            ids = [i["id"] for i in w.items]
            self.assertNotIn("deadlift", ids)                               # careless answer: thrown away
            self.assertNotIn("barbell_row", ids)
            self.assertGreaterEqual(len(ids), 4)                            # filled from our table
            data = {e["id"]: e for e in ai_coach.load_exercises()["exercises"]}
            self.assertFalse([i for i in ids if data[i]["equipment"] == "barbell"])
        finally:
            del os.environ["OPENROUTER_API_KEY"]

    def test_radmir_FR33_three_redos_a_day_and_errors(self):
        import os
        from unittest import mock
        from . import ai_coach
        from .workout_plan import today_workout
        os.environ["OPENROUTER_API_KEY"] = "test-key"
        try:
            w = today_workout(self.m[0])
            items = [{"id": x, "sets": "3 x 10"} for x in ("goblet_squat", "db_row", "push_up", "plank")]
            with mock.patch("urllib.request.urlopen", return_value=self.fake_ai(items)):
                for _ in range(3):
                    ai_coach.redo_workout(self.m[0], w, "ru", "")
                with self.assertRaisesRegex(RuntimeError, "Daily limit reached"):
                    ai_coach.redo_workout(self.m[0], w, "ru", "")
            self.m[0].ai_advice.all().delete()
            with mock.patch("urllib.request.urlopen", return_value=self.fake_ai([{"id": "plank"}])):
                with self.assertRaisesRegex(RuntimeError, "AI is not available now"):     # too few exercises
                    ai_coach.redo_workout(self.m[0], w, "en", "")
            with mock.patch("urllib.request.urlopen", side_effect=OSError("no internet")):
                with self.assertRaisesRegex(RuntimeError, "AI is not available now"):
                    ai_coach.redo_workout(self.m[0], w, "en", "")
        finally:
            del os.environ["OPENROUTER_API_KEY"]

    def test_radmir_FR33_without_key_another_variant(self):
        from .workout_plan import today_workout
        w = today_workout(self.m[0])
        before = {i["id"] for i in w.items}
        self.client.login(username="m1@gym.kz", password="gym12345")
        self.client.post(f"/workouts/{w.id}/ai/", {"wish": "anything"})
        w.refresh_from_db()
        self.assertEqual(w.source, "plan")
        self.assertLess(len(before & {i["id"] for i in w.items}), len(before))
        self.assertContains(self.client.get("/workouts/"), "AI is not connected on this server yet")

    # ---------------- Nizhat: live class ring, quotes, rating, trainer statistics, month report (FR34)
    def test_nizhat_FR34_live_ring_after_scan_and_100_quotes(self):
        from .class_live import quotes, quotes_for
        from .models import Booking
        from .services import check_in
        self.assertEqual(len(quotes()), 100)
        self.assertTrue(all(set(q) == {"en", "ru", "kk", "zh"} for q in quotes()))
        self.assertEqual(quotes_for("ru", 5), quotes_for("ru", 5))                 # same order for one class
        now = timezone.now()
        live = ClassSession.objects.create(trainer=self.trainer, class_name="Boxing", capacity=5,
                                           start_time=now - timedelta(minutes=10), duration_min=60)
        Booking.objects.create(user=self.m[0], session=live)
        self.client.login(username="m1@gym.kz", password="gym12345")
        self.assertNotContains(self.client.get("/my/"), 'id="live"')              # booked, but not in the gym
        check_in(self.new_user("desk@gym.kz", "reception", "Desk"), self.m[0].profile.code)
        r = self.client.get("/my/")
        self.assertContains(r, 'id="live"')
        self.assertContains(r, "Well done! Keep it up!")
        self.assertContains(r, 'id="quotelist"')

    def test_nizhat_FR34_rate_class_once_and_notification(self):
        from .models import Booking
        past = ClassSession.objects.create(trainer=self.trainer, class_name="Pilates", capacity=5,
                                           start_time=timezone.now() - timedelta(hours=3))
        b = Booking.objects.create(user=self.m[0], session=past, status="attended")
        self.client.login(username="m1@gym.kz", password="gym12345")
        self.assertContains(self.client.get("/my/"), "Rate the class")
        self.assertTrue(self.m[0].notifications.filter(link=f"/my/?rate={b.id}").exists())
        self.client.get("/my/")
        self.assertEqual(self.m[0].notifications.filter(link=f"/my/?rate={b.id}").count(), 1)   # only once
        r = self.client.post(f"/my/rate/{b.id}/", {"stars": "4", "comment": "Nice"}, follow=True)
        self.assertContains(r, "Thank you!")
        r = self.client.post(f"/my/rate/{b.id}/", {"stars": "5"}, follow=True)
        self.assertContains(r, "You already rated this class")
        other = Booking.objects.create(user=self.m[1], session=self.yoga)              # future class
        self.client.login(username="m2@gym.kz", password="gym12345")
        r = self.client.post(f"/my/rate/{other.id}/", {"stars": "5"}, follow=True)
        self.assertContains(r, "You can rate a class after you attended it")

    def make_month(self, name, trainer, fill, stars, queue=0, n=4):
        from .models import Booking, ClassRating, WaitlistEntry
        start = timezone.now() - timedelta(days=10)
        people = [self.member(100 + i) for i in range(fill + queue)]
        for k in range(n):
            s = ClassSession.objects.create(trainer=trainer, class_name=name, capacity=10,
                                            start_time=start - timedelta(hours=k))
            for u in people[:fill]:
                b = Booking.objects.create(user=u, session=s, status="attended")
                ClassRating.objects.create(booking=b, stars=stars)
            for u in people[fill:]:
                WaitlistEntry.objects.create(user=u, session=s, status="expired")
        return people

    def test_nizhat_FR34_month_report_rules(self):
        from .class_live import class_advice, month_report, trainer_advice
        base = {"sessions": 4, "queue": 0, "queue_per_class": 0, "ratings": 10, "show": 90}
        self.assertEqual(class_advice({**base, "fill": 95, "rating": 4.8, "queue": 9, "queue_per_class": 2.2})[0], "add")
        self.assertEqual(class_advice({**base, "fill": 30, "rating": 3.0})[0], "remove")
        self.assertEqual(class_advice({**base, "fill": 30, "rating": 4.5})[0], "change")
        self.assertEqual(class_advice({**base, "fill": 70, "rating": 4.6})[0], "ok")
        self.assertEqual(trainer_advice({**base, "fill": 80, "rating": 4.8})[0], "top")
        self.assertEqual(trainer_advice({**base, "fill": 30, "rating": 3.0})[0], "remove")
        self.assertEqual(trainer_advice({**base, "fill": 70, "rating": 4.0, "show": 40})[0], "change")
        self.make_month("Boxing", self.trainer, 3, 5)
        today = timezone.localdate()
        d = today - timedelta(days=10)
        rep = month_report(d.year, d.month)
        row = [r for r in rep["classes"] if r["name"] == "Boxing"][0]
        self.assertEqual((row["sessions"], row["fill"], row["rating"]), (4, 30, 5.0))
        self.assertEqual(row["verdict"], "change")                                 # 30% full: low demand
        self.admin()
        r = self.client.get(f"/report/month/?y={d.year}&m={d.month}")
        self.assertContains(r, "Change or remove")
        self.assertContains(r, "Boxing")
        self.client.get("/report/")
        prev = today.replace(day=1) - timedelta(days=1)
        self.assertTrue(User.objects.get(username="admin").notifications
                        .filter(link=f"/report/month/?y={prev.year}&m={prev.month}").exists())

    def test_nizhat_FR34_trainer_sees_own_rating_trend_and_advice(self):
        t_user = self.new_user("aliya@gym.kz", "trainer", "Aliya")
        Trainer.objects.filter(pk=self.trainer.pk).update(user=t_user)
        self.make_month("Yoga", self.trainer, 8, 5, n=2)
        from .models import ClassRating
        ClassRating.objects.filter().update(comment="Best yoga ever")
        self.client.login(username="aliya@gym.kz", password="gym12345")
        r = self.client.get("/profile/")
        self.assertContains(r, "Advice for you")
        self.assertContains(r, "Great work! Members love your classes.")
        self.assertContains(r, "Best yoga ever")
        self.assertContains(r, "Rating by week")

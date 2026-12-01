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

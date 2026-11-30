"""python manage.py seed  ->  fresh test data (password for all test users: gym12345)"""
from datetime import date, timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

import random

from booking import gamification
from booking.models import (AiAdvice, Booking, ClassRating, ClassSession, FavoriteExercise, FlameEvent, GymVisit,
                            LoginAttempt, Membership, MembershipPlan, Notification, Payment, ScanLog, Trainer,
                            TrainingProgram, WaitlistEntry, WeightLog, WorkoutSession)
from booking.services import buy_membership, create_staff, join_waitlist, register_member


# week 13: real looking names (odd = men, even = women) so the flames rating reads like a real club
NAMES = ["Arman Bekov", "Aruzhan Nurlanova", "Daulet Sadykov", "Dana Ismailova", "Nursultan Abenov",
         "Aigerim Tulegenova", "Timur Kassymov", "Madina Zhaksybekova", "Yerlan Omarov", "Kamila Akhmetova",
         "Alikhan Serikov", "Zarina Utegenova", "Bekzat Mukhanov", "Asel Karimova", "Ruslan Zhumabayev",
         "Saltanat Bekova", "Askar Dzhaksybekov", "Malika Rakhimova", "Daniyar Kenzhebekov", "Aliya Sultanova"]


class Command(BaseCommand):
    help = "Create test data"

    def staff(self, name, email, role):
        u = register_member(name, email, "gym12345")
        u.profile.role = role
        u.profile.save()
        return u

    def handle(self, *args, **opts):
        for model in (FlameEvent, WaitlistEntry, Notification, AiAdvice, WeightLog, LoginAttempt,      # week 14 below
                      ClassRating, ScanLog, FavoriteExercise, WorkoutSession, TrainingProgram):
            model.objects.all().delete()
        GymVisit.objects.all().delete(); Booking.objects.all().delete(); Payment.objects.all().delete()
        Membership.objects.all().delete(); ClassSession.objects.all().delete(); Trainer.objects.all().delete()
        MembershipPlan.objects.all().delete(); User.objects.all().delete()

        monthly = MembershipPlan.objects.create(name="Monthly unlimited", price=15000, duration_days=30)
        v12 = MembershipPlan.objects.create(name="12 visits", price=10000, duration_days=30, visits_limit=12)
        MembershipPlan.objects.create(name="Year unlimited", price=150000, duration_days=365)

        aliya = Trainer.objects.create(full_name="Aliya Nurlanovna", specialization="Yoga, pilates", phone="+7 777 333 4455",
                                       user=self.staff("Aliya Nurlanovna", "aliya@gym.kz", "trainer"))
        dan = Trainer.objects.create(full_name="Daniyar Seitov", specialization="CrossFit, boxing", phone="+7 701 222 1100",
                                     user=self.staff("Daniyar Seitov", "daniyar@gym.kz", "trainer"))
        self.staff("Front Desk", "reception@gym.kz", "reception")

        now = timezone.localtime().replace(minute=0, second=0, microsecond=0)
        yoga = ClassSession.objects.create(trainer=aliya, class_name="Yoga", room="Hall A",
                                           start_time=now + timedelta(days=2, hours=3), capacity=15)
        cross = ClassSession.objects.create(trainer=dan, class_name="CrossFit", room="Hall B",
                                            start_time=now + timedelta(days=3, hours=4), capacity=12)
        boxing = ClassSession.objects.create(trainer=dan, class_name="Boxing", room="Hall B",
                                             start_time=now + timedelta(hours=1, minutes=30), capacity=10)
        ClassSession.objects.create(trainer=aliya, class_name="Pilates", room="Hall A",
                                    start_time=now + timedelta(days=4, hours=2), capacity=2)
        ClassSession.objects.create(trainer=dan, class_name="Functional", room="Hall B",
                                    start_time=now + timedelta(days=5, hours=1), capacity=12)

        today = date.today()
        users = []
        for i in range(1, 21):
            u = register_member(NAMES[i - 1], f"member{i}@gym.kz", "gym12345", f"+7 700 000 {i:04d}",
                                gender="f" if i % 2 == 0 else "m", height_cm=160 + i, weight_kg=55 + i, goal="fit")
            if i <= 17:                                        # 18, 19, 20 stay without an active membership
                buy_membership(u, (v12 if i == 3 else monthly).id, "kaspi" if i % 2 else "card")
            users.append(u)
        buy_membership(users[19], v12.id, "cash")              # member20: waits for cash at the front desk
        exp = register_member("Expired Member", "expired@gym.kz", "gym12345")
        Membership.objects.create(user=exp, plan=monthly, status="expired",
                                  start_date=today - timedelta(days=60), end_date=today - timedelta(days=30))

        m1 = users[0].memberships.get()
        m1.start_date = today - timedelta(days=6); m1.save()
        for d in (5, 3, 1):                                    # member1 already visited the gym 3 days
            GymVisit.objects.create(user=users[0], membership=m1, day=today - timedelta(days=d))

        for u in users[1:15]:                                  # Yoga: 14 of 15 taken (members 2..15)
            Booking.objects.create(user=u, session=yoga)
        for u in users[1:6]:                                   # Boxing (today): 5 people for the trainer to mark
            Booking.objects.create(user=u, session=boxing)
        for u in users[6:9]:
            Booking.objects.create(user=u, session=cross)

        # ---------------- week 13: history for statistics, flames, waiting list (Radmir)
        rnd = random.Random(13)                                # same "random" data every time
        today_dt = timezone.localtime()
        for u in users[:12]:                                   # 12 members train for the last 5 weeks
            m = u.memberships.filter(status="active").first()
            if not m or m.plan.visits_limit:
                continue
            m.start_date = today - timedelta(days=35); m.end_date = m.start_date + timedelta(days=60); m.save()
            Payment.objects.filter(membership=m).update(paid_at=today_dt - timedelta(days=35))
            per_week = 3 if u == users[0] else rnd.choice([1, 2, 2, 3, 3, 4])
            for week in range(5, 0, -1):
                start = today - timedelta(days=today.weekday() + 7 * week)
                for d in sorted(rnd.sample(range(7), per_week)):
                    day = start + timedelta(days=d)
                    if not GymVisit.objects.filter(user=u, day=day).exists():
                        GymVisit.objects.create(user=u, membership=m, day=day)
        for v in GymVisit.objects.all():                       # realistic scan times for "busiest hours"
            hour = rnd.choice([7, 8, 8, 12, 17, 18, 18, 19, 19, 20])
            GymVisit.objects.filter(pk=v.pk).update(checked_at=timezone.make_aware(
                timezone.datetime.combine(v.day, timezone.datetime.min.time()).replace(hour=hour, minute=rnd.randint(0, 59))))

        for week in range(8, 0, -1):                           # past classes: attended / no-show by the scan
            base = now - timedelta(days=7 * week)              # week 14: 8 weeks for the rating trend of the trainers
            for trainer, name, room, hours, size, show in ((aliya, "Yoga", "Hall A", 19, 11, .85),
                                                           (dan, "Boxing", "Hall B", 18, 6, .6)):
                past = ClassSession.objects.create(trainer=trainer, class_name=name, room=room, capacity=12,
                                                   start_time=base.replace(hour=hours))
                day = timezone.localtime(past.start_time).date()
                for u in rnd.sample(users[:14], size):
                    m = u.memberships.filter(status="active", start_date__lte=day).first()
                    came = GymVisit.objects.filter(user=u, day=day).exists() or (m is not None and rnd.random() < show)
                    if came and m and not GymVisit.objects.filter(user=u, day=day).exists():
                        GymVisit.objects.create(user=u, membership=m, day=day)
                    Booking.objects.create(user=u, session=past, status="attended" if came else "no-show",
                                           attendance_source="scan" if came else "auto")

        for i, kg in enumerate([82.0, 81.4, 80.9, 80.1, 79.6]):  # member1 weight history
            WeightLog.objects.create(user=users[0], day=today - timedelta(days=28 - 7 * i), weight_kg=kg)
        users[0].profile.weight_kg = 79.6; users[0].profile.goal = "lose"; users[0].profile.save()

        pilates = ClassSession.objects.get(class_name="Pilates")   # 2 of 2 places + 1 person in the queue
        for u in users[9:11]:
            Booking.objects.create(user=u, session=pilates)
        join_waitlist(users[11], pilates.id)

        for u in User.objects.filter(profile__role="member"):
            gamification.rebuild(u)

        # ---------------- week 14 (Radmir): data for the new features
        self.staff("Gate Tablet", "gate@gym.kz", "gate")                       # Bakhyt: turnstile tablet
        marat = Trainer.objects.create(full_name="Marat Akhmetov", specialization="Functional, HIIT", phone="+7 705 444 2211",
                                       user=self.staff("Marat Akhmetov", "marat@gym.kz", "trainer"))
        func = ClassSession.objects.get(class_name="Functional")               # Ruslan: a class with a co-trainer
        func.co_trainers.add(marat)
        for week in range(3):                                                  # Marat's own weekly HIIT
            ClassSession.objects.create(trainer=marat, class_name="HIIT", room="Hall C", capacity=14,
                                        start_time=now + timedelta(days=1 + 7 * week, hours=2))
        # Nizhat: ratings of the past classes (Aliya's yoga is loved, Daniyar's boxing is so-so) + waiting lists
        notes = {5: ["Best class of the week", "Great energy", "Loved the stretching at the end"],
                 4: ["Good, a bit crowded", "Nice music"], 3: ["Too fast for me", "Started late"], 2: ["Too crowded"]}
        for b in Booking.objects.filter(status="attended", session__start_time__lt=now).select_related("session"):
            stars = rnd.choice([5, 5, 5, 4]) if b.session.class_name == "Yoga" else rnd.choice([4, 3, 3, 2, 4])
            ClassRating.objects.create(booking=b, stars=stars, comment=rnd.choice(notes[stars] + [""]))
        for past in ClassSession.objects.filter(class_name="Yoga", start_time__lt=now):
            for u in users[14:17]:
                WaitlistEntry.objects.create(user=u, session=past, status="expired")
        # Askhat: personal training of member1: program, favorites, two rated workouts
        from booking import workout_plan as wp
        TrainingProgram.objects.create(user=users[0], days_per_week=3, split="full")
        for ex in ("goblet_squat", "db_row", "hip_thrust"):
            FavoriteExercise.objects.create(user=users[0], exercise=ex)
        for k, (day, stars, note) in enumerate((("full_a", 4, "Good, the rows were hard"), ("full_b", 5, ""))):
            when = timezone.localtime() - timedelta(days=4 - 2 * k)
            WorkoutSession.objects.create(user=users[0], day=when.date(), program_day=day, status="finished",
                                          items=[dict(i, done=True) for i in wp.build_day(users[0], day, today=when.date())],
                                          started_at=when - timedelta(hours=1), finished_at=when, rating=stars, comment=note)

        admin = User.objects.create_superuser("admin", "admin@gym.kz", "admin12345")
        boss, _ = create_staff(admin, "Aigerim Manager", "manager@gym.kz", "admin", "+7 701 555 0000")
        boss.set_password("gym12345"); boss.save()
        boss.profile.must_change_password = False; boss.profile.save()
        self.stdout.write(self.style.SUCCESS(
            "Done. Member: member1@gym.kz · Trainer: aliya@gym.kz, daniyar@gym.kz · Front desk: reception@gym.kz · "
            "Turnstile: gate@gym.kz · Manager: manager@gym.kz (password gym12345) · Admin: admin / admin12345"))

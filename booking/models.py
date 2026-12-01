"""
Gym Booking System · Team 10 · models = tables
Members use Django's built-in User table (password is hashed automatically, PBKDF2-SHA256).

Owners:
  Ruslan  (Data & Database)   all tables, keys, constraints
  Bakhyt  (Architecture)      MembershipPlan table + plan FK (no repeated plan data)
"""
from django.conf import settings
from django.db import models
from django.core.exceptions import ValidationError
from django.db.models import Q


class MemberProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    phone = models.CharField(max_length=20, blank=True)
    birth_date = models.DateField(null=True, blank=True)
    # Week 12 · Bakhyt: one role per account decides which pages open
    # week 14 · Bakhyt: "gate" = a tablet at the turnstile that only scans QR codes (kiosk account)
    ROLE = [("member", "member"), ("trainer", "trainer"), ("reception", "reception"), ("admin", "admin"), ("gate", "gate")]
    role = models.CharField(max_length=20, choices=ROLE, default="member")
    # Week 12 · Radmir: body data from the registration form (used later for workout advice)
    GENDER = [("m", "Male"), ("f", "Female")]
    GOAL = [("lose", "Lose weight"), ("muscle", "Build muscle"), ("fit", "Stay fit"), ("strength", "Get stronger")]
    gender = models.CharField(max_length=1, choices=GENDER, blank=True)
    height_cm = models.PositiveIntegerField(null=True, blank=True)
    weight_kg = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True)
    goal = models.CharField(max_length=20, choices=GOAL, blank=True)
    # Week 13 · Ruslan: staff account created by the admin gets a temporary password and must change it
    must_change_password = models.BooleanField(default=False)
    # Week 14 · Radmir: chosen language follows the account to a new phone / computer (en / ru / kk / zh)
    lang = models.CharField(max_length=2, blank=True)
    # Week 14 · Bakhyt: +1 = new QR code, the old one (lost phone, shared screenshot) stops working
    pass_version = models.PositiveSmallIntegerField(default=1)

    @property
    def code(self):
        """8 digit member code printed as a barcode. Built from the user id, so it is always unique."""
        return str(10000000 + self.user_id)

    def __str__(self):
        return self.user.get_full_name() or self.user.username


class MembershipPlan(models.Model):          # Bakhyt: new table
    name = models.CharField(max_length=50, unique=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    duration_days = models.PositiveIntegerField()
    visits_limit = models.PositiveIntegerField(null=True, blank=True, help_text="empty = unlimited")
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.name} ({self.price:.0f} KZT)"


class Membership(models.Model):
    # "pending" = chosen with cash payment, waits for the front desk to take the money
    # week 13 · Radmir: "cancelled" = reservation cancelled or money returned
    STATUS = [("active", "active"), ("pending", "pending"), ("expired", "expired"), ("frozen", "frozen"),
              ("cancelled", "cancelled")]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="memberships")
    plan = models.ForeignKey(MembershipPlan, on_delete=models.PROTECT)       # Bakhyt: plan FK
    start_date = models.DateField()
    end_date = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS, default="active")

    def visits_used(self):
        return self.visits.count()

    def visits_left(self):
        """None = unlimited plan."""
        if self.plan.visits_limit is None:
            return None
        return max(self.plan.visits_limit - self.visits_used(), 0)

    def __str__(self):
        return f"{self.user} · {self.plan.name} · {self.start_date} to {self.end_date}"


class Payment(models.Model):
    membership = models.ForeignKey(Membership, on_delete=models.PROTECT, related_name="payments")
    amount = models.DecimalField(max_digits=10, decimal_places=2)   # price at the moment of purchase
    method = models.CharField(max_length=20, default="card")
    status = models.CharField(max_length=20, default="paid")     # paid / pending / cancelled / refunded
    paid_at = models.DateTimeField(auto_now_add=True)
    refunded_at = models.DateTimeField(null=True, blank=True)     # week 13 · Radmir


class Trainer(models.Model):
    full_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=20, blank=True)
    specialization = models.CharField(max_length=50, blank=True)
    hire_date = models.DateField(null=True, blank=True)
    user = models.OneToOneField(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                related_name="trainer")     # Bakhyt: trainer account, sees only own classes

    def __str__(self):
        return self.full_name


class ClassSession(models.Model):
    trainer = models.ForeignKey(Trainer, on_delete=models.PROTECT, related_name="sessions")   # main trainer
    class_name = models.CharField(max_length=50)
    room = models.CharField(max_length=20, blank=True)
    start_time = models.DateTimeField()
    duration_min = models.PositiveIntegerField(default=60)
    capacity = models.PositiveIntegerField()
    # Week 14 · Ruslan: a big class can have more trainers (they also see it and can mark attendance)
    co_trainers = models.ManyToManyField(Trainer, blank=True, related_name="assisting")
    # Week 14 · Ruslan: the admin cancels a class (trainer is ill, hall is closed). Not deleted: bookings stay as history
    STATUS = [("scheduled", "scheduled"), ("cancelled", "cancelled")]
    status = models.CharField(max_length=10, choices=STATUS, default="scheduled")
    cancel_reason = models.CharField(max_length=120, blank=True)

    def end_time(self):
        from datetime import timedelta
        return self.start_time + timedelta(minutes=self.duration_min)

    def all_trainers(self):
        return [self.trainer] + [t for t in self.co_trainers.all() if t.pk != self.trainer_id]

    def trainers_label(self):
        """"Aliya + Daniyar" for the schedule."""
        return " + ".join(t.full_name for t in self.all_trainers())

    class Meta:
        ordering = ["start_time"]
        constraints = [models.CheckConstraint(condition=Q(capacity__gt=0), name="capacity_positive")]

    def booked_count(self):
        return self.bookings.filter(status="booked").count()

    def free_places(self):
        return self.capacity - self.booked_count()

    def __str__(self):
        return f"{self.class_name} · {self.start_time:%d.%m %H:%M}"


class Booking(models.Model):
    STATUS = [("booked", "booked"), ("cancelled", "cancelled"), ("attended", "attended"), ("no-show", "no-show")]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="bookings")
    session = models.ForeignKey(ClassSession, on_delete=models.PROTECT, related_name="bookings")
    booked_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS, default="booked")
    cancelled_at = models.DateTimeField(null=True, blank=True)       # Ruslan
    # Week 13 · Ruslan: who set attended / no-show. "scan" = pass scanned at the front desk,
    # "auto" = class ended without a scan, "trainer" = changed by hand
    SOURCE = [("", "-"), ("scan", "pass scan"), ("auto", "auto, no scan"), ("trainer", "trainer")]
    attendance_source = models.CharField(max_length=10, choices=SOURCE, blank=True, default="")

    class Meta:
        constraints = [
            # Ruslan: only ONE active booking per member per class.
            # Plain UNIQUE(user, session) would block booking again after a cancel.
            models.UniqueConstraint(fields=["user", "session"], condition=~Q(status="cancelled"),
                                    name="uq_one_active_booking"),
        ]

    def clean(self):
        # Ruslan: same rule as uq_one_active_booking, but as a friendly message in forms/admin
        if self.status != "cancelled" and Booking.objects.filter(
                user_id=self.user_id, session_id=self.session_id).exclude(status="cancelled").exclude(pk=self.pk).exists():
            raise ValidationError("This member already has an active booking for this class.")

    def __str__(self):
        return f"#{self.pk} {self.user} -> {self.session} ({self.status})"


class GymVisit(models.Model):
    """Ruslan: entry to the gym, scanned at the front desk. ONE counted visit per member per day:
    the member can leave and come back the same day, it is still one visit."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="visits")
    membership = models.ForeignKey(Membership, on_delete=models.PROTECT, related_name="visits")
    day = models.DateField()
    checked_at = models.DateTimeField(auto_now_add=True)
    checked_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                   related_name="+")

    class Meta:
        ordering = ["-day"]
        constraints = [models.UniqueConstraint(fields=["user", "day"], name="uq_one_visit_per_day")]

    def __str__(self):
        return f"{self.user} · {self.day}"


class WaitlistEntry(models.Model):
    """Radmir (week 13): a member waits for a place in a full class.
    When somebody cancels, the first in the queue is booked automatically and gets a notification."""
    STATUS = [("waiting", "waiting"), ("promoted", "got a place"), ("left", "left the queue"), ("expired", "expired")]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="waitlist")
    session = models.ForeignKey(ClassSession, on_delete=models.PROTECT, related_name="waitlist")
    status = models.CharField(max_length=10, choices=STATUS, default="waiting")
    created_at = models.DateTimeField(auto_now_add=True)          # queue order = time of joining
    changed_at = models.DateTimeField(null=True, blank=True)
    booking = models.OneToOneField("Booking", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["created_at"]
        constraints = [models.UniqueConstraint(fields=["user", "session"], condition=Q(status="waiting"),
                                               name="uq_one_place_in_queue")]

    def position(self):
        return WaitlistEntry.objects.filter(session_id=self.session_id, status="waiting",
                                            created_at__lte=self.created_at).count()

    def __str__(self):
        return f"{self.user} · {self.session} · {self.status}"


class Notification(models.Model):
    """Radmir (week 13): message inside the app (bell in the header). Text is in English,
    the language switch translates it like every other text."""
    KIND = [("waitlist", "waiting list"), ("payment", "payment"), ("system", "system")]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    kind = models.CharField(max_length=10, choices=KIND, default="system")
    text = models.CharField(max_length=200)
    link = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user} · {self.text}"


class FlameEvent(models.Model):
    """Bakhyt (week 13): gamification, one row = flames earned for one reason (like a bank statement).
    Total, season rating, level are SUMs over this table, so every number can be explained row by row."""
    KIND = [("visit", "gym visit"), ("class", "group class attended"), ("week_goal", "weekly goal reached")]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="flames")
    kind = models.CharField(max_length=10, choices=KIND)
    amount = models.PositiveSmallIntegerField()
    day = models.DateField()                       # visit day, class day, or Monday of the week for week_goal
    booking = models.OneToOneField("Booking", null=True, blank=True, on_delete=models.CASCADE, related_name="flame")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-day", "-created_at"]
        constraints = [
            # never twice for the same day visit or the same week
            models.UniqueConstraint(fields=["user", "kind", "day"], condition=Q(kind__in=["visit", "week_goal"]),
                                    name="uq_flame_once_per_day_or_week"),
        ]

    def __str__(self):
        return f"{self.user} +{self.amount} {self.kind} {self.day}"


class WeightLog(models.Model):
    """Nizhat (week 13): weight history for the statistics. A row is added when the member
    saves a new weight (registration or profile). One row per day: a second save the same day updates it."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="weights")
    day = models.DateField()
    weight_kg = models.DecimalField(max_digits=5, decimal_places=1)

    class Meta:
        ordering = ["day"]
        constraints = [models.UniqueConstraint(fields=["user", "day"], name="uq_one_weight_per_day")]


class AiAdvice(models.Model):
    """Radmir (week 13): answers of the AI coach. Saved so the page does not call the API again on every
    visit and so we can check what the AI said (quality, safety). Limit: 3 new answers per member per day."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="ai_advice")
    lang = models.CharField(max_length=2)
    goal = models.CharField(max_length=20, blank=True)
    text = models.TextField()
    model_name = models.CharField(max_length=40)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class ScanLog(models.Model):
    """Bakhyt (week 14): every scan at the turnstile or the front desk, allowed or not.
    The manager sees who tried to enter with an expired membership or a fake / old QR code."""
    PLACE = [("gate", "turnstile"), ("desk", "front desk")]
    place = models.CharField(max_length=5, choices=PLACE)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                             related_name="scans")                                  # member, if found
    scanned_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                   related_name="+")
    ok = models.BooleanField(default=False)
    result = models.CharField(max_length=30)              # visit / again / NO_ACTIVE_MEMBERSHIP / BAD_QR ...
    token = models.CharField(max_length=40, blank=True, db_index=True)   # "<code>.<time window>" of a dynamic QR
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]


class FavoriteExercise(models.Model):
    """Askhat (week 14): exercises the member likes (heart in the library). The AI trainer gives them more often."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="favorites")
    exercise = models.CharField(max_length=40)              # id from booking/data/exercises.json
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "exercise"], name="uq_favorite_once")]


class TrainingProgram(models.Model):
    """Askhat (week 14): how the member trains alone: days per week and the type of program."""
    SPLITS = [("full", "Full body"), ("upper_lower", "Upper / lower"), ("ppl", "Push / pull / legs")]
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="program")
    days_per_week = models.PositiveSmallIntegerField(default=3)
    split = models.CharField(max_length=12, choices=SPLITS, default="full")
    updated_at = models.DateTimeField(auto_now=True)


class WorkoutSession(models.Model):
    """Askhat (week 14): one personal workout. "planned" = suggestion of the day, "started" = the member pressed
    Start, "finished" = done and rated. The exercises and the rating are used for the next suggestions."""
    STATUS = [("planned", "planned"), ("started", "started"), ("finished", "finished")]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="workouts")
    day = models.DateField()
    program_day = models.CharField(max_length=20)            # full_a / upper / lower / push / pull / legs
    items = models.JSONField(default=list)                    # [{"id": "push_up", "sets": "3 x 10-12", "done": false}]
    status = models.CharField(max_length=10, choices=STATUS, default="planned")
    source = models.CharField(max_length=10, default="plan")  # plan = our algorithm, ai = AI trainer
    note = models.CharField(max_length=300, blank=True)       # explanation shown to the member
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    rating = models.PositiveSmallIntegerField(null=True, blank=True)       # 1..5 stars after the workout
    comment = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-day", "-created_at"]
        constraints = [models.CheckConstraint(condition=Q(rating__isnull=True) | Q(rating__gte=1, rating__lte=5),
                                              name="workout_rating_1_5")]


class ClassRating(models.Model):
    """Nizhat (week 14): the member rates a group class he attended (1-5 stars + comment).
    Average of the trainer and of the class type goes to the manager's month report."""
    booking = models.OneToOneField(Booking, on_delete=models.CASCADE, related_name="rating")
    stars = models.PositiveSmallIntegerField()
    comment = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.CheckConstraint(condition=Q(stars__gte=1, stars__lte=5), name="class_rating_1_5")]


class LoginAttempt(models.Model):
    """Bakhyt (week 13): every login try, for the brute force limit (booking/security.py)."""
    username = models.CharField(max_length=150, db_index=True)       # email that was typed
    ip = models.GenericIPAddressField(null=True, blank=True)
    success = models.BooleanField(default=False)
    note = models.CharField(max_length=60, blank=True)              # "unlocked by admin"
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.username} · {'ok' if self.success else 'wrong'} · {self.created_at:%d.%m %H:%M}"

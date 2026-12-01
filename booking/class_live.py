"""
Live class and class ratings · Nizhat (Testing, Analytics & Integration, week 14)

1. live_class(): the member is IN a group class right now (booking attended by the pass scan, or booked + scanned
   today) -> the "My bookings" tab shows a ring with the time left and a motivating line every 5 minutes
   (100 lines in data/quotes.json, 4 languages). At 00:00 the page says "well done" and asks for 1-5 stars.
2. rating_prompts(): a class ended and is not rated -> one notification in the bell with a link to rate it.
3. Statistics for the manager: trainer_stats(), class_stats(), month_report() with simple rules
   (what to add, what to change, which trainer to talk to). The rules are written below, every number can be
   checked in the tables.
"""
import json
import random
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path

from django.db import transaction
from django.db.models import Avg, Count, Q
from django.utils import timezone

QUOTES = Path(__file__).resolve().parent / "data" / "quotes.json"
QUOTE_EVERY_MIN = 5
RATE_DAYS = 3                 # a class can be rated during 3 days after it ended


@lru_cache(maxsize=1)
def quotes():
    with open(QUOTES, encoding="utf-8") as f:
        return json.load(f)["quotes"]


def quotes_for(lang, seed):
    """All 100 lines in the member's language, shuffled the same way for the same class (seed)."""
    rows = [q.get(lang) or q["en"] for q in quotes()]
    random.Random(seed).shuffle(rows)
    return rows


def live_class(user, now=None):
    """The class the member is in right now (or starts within 15 minutes after his scan). None if no class."""
    from .models import Booking, GymVisit
    now = now or timezone.now()
    today = timezone.localdate()
    scanned = GymVisit.objects.filter(user=user, day=today).exists()
    for b in (Booking.objects.filter(user=user, status__in=("attended", "booked"), session__status="scheduled",
                                     session__start_time__lte=now + timedelta(minutes=15),
                                     session__start_time__date=today)
              .select_related("session", "session__trainer").order_by("session__start_time")):
        end = b.session.end_time()
        if end > now and (b.status == "attended" or scanned):
            return b
    return None


def rating_prompts(user):
    """One notification per ended class the member attended and did not rate (last 3 days)."""
    from .models import Booking, Notification
    now = timezone.now()
    made = 0
    for b in (Booking.objects.filter(user=user, status="attended", rating__isnull=True,
                                     session__start_time__gt=now - timedelta(days=RATE_DAYS, hours=4),
                                     session__start_time__lt=now).select_related("session")):
        if b.session.end_time() > now:
            continue
        link = f"/my/?rate={b.id}"
        if not Notification.objects.filter(user=user, link=link).exists():
            Notification.objects.create(user=user, kind="system", link=link,
                                        text=f"Well done! How was {b.session.class_name}? Rate the class.")
            made += 1
    return made


@transaction.atomic
def rate_class(user, booking_id, stars, comment=""):
    from .models import Booking, ClassRating
    from .services import BookingError
    try:
        b = Booking.objects.select_related("session").get(pk=booking_id, user=user)
    except Booking.DoesNotExist:
        raise BookingError("BOOKING_NOT_FOUND", "Booking not found")
    try:
        stars = int(stars)
    except (TypeError, ValueError):
        stars = 0
    if not 1 <= stars <= 5:
        raise BookingError("BAD_STARS", "Choose from 1 to 5 stars")
    now = timezone.now()
    if b.status != "attended" or b.session.end_time() > now + timedelta(minutes=1):
        raise BookingError("CANNOT_RATE", "You can rate a class after you attended it")
    if b.session.end_time() < now - timedelta(days=RATE_DAYS):
        raise BookingError("CANNOT_RATE", "A class can be rated during 3 days")
    if ClassRating.objects.filter(booking=b).exists():
        raise BookingError("ALREADY_RATED", "You already rated this class")
    return ClassRating.objects.create(booking=b, stars=stars, comment=(comment or "").strip()[:300])


# ---------------------------------------------------------------- statistics for the manager and the trainer
def month_bounds(year, month):
    start = date(year, month, 1)
    end = date(year + (month == 12), month % 12 + 1, 1)
    return start, end


def _session_rows(sessions):
    """Numbers of a group of classes: places, booked, came, no-show, waiting list, stars."""
    from .models import Booking, ClassRating, WaitlistEntry
    ids = list(sessions.values_list("id", flat=True))
    places = sum(sessions.values_list("capacity", flat=True))
    b = Booking.objects.filter(session_id__in=ids)
    booked = b.exclude(status="cancelled").count()
    came = b.filter(status="attended").count()
    noshow = b.filter(status="no-show").count()
    queue = WaitlistEntry.objects.filter(session_id__in=ids).count()
    r = ClassRating.objects.filter(booking__session_id__in=ids).aggregate(avg=Avg("stars"), n=Count("id"))
    return {"sessions": len(ids), "places": places, "booked": booked, "came": came, "noshow": noshow, "queue": queue,
            "fill": round(100 * booked / places) if places else 0,
            "show": round(100 * came / (came + noshow)) if came + noshow else None,
            "rating": round(r["avg"], 1) if r["avg"] else None, "ratings": r["n"],
            "queue_per_class": round(queue / len(ids), 1) if ids else 0}


def trainer_stats(trainer, start, end):
    from .models import ClassSession
    qs = ClassSession.objects.filter(Q(trainer=trainer) | Q(co_trainers=trainer), status="scheduled",
                                     start_time__date__gte=start, start_time__date__lt=end).distinct()
    return _session_rows(ClassSession.objects.filter(id__in=qs.values("id")))


def class_stats(start, end):
    from .models import ClassSession
    base = ClassSession.objects.filter(status="scheduled", start_time__date__gte=start, start_time__date__lt=end)
    out = []
    for name in sorted(set(base.values_list("class_name", flat=True))):
        row = _session_rows(base.filter(class_name=name))
        row["name"] = name
        out.append(row)
    return out


# rules of the month report (week 14 · Nizhat, agreed with the team)
FULL, EMPTY = 85, 40          # fill rate %, a class is "full" / "almost empty"
QUEUE_MANY = 2                # people in the waiting list per class = demand is higher than places
GOOD_STARS, BAD_STARS = 4.5, 3.5
MIN_RATINGS = 3               # fewer ratings = not enough data to judge


def class_advice(r):
    if r["sessions"] == 0:
        return "ok", "No classes this month"
    if r["queue_per_class"] >= QUEUE_MANY or (r["fill"] >= FULL and r["queue"] > 0):
        return "add", "Add more classes or a bigger hall: people wait in the queue"
    if r["fill"] >= FULL:
        return "add", "Almost always full: one more class a week will sell"
    if r["fill"] < EMPTY and r["sessions"] >= 3 and r["rating"] is not None and r["rating"] < BAD_STARS:
        return "remove", "Low demand and low rating: close it or change the format"
    if r["fill"] < EMPTY and r["sessions"] >= 3:
        return "change", "Low demand: fewer classes or another time"
    if r["rating"] is not None and r["ratings"] >= MIN_RATINGS and r["rating"] < BAD_STARS:
        return "change", "Low rating: check the program with the trainer"
    return "ok", "Works well, keep it"


def trainer_advice(r):
    if r["sessions"] == 0:
        return "ok", "No classes this month"
    rated = r["rating"] is not None and r["ratings"] >= MIN_RATINGS
    if rated and r["rating"] >= GOOD_STARS and r["fill"] >= 70:
        return "top", "Top trainer: give more classes, a bonus"
    if rated and r["rating"] < BAD_STARS and r["fill"] < EMPTY:
        return "remove", "Low rating and empty classes: fewer hours or replace"
    if (rated and r["rating"] < BAD_STARS) or (r["show"] is not None and r["show"] < 60):
        return "change", "Talk to the trainer: rating or attendance is low"
    return "ok", "Normal results"


def month_report(year, month):
    from .models import Trainer
    start, end = month_bounds(year, month)
    classes = class_stats(start, end)
    for r in classes:
        r["verdict"], r["advice"] = class_advice(r)
    trainers = []
    for t in Trainer.objects.order_by("full_name"):
        r = trainer_stats(t, start, end)
        r["trainer"] = t
        r["verdict"], r["advice"] = trainer_advice(r)
        trainers.append(r)
    trainers = [t for t in trainers if t["sessions"]] + [t for t in trainers if not t["sessions"]]
    return {"start": start, "end": end - timedelta(days=1), "classes": classes, "trainers": trainers,
            "add": [r for r in classes if r["verdict"] == "add"],
            "weak": [r for r in classes if r["verdict"] in ("change", "remove")],
            "top": [t for t in trainers if t["verdict"] == "top"],
            "talk": [t for t in trainers if t["verdict"] in ("change", "remove")]}


def notify_month_report(today=None):
    """On the first visit of the Reports page in a new month every manager gets a link to the report of last month."""
    from django.contrib.auth.models import User
    from .models import Notification
    today = today or timezone.localdate()
    prev = (today.replace(day=1) - timedelta(days=1))
    link = f"/report/month/?y={prev.year}&m={prev.month}"
    for u in User.objects.filter(Q(is_staff=True) | Q(is_superuser=True) | Q(profile__role="admin"), is_active=True).distinct():
        if not Notification.objects.filter(user=u, link=link).exists():
            Notification.objects.create(user=u, kind="system", link=link,
                                        text=f"Month report for {prev:%B %Y} is ready: classes and trainers")


# ---------------------------------------------------------------- trainer's own page (profile of a trainer)
def trainer_weeks(trainer, weeks=8, today=None):
    """Average stars of every week (Monday-Sunday) for the trend chart. None = no ratings that week."""
    from .models import ClassRating
    today = today or timezone.localdate()
    monday = today - timedelta(days=today.weekday())
    out = []
    for k in range(weeks - 1, -1, -1):
        start = monday - timedelta(weeks=k)
        r = (ClassRating.objects.filter(Q(booking__session__trainer=trainer) | Q(booking__session__co_trainers=trainer),
                                        booking__session__start_time__date__gte=start,
                                        booking__session__start_time__date__lt=start + timedelta(days=7))
             .distinct().aggregate(avg=Avg("stars"), n=Count("id")))
        avg = round(r["avg"], 1) if r["avg"] else None
        out.append({"start": start, "avg": avg, "n": r["n"], "pct": max(8, round((avg - 1) / 4 * 100)) if avg else 0})
    return out


def trainer_page(trainer, today=None):
    """Everything the trainer sees about his work: 30 days numbers, trend, kind words of the members, advice."""
    from .models import ClassRating
    today = today or timezone.localdate()
    stats = trainer_stats(trainer, today - timedelta(days=30), today + timedelta(days=1))
    weeks = trainer_weeks(trainer, today=today)
    rated = [w["avg"] for w in weeks if w["avg"] is not None]
    trend = round(rated[-1] - rated[-2], 1) if len(rated) >= 2 else None
    comments = list(ClassRating.objects.filter(Q(booking__session__trainer=trainer) | Q(booking__session__co_trainers=trainer))
                    .exclude(comment="").select_related("booking__user", "booking__session").distinct()
                    .order_by("-created_at")[:6])
    praise = [c for c in comments if c.stars >= 4][:3]
    verdict, _ = trainer_advice(stats)
    if stats["sessions"] == 0:
        tip = "No classes in the last 30 days. Ask the manager for a time slot."
    elif verdict == "top":
        tip = "Great work! Members love your classes. Keep the energy and share your ideas with the team."
    elif stats["rating"] is not None and stats["ratings"] >= MIN_RATINGS and stats["rating"] < BAD_STARS:
        tip = "Members rate the classes lower than usual. Read the comments, try a new warm-up and more personal attention."
    elif stats["show"] is not None and stats["show"] < 60:
        tip = "Many people book and do not come. Remind them in the group chat and start on time."
    elif stats["fill"] < EMPTY:
        tip = "Classes are not full. A new time or a short trial class can bring more people."
    elif trend is not None and trend < 0:
        tip = "The rating went down a bit this week. Ask two members what to improve."
    else:
        tip = "Good, stable work. Small goal for the next week: one more 5-star review."
    return {"stats": stats, "weeks": weeks, "trend": trend, "comments": comments, "praise": praise, "tip": tip,
            "verdict": verdict}

"""
Gamification: flames, weekly streak, levels, season rating · Bakhyt (week 13)
Idea from the Invictus GO "Fitness Burn" challenge, simplified for our gym.

FLAMES (table FlameEvent, one row per reason)
  +1  gym visit (pass scanned at the front desk, max 1 per day: same rule as the visit itself)
  +1  group class attended (by scan or marked by the trainer; taken back if it becomes no-show)
  +2  weekly goal: 3 gym days in one week (Monday-Sunday), once per week
STREAK   how many weeks in a row the weekly goal was reached. The current week does not break the
         streak until it is over.
LEVEL    by all flames ever: Start 0 · Bronze 10 · Silver 30 · Gold 60 · Black 100
SEASON   one calendar month. Rating by flames of this month, men and women separately.
         Top 5 men and top 5 women get a free month (the manager gives it at the end of the month).
"""
from datetime import date, timedelta

from django.db import IntegrityError, transaction
from django.db.models import Count, Q, Sum
from django.utils import timezone

FLAME_VISIT, FLAME_CLASS, FLAME_WEEK = 1, 1, 2
WEEK_GOAL = 3
LEVELS = [(0, "Start"), (10, "Bronze"), (30, "Silver"), (60, "Gold"), (100, "Black")]
PRIZE_PLACES = 5


def monday(day):
    return day - timedelta(days=day.weekday())


def _add(user, kind, amount, day, booking=None):
    from .models import FlameEvent
    try:
        with transaction.atomic():
            return FlameEvent.objects.create(user=user, kind=kind, amount=amount, day=day, booking=booking)
    except IntegrityError:            # already given (the constraint keeps one row)
        return None


# ---------------------------------------------------------------- called by services.py
def on_visit(visit):
    """A new counted gym visit. Called from check_in()."""
    _add(visit.user, "visit", FLAME_VISIT, visit.day)
    start = monday(visit.day)
    days = visit.user.visits.filter(day__gte=start, day__lt=start + timedelta(days=7)).count()
    if days >= WEEK_GOAL:
        _add(visit.user, "week_goal", FLAME_WEEK, start)


def on_booking_status(booking):
    """Booking became attended -> +1. Became no-show / cancelled -> the flame is taken back."""
    from .models import FlameEvent
    if booking.status == "attended":
        if not FlameEvent.objects.filter(booking=booking).exists():
            _add(booking.user, "class", FLAME_CLASS, timezone.localtime(booking.session.start_time).date(), booking)
    else:
        FlameEvent.objects.filter(booking=booking).delete()


def rebuild(user):
    """Calculate all flames again from the visits and bookings (used by the test data and after imports)."""
    from .models import Booking, FlameEvent
    FlameEvent.objects.filter(user=user).delete()
    for v in user.visits.order_by("day"):
        on_visit(v)
    for b in Booking.objects.filter(user=user, status="attended").select_related("session"):
        on_booking_status(b)


# ---------------------------------------------------------------- numbers for the pages
def total(user, since=None, until=None):
    qs = user.flames.all()
    if since:
        qs = qs.filter(day__gte=since)
    if until:
        qs = qs.filter(day__lt=until)
    return qs.aggregate(s=Sum("amount"))["s"] or 0


def streak(user, today=None):
    """Weeks in a row with WEEK_GOAL gym days."""
    today = today or timezone.localdate()
    weeks = set(user.flames.filter(kind="week_goal").values_list("day", flat=True))
    week = monday(today)
    if week not in weeks:              # this week is not finished yet: start counting from last week
        week -= timedelta(days=7)
    n = 0
    while week in weeks:
        n += 1
        week -= timedelta(days=7)
    return n


def week_progress(user, today=None):
    today = today or timezone.localdate()
    start = monday(today)
    return min(user.visits.filter(day__gte=start, day__lte=today).count(), WEEK_GOAL)


def level(points):
    """(name, start of this level, start of the next level or None)."""
    current, nxt = LEVELS[0], None
    for i, (need, name) in enumerate(LEVELS):
        if points >= need:
            current = (need, name)
            nxt = LEVELS[i + 1][0] if i + 1 < len(LEVELS) else None
    return {"name": current[1], "from": current[0], "next": nxt,
            "pct": 100 if nxt is None else round(100 * (points - current[0]) / (nxt - current[0]))}


def season(today=None):
    today = today or timezone.localdate()
    start = today.replace(day=1)
    end = (start + timedelta(days=32)).replace(day=1)
    return start, end


def leaderboard(gender=None, today=None, limit=20):
    """Season rating: [{user_id, name, flames, place}], only members with flames this month."""
    from django.contrib.auth.models import User
    start, end = season(today)
    qs = (User.objects.filter(profile__role="member", is_active=True)
          .annotate(points=Sum("flames__amount", filter=Q(flames__day__gte=start, flames__day__lt=end)))
          .filter(points__gt=0).order_by("-points", "first_name"))
    if gender in ("m", "f"):
        qs = qs.filter(profile__gender=gender)
    rows = []
    for place, u in enumerate(qs[:limit], 1):
        rows.append({"user_id": u.id, "place": place, "flames": u.points, "prize": place <= PRIZE_PLACES,
                     # privacy: first name + first letter of the last name
                     "name": f"{u.first_name} {u.last_name[:1]}.".strip() if u.last_name else u.first_name or "Member"})
    return rows


def my_place(user, today=None):
    gender = getattr(getattr(user, "profile", None), "gender", "")
    for row in leaderboard(gender or None, today, limit=10000):
        if row["user_id"] == user.id:
            return row["place"]
    return None


def summary(user, today=None):
    """Everything the pages need, in one call."""
    today = today or timezone.localdate()
    start, end = season(today)
    points = total(user)
    return {"flames": points, "season_flames": total(user, start, end), "streak": streak(user, today),
            "week_done": week_progress(user, today), "week_goal": WEEK_GOAL, "level": level(points),
            "place": my_place(user, today), "season_start": start, "season_end": end - timedelta(days=1)}

"""
Statistics · Nizhat (Testing, Analytics & Integration, week 13)

Member side (profile "My statistics"):
  month_calendar()  calendar of one month: gym days, classes, no-shows (like the Invictus activity calendar)
  month_numbers()   visits, classes attended, no-shows, attendance rate, flames of the month
  weeks_chart()     gym days per week, last 12 weeks
  year_chart()      gym days per month of one year
  weight_chart()    weight history (WeightLog)
Club side (Reports page for the manager):
  club_dashboard()  visits per day, busiest hours, fill rate and no-shows by class, members, money
All numbers are queries over existing tables (GymVisit, Booking, FlameEvent, Payment, WeightLog):
nothing is copied, so the statistics cannot disagree with the data.
"""
import calendar
from datetime import date, timedelta

from django.db.models import Count, Q, Sum
from django.db.models.functions import ExtractHour
from django.utils import timezone

from .models import Booking, ClassSession, GymVisit, Membership, Payment, WeightLog

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]


def month_bounds(year, month):
    start = date(year, month, 1)
    end = (start + timedelta(days=32)).replace(day=1)
    return start, end


def shift_month(year, month, delta):
    m = year * 12 + (month - 1) + delta
    return m // 12, m % 12 + 1


def month_calendar(user, year, month):
    """List of weeks (Monday first), every day: {day, in_month, gym, cls, noshow, today, future}."""
    start, end = month_bounds(year, month)
    today = timezone.localdate()
    gym = set(user.visits.filter(day__gte=start, day__lt=end).values_list("day", flat=True))
    cls, noshow = set(), set()
    for b in Booking.objects.filter(user=user, status__in=("attended", "no-show"),
                                    session__start_time__date__gte=start, session__start_time__date__lt=end
                                    ).select_related("session"):
        d = timezone.localtime(b.session.start_time).date()
        (cls if b.status == "attended" else noshow).add(d)
    weeks = []
    for week in calendar.Calendar(firstweekday=0).monthdatescalendar(year, month):
        weeks.append([{"day": d, "in_month": d.month == month, "gym": d in gym, "cls": d in cls,
                       "noshow": d in noshow and d not in gym, "today": d == today, "future": d > today}
                      for d in week])
    return weeks


def month_numbers(user, year, month):
    start, end = month_bounds(year, month)
    b = Booking.objects.filter(user=user, session__start_time__date__gte=start, session__start_time__date__lt=end)
    attended = b.filter(status="attended").count()
    noshow = b.filter(status="no-show").count()
    return {
        "visits": user.visits.filter(day__gte=start, day__lt=end).count(),
        "classes": attended, "noshows": noshow,
        "rate": round(100 * attended / (attended + noshow)) if attended + noshow else None,   # % of booked classes attended
        "flames": user.flames.filter(day__gte=start, day__lt=end).aggregate(s=Sum("amount"))["s"] or 0,
        "title": f"{MONTHS[month - 1]} {year}",
    }


def weeks_chart(user, n=12, today=None):
    today = today or timezone.localdate()
    this_monday = today - timedelta(days=today.weekday())
    first = this_monday - timedelta(weeks=n - 1)
    days = list(user.visits.filter(day__gte=first).values_list("day", flat=True))
    bars = []
    for i in range(n):
        start = first + timedelta(weeks=i)
        bars.append({"start": start, "value": sum(1 for d in days if start <= d < start + timedelta(days=7))})
    return _scale(bars, minimum=7)


def year_chart(user, year):
    rows = (user.visits.filter(day__year=year).values_list("day__month").annotate(n=Count("id")))
    per = dict(rows)
    return _scale([{"label": MONTHS[m - 1][:3], "value": per.get(m, 0)} for m in range(1, 13)], minimum=10)


def weight_chart(user):
    rows = list(user.weights.order_by("-day")[:12])[::-1]
    if not rows:
        return {"points": [], "first": None, "last": None, "change": None}
    vals = [float(r.weight_kg) for r in rows]
    lo, hi = min(vals) - 1, max(vals) + 1
    pts = [{"day": r.day, "kg": float(r.weight_kg),
            "x": round(100 * i / max(len(rows) - 1, 1), 1), "y": round(100 - 100 * (float(r.weight_kg) - lo) / (hi - lo), 1)}
           for i, r in enumerate(rows)]
    return {"points": pts, "first": vals[0], "last": vals[-1], "change": round(vals[-1] - vals[0], 1),
            "path": " ".join(f"{'M' if i == 0 else 'L'}{p['x']},{p['y']}" for i, p in enumerate(pts))}


def log_weight(user, weight_kg):
    """Called when the member saves a weight. Same day = update the row."""
    if weight_kg:
        WeightLog.objects.update_or_create(user=user, day=timezone.localdate(), defaults={"weight_kg": weight_kg})


def _scale(bars, minimum=1):
    top = max([b["value"] for b in bars] + [minimum])
    for b in bars:
        b["pct"] = round(100 * b["value"] / top)
    return bars


# ---------------------------------------------------------------- club dashboard (manager)
def club_dashboard(days=14, today=None):
    today = today or timezone.localdate()
    first = today - timedelta(days=days - 1)
    per_day = dict(GymVisit.objects.filter(day__gte=first).values_list("day").annotate(n=Count("id")))
    visits = _scale([{"day": first + timedelta(days=i), "value": per_day.get(first + timedelta(days=i), 0)}
                     for i in range(days)], minimum=5)
    hours = dict(GymVisit.objects.filter(day__gte=today - timedelta(days=30))
                 .annotate(h=ExtractHour("checked_at")).values_list("h").annotate(n=Count("id")))
    busy = _scale([{"hour": h, "value": hours.get(h, 0)} for h in range(6, 24)], minimum=3)
    classes = (ClassSession.objects.filter(start_time__date__gte=today - timedelta(days=30), status="scheduled")
               .values("class_name")
               .annotate(sessions=Count("id", distinct=True),
                         booked=Count("bookings", filter=~Q(bookings__status="cancelled")),
                         attended=Count("bookings", filter=Q(bookings__status="attended")),
                         noshow=Count("bookings", filter=Q(bookings__status="no-show")))
               .order_by("class_name"))
    rows = []
    for c in classes:
        cap = ClassSession.objects.filter(class_name=c["class_name"], status="scheduled",
                                          start_time__date__gte=today - timedelta(days=30)).aggregate(s=Sum("capacity"))["s"] or 0
        done = c["attended"] + c["noshow"]
        rows.append({**c, "fill": round(100 * c["booked"] / cap) if cap else 0,
                     "show": round(100 * c["attended"] / done) if done else None})
    month_start = today.replace(day=1)
    paid = Payment.objects.filter(status="paid", paid_at__date__gte=month_start)
    return {
        "visits": visits, "visits_total": sum(v["value"] for v in visits), "busy": busy,
        "classes": rows,
        "active_members": Membership.objects.filter(status="active", start_date__lte=today, end_date__gte=today).count(),
        "new_members": Membership.objects.filter(start_date__gte=month_start).values("user").distinct().count(),
        "revenue_month": paid.aggregate(s=Sum("amount"))["s"] or 0,
        "refunds_month": Payment.objects.filter(status="refunded", refunded_at__date__gte=month_start).aggregate(
            s=Sum("amount"))["s"] or 0,
        "expiring": Membership.objects.filter(status="active", end_date__gte=today,
                                              end_date__lte=today + timedelta(days=7)).count(),
    }

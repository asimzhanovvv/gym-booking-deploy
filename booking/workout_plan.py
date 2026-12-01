"""
Personal training ("AI trainer" tab) · Askhat (Systems Analysis, week 14), built on his exercise research
(booking/data/exercises.json: 45 exercises, tier 1-5 for every goal).

How the workout of the day is chosen (works without internet; the AI of booking/ai_coach.py can redo it):
1. Program: the member says how many days a week he trains. 2-3 days -> full body, 4 -> upper / lower,
   5-6 -> push / pull / legs (recommend_split). The member may choose another type.
2. Day of the program: the next one after the last finished workout (A -> B -> A ..., upper -> lower ...).
3. Every exercise of the needed muscle groups gets points:
     tier for the goal x 10            (research table)
     + 8 if it is a favorite           (heart in the library)
     - 12 if it was in the last workout, - 5 if in the one before   (variety)
     + 3 / - 6 if workouts with it were rated 4-5 / 1-2 stars        (the member's feedback)
     beginner (fewer than 4 gym days in 30 days): no barbell exercises
   The best ones are taken; equal points are mixed by the date, so two days do not look the same.
4. Sets and reps come from the prescription of the goal.
"""
import random
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from .ai_prompts import load_exercises, ranked

BEGINNER_VISITS = 4
SPLIT_DAYS = {
    "full": [("full_a", "Full body A"), ("full_b", "Full body B")],
    "upper_lower": [("upper", "Upper body"), ("lower", "Lower body")],
    "ppl": [("push", "Push"), ("pull", "Pull"), ("legs", "Legs")],
}
# muscle groups of the research table for every day: (group, how many exercises)
DAY_GROUPS = {
    "full_a": [("legs", 2), ("push", 1), ("pull", 1), ("core", 1)],
    "full_b": [("legs", 1), ("full", 1), ("pull", 1), ("push", 1), ("core", 1)],
    "upper": [("push", 2), ("pull", 2), ("core", 1)],
    "lower": [("legs", 3), ("full", 1), ("core", 1)],
    "push": [("push", 4), ("core", 1)],
    "pull": [("pull", 4), ("core", 1)],
    "legs": [("legs", 4), ("full", 1)],
}
DAY_TITLE = {key: title for days in SPLIT_DAYS.values() for key, title in days}
GROUP_LABEL = {"legs": "Legs", "push": "Push", "pull": "Pull", "core": "Core", "cardio": "Cardio", "full": "Full body"}
MUSCLE_LABEL = {"quads": "Quads", "glutes": "Glutes", "hamstrings": "Hamstrings", "lower back": "Lower back",
                "chest": "Chest", "triceps": "Triceps", "shoulders": "Shoulders", "back": "Back", "biceps": "Biceps",
                "core": "Core", "calves": "Calves", "forearms": "Forearms", "legs": "Legs", "full body": "Full body"}
EQUIPMENT_LABEL = {"barbell": "Barbell", "dumbbell": "Dumbbells", "machine": "Machine", "cable": "Cable",
                   "bodyweight": "Bodyweight", "kettlebell": "Kettlebell", "other": "Other"}


def recommend_split(days):
    days = int(days or 3)
    return "full" if days <= 3 else "upper_lower" if days == 4 else "ppl"


def exercises_by_id():
    return {e["id"]: e for e in load_exercises()["exercises"]}


def visits_30(user):
    return user.visits.filter(day__gte=timezone.localdate() - timedelta(days=30)).count()


def get_program(user):
    from .models import TrainingProgram
    program, _ = TrainingProgram.objects.get_or_create(user=user)
    return program


def next_program_day(user, program):
    days = [key for key, _ in SPLIT_DAYS[program.split]]
    last = user.workouts.filter(status="finished", program_day__in=days).order_by("-finished_at").first()
    if not last:
        return days[0]
    return days[(days.index(last.program_day) + 1) % len(days)]


def scores(user, goal, today=None):
    """Points of every exercise for this member (see the top of the file)."""
    today = today or timezone.localdate()
    fav = set(user.favorites.values_list("exercise", flat=True))
    recent = list(user.workouts.filter(status="finished").order_by("-finished_at")[:2])
    last = {i["id"] for i in recent[0].items} if recent else set()
    before = {i["id"] for i in recent[1].items} if len(recent) > 1 else set()
    liked, disliked = set(), set()
    for w in user.workouts.filter(status="finished", rating__isnull=False).order_by("-finished_at")[:10]:
        ids = {i["id"] for i in w.items if i.get("done", True)}
        if w.rating >= 4:
            liked |= ids
        elif w.rating <= 2:
            disliked |= ids
    rnd = random.Random(f"{user.pk}-{today}")
    out = {}
    for e in ranked(goal):
        pts = e["tier"][goal] * 10
        pts += 8 if e["id"] in fav else 0
        pts -= 12 if e["id"] in last else 5 if e["id"] in before else 0
        pts += 3 if e["id"] in liked else 0
        pts -= 6 if e["id"] in disliked else 0
        out[e["id"]] = pts + rnd.random()          # random part < 1 only mixes equal points
    return out


def build_day(user, program_day, avoid=(), today=None):
    """List of items for one day of the program: [{"id", "sets", "done": False}]."""
    profile = user.profile
    goal = profile.goal or "fit"
    data = load_exercises()
    beginner = visits_30(user) < BEGINNER_VISITS
    pts = scores(user, goal, today)
    strength, cardio = data["prescription"][goal]
    used, items = set(avoid), []
    pool = sorted((e for e in data["exercises"] if not (beginner and e["equipment"] == "barbell")),
                  key=lambda e: -pts[e["id"]])
    groups = list(DAY_GROUPS[program_day]) + ([("cardio", 1)] if goal == "lose" else [])
    for group, n in groups:
        for e in [e for e in pool if e["group"] == group and e["id"] not in used][:n]:
            used.add(e["id"])
            items.append({"id": e["id"], "sets": cardio if group == "cardio" else strength, "done": False})
    return items


@transaction.atomic
def today_workout(user):
    """The workout of today: the started / planned one, or a new suggestion."""
    from .models import WorkoutSession
    today = timezone.localdate()
    w = user.workouts.filter(day=today).exclude(status="finished").first()
    if w:
        return w
    program = get_program(user)
    day = next_program_day(user, program)
    return WorkoutSession.objects.create(user=user, day=today, program_day=day, items=build_day(user, day, today=today))


def week_plan(user, program):
    """The program of the week for the page: day 1..N with exercise names (a preview, not saved)."""
    days = [key for key, _ in SPLIT_DAYS[program.split]]
    start = days.index(next_program_day(user, program))
    out = []
    for n in range(program.days_per_week):
        key = days[(start + n) % len(days)]
        out.append({"n": n + 1, "key": key, "title": DAY_TITLE[key], "groups": [GROUP_LABEL[g] for g, _ in DAY_GROUPS[key]]})
    return out


def describe(items, lang="en"):
    """Items with names, photos and groups for the template."""
    ex = exercises_by_id()
    out = []
    for i, it in enumerate(items):
        e = ex.get(it["id"])
        if not e:
            continue
        out.append({"i": i, "id": e["id"], "name": e["name"].get(lang) or e["name"]["en"], "sets": it["sets"],
                    "done": it.get("done", False), "photo": e.get("photo"), "group": GROUP_LABEL[e["group"]]})
    return out


@transaction.atomic
def start_workout(user, workout_id):
    w = user.workouts.select_for_update().filter(pk=workout_id, status="planned").first()
    if w:
        w.status, w.started_at = "started", timezone.now()
        w.save(update_fields=["status", "started_at"])
    return w


@transaction.atomic
def toggle_item(user, workout_id, index):
    w = user.workouts.select_for_update().filter(pk=workout_id, status="started").first()
    if w and 0 <= index < len(w.items):
        w.items[index]["done"] = not w.items[index].get("done", False)
        w.save(update_fields=["items"])
    return w


@transaction.atomic
def finish_workout(user, workout_id, rating, comment=""):
    """Rating 1-5 is required: it is used for the next suggestions."""
    w = user.workouts.select_for_update().filter(pk=workout_id, status="started").first()
    if not w:
        return None
    try:
        rating = int(rating)
    except (TypeError, ValueError):
        rating = 0
    if not 1 <= rating <= 5:
        raise ValueError("Choose from 1 to 5 stars")
    w.status, w.finished_at, w.rating, w.comment = "finished", timezone.now(), rating, (comment or "").strip()[:300]
    w.save()
    return w


def toggle_favorite(user, exercise_id):
    """Returns True if the exercise is a favorite now."""
    from .models import FavoriteExercise
    if exercise_id not in exercises_by_id():
        raise ValueError("Exercise not found")
    n, _ = FavoriteExercise.objects.filter(user=user, exercise=exercise_id).delete()
    if n:
        return False
    FavoriteExercise.objects.create(user=user, exercise=exercise_id)
    return True


# ---------------------------------------------------------------- better together: group classes instead of training alone
GOAL_CLASSES = {"lose": ("crossfit", "boxing", "functional", "hiit", "cycle", "tabata"),
                "muscle": ("crossfit", "functional", "pump", "strength"),
                "strength": ("crossfit", "functional", "strength", "boxing"),
                "fit": ("yoga", "pilates", "functional", "stretching", "boxing", "crossfit")}


def group_suggestions(user, n=3):
    """Group classes of the next 3 days with free places, the ones that fit the goal first.
    The page shows them ABOVE the personal workout: a class with a trainer is better than training alone."""
    from django.db.models import Count, Q
    from .models import ClassSession
    now = timezone.now()
    words = GOAL_CLASSES.get(user.profile.goal or "fit", ())
    booked = set(user.bookings.filter(status="booked").values_list("session_id", flat=True))
    qs = (ClassSession.objects.filter(status="scheduled", start_time__gt=now + timedelta(minutes=15),
                                      start_time__lt=now + timedelta(days=3))
          .exclude(id__in=booked).select_related("trainer")
          .annotate(taken=Count("bookings", filter=Q(bookings__status="booked"))).order_by("start_time"))
    rows = [s for s in qs if s.taken < s.capacity]
    for s in rows:
        s.fits = any(w in s.class_name.lower() for w in words)
        s.free = s.capacity - s.taken
    rows.sort(key=lambda s: (not s.fits, s.start_time))
    return rows[:n]

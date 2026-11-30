"""
AI trainer · Radmir (week 14: OpenRouter), prompts and data by Askhat (booking/ai_prompts.py, data/exercises.json)

Week 13 used the Claude API and wrote free text. Week 14:
  * the AI goes through OpenRouter (one key, many models). Model = the cheapest DeepSeek that answers well:
    deepseek/deepseek-v4-flash-0731 (about $0.05 / 1M input tokens, $0.27 / 1M output tokens),
    one workout costs less than 0.1 tenge. If it is busy, OpenRouter tries the next model of MODELS.
  * the AI rebuilds the WORKOUT OF THE DAY (booking/workout_plan.py) as JSON: only exercise ids of our list.
    The code checks every id, the number of exercises and the sets before saving.
  * the member can ask to redo the workout 3 times a day and write what to change
    ("the bench is busy", "only 40 minutes", "knee hurts"): this wish goes into the prompt.
  * without a key or without internet the app still works: the algorithm makes another variant.
Settings (.env on the server, never in git): OPENROUTER_API_KEY, OPENROUTER_MODEL (optional).
"""
import json
import os
import re
import urllib.request
from datetime import timedelta

from django.utils import timezone

from .wish import excluded_by_wish
from .ai_prompts import build_messages, build_workout_messages, load_exercises, ranked  # noqa: F401  (build_messages: week 13)

API_URL = "https://openrouter.ai/api/v1/chat/completions"
MODELS = ["deepseek/deepseek-v4-flash-0731", "deepseek/deepseek-v4.1-flash-1017"]
DAILY_LIMIT = 3                # AI redos of the workout per member per day
WISH_MAX = 200
BEGINNER_VISITS = 4
DAYS = [("push", "Push", ("push",), "core"), ("pull", "Pull", ("pull",), "core"), ("legs", "Legs", ("legs",), "full")]


def visits_30(user):
    return user.visits.filter(day__gte=timezone.localdate() - timedelta(days=30)).count()


def build_plan(profile, lang="en", visits=None):
    """Week 13 plan (3 days Push / Pull / Legs), kept for the reports and the tests."""
    goal = profile.goal or "fit"
    data = load_exercises()
    visits = visits_30(profile.user) if visits is None else visits
    beginner = visits < BEGINNER_VISITS
    pool = [e for e in ranked(goal) if not (beginner and e["equipment"] == "barbell")]
    strength_sets, cardio_sets = data["prescription"][goal]
    used, days = set(), []

    def pick(groups, n):
        out = []
        for e in pool:
            if e["group"] in groups and e["id"] not in used and len(out) < n:
                out.append(e)
                used.add(e["id"])
        return out

    for key, title, groups, extra in DAYS:
        items = pick(groups, 3) + pick((extra,), 1)
        if goal == "lose":
            items += pick(("cardio",), 1)
        days.append({"key": key, "title": title, "items": [
            {"name": e["name"].get(lang) or e["name"]["en"], "tier": e["tier"][goal], "group": e["group"],
             "sets": cardio_sets if e["group"] == "cardio" else strength_sets} for e in items]})
    return {"goal": goal, "beginner": beginner, "visits": visits, "days": days}


def ai_enabled():
    return bool(os.environ.get("OPENROUTER_API_KEY"))


def answers_today(user):
    return user.ai_advice.filter(created_at__date=timezone.localdate()).count()


def call_openrouter(system, prompt, max_tokens=700):
    """One request to OpenRouter. Returns the text of the answer or raises RuntimeError."""
    model = os.environ.get("OPENROUTER_MODEL") or MODELS[0]
    body = {"model": model, "models": [model] + [m for m in MODELS if m != model], "max_tokens": max_tokens,
            "temperature": 0.4, "response_format": {"type": "json_object"},
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]}
    req = urllib.request.Request(API_URL, data=json.dumps(body).encode(), method="POST", headers={
        "Content-Type": "application/json", "Authorization": f"Bearer {os.environ['OPENROUTER_API_KEY']}",
        "HTTP-Referer": os.environ.get("SITE_URL", "https://quat.local"), "X-Title": "QUAT gym"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:   # gunicorn --timeout 60 (deploy/gym.service)
            data = json.loads(r.read().decode())
        text = data["choices"][0]["message"]["content"] or ""
        return text.strip(), data.get("model", model)
    except Exception as e:                    # network, key, limits, strange answer
        raise RuntimeError("AI is not available now") from e


def parse_workout(text, allowed, default_sets, cardio_sets, groups_of):
    """JSON of the AI -> checked items. Unknown ids, doubles and bad sets are thrown away."""
    m = re.search(r"\{.*\}", text, re.S)                 # some models wrap JSON in ```json ... ```
    data = json.loads(m.group(0)) if m else {}
    items, seen = [], set()
    for it in data.get("items", []):
        ex_id = str(it.get("id", "")).strip()
        if ex_id not in allowed or ex_id in seen:
            continue
        seen.add(ex_id)
        sets = str(it.get("sets", "")).strip()
        if not re.fullmatch(r"[\w\s,./x×+-]{3,40}", sets):
            sets = cardio_sets if groups_of[ex_id] == "cardio" else default_sets
        items.append({"id": ex_id, "sets": sets, "done": False})
    if len(items) < 2:                                   # almost nothing usable: the answer is not trusted
        raise ValueError("bad answer")
    return items[:6], str(data.get("note", "")).strip()[:300]


def redo_workout(user, workout, lang="en", wish=""):
    """Member pressed "Redo with AI" (3 times a day). Returns (workout, used_ai)."""
    from . import workout_plan as wp
    from .models import AiAdvice
    if workout.status != "planned":
        raise RuntimeError("A started workout cannot be changed")
    if answers_today(user) >= DAILY_LIMIT:
        raise RuntimeError("Daily limit reached")
    wish = (wish or "").strip()[:WISH_MAX]
    profile = user.profile
    goal = profile.goal or "fit"
    data = load_exercises()
    ex = {e["id"]: e for e in data["exercises"]}
    visits = visits_30(user)
    beginner = visits < BEGINNER_VISITS
    banned, reasons = excluded_by_wish(wish)          # "штанги нету" -> every barbell exercise, checked by code
    allowed = {i for i, e in ex.items() if not (beginner and e["equipment"] == "barbell")} - banned
    if not ai_enabled():
        workout.items = (wp.build_day(user, workout.program_day, avoid=banned | {i["id"] for i in workout.items})
                         or wp.build_day(user, workout.program_day, avoid=banned))
        workout.source, workout.note = "plan", "AI is not connected on this server yet. Here is another variant from our table."
        workout.save(update_fields=["items", "source", "note"])
        return workout, False
    recent = list(user.workouts.filter(status="finished").order_by("-finished_at")[:3])
    last = [ex[i["id"]]["name"]["en"] for i in recent[0].items if i["id"] in ex] if recent else []
    ratings = "; ".join(f'{w.rating}/5 {wp.DAY_TITLE.get(w.program_day, "")}' + (f' "{w.comment}"' if w.comment else "")
                        for w in recent if w.rating)
    groups = [g for g, _ in wp.DAY_GROUPS[workout.program_day]] + (["cardio"] if goal == "lose" else [])
    system, prompt = build_workout_messages(
        profile, wp.DAY_TITLE.get(workout.program_day, ""), groups,
        [i["id"] for i in workout.items if i["id"] not in banned], last, ratings,
        wish, visits, beginner, set(user.favorites.values_list("exercise", flat=True)), lang,
        banned=banned, reasons=reasons)
    text, model = call_openrouter(system, prompt)
    strength, cardio = data["prescription"][goal]
    try:
        items, note = parse_workout(text, allowed, strength, cardio, {i: e["group"] for i, e in ex.items()})
    except (ValueError, json.JSONDecodeError) as e:
        raise RuntimeError("AI is not available now") from e
    if len(items) < 4:                                   # forbidden ones were thrown away: fill from our table
        have = {i["id"] for i in items}
        for extra in wp.build_day(user, workout.program_day, avoid=banned | have):
            if len(items) >= 4:
                break
            if extra["id"] in allowed:
                items.append(extra)
    AiAdvice.objects.create(user=user, lang=lang, goal=goal, model_name=model[:40],
                            text=json.dumps({"wish": wish, "answer": text}, ensure_ascii=False))
    workout.items, workout.source, workout.note = items, "ai", note
    workout.save(update_fields=["items", "source", "note"])
    return workout, True

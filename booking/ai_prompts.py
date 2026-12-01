"""
Prompt engineering for the AI coach (Workouts tab) · Askhat (AI research, week 13)

The coach may use ONLY exercises from booking/data/exercises.json (same list as
docs/ai_research/AI_Research_Exercises.xlsx). Versions v1 and v2 and why they were changed:
docs/askhat_week13_prompt_engineering.md
"""
import json
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data" / "exercises.json"
LANG_NAMES = {"en": "English", "ru": "Russian", "kk": "Kazakh", "zh": "Simplified Chinese"}

# v3: numbered rules, word limit, beginner rule, safety rule
SYSTEM_PROMPT = """You are QUAT Coach, the training assistant of QUAT gym in Almaty.
You write a short weekly workout plan for one gym member.
Rules:
1. Use ONLY exercises from the EXERCISES list. Never invent an exercise.
2. Prefer exercises with tier 4 or 5 for the member's goal.
3. If the member has fewer than 4 gym visits in the last 30 days, treat them as a beginner:
   machines, dumbbells and bodyweight, no complex barbell technique.
4. Give 3 training days, 4-5 exercises per day, with sets and reps from PRESCRIPTION.
5. No medical advice, no diets, no calorie numbers. If the member mentions pain, tell them to see a doctor and a trainer.
6. Answer in {language}.
7. At most 120 words. End with one short motivating line; mention the member's streak if it is above 0."""

USER_PROMPT = """MEMBER
gender: {gender}; height: {height} cm; weight: {weight} kg; goal: {goal}
gym visits in the last 30 days: {visits_30}; weekly streak: {streak} weeks

PRESCRIPTION for this goal
strength exercises: {presc_strength}
cardio: {presc_cardio}

EXERCISES (id | name | group | tier for this goal, 5 = best)
{exercises}

Write the plan."""


@lru_cache(maxsize=1)
def load_exercises():
    with open(DATA, encoding="utf-8") as f:
        return json.load(f)


def ranked(goal, limit=None):
    """Exercises sorted by tier for the goal (5 first). goal: lose / muscle / fit / strength."""
    goal = goal if goal in ("lose", "muscle", "fit", "strength") else "fit"
    rows = sorted(load_exercises()["exercises"], key=lambda e: (-e["tier"][goal], e["name"]["en"]))
    return rows[:limit] if limit else rows


def build_messages(profile, lang="en", visits_30=0, streak=0):
    """Returns (system, user) text for the AI API."""
    goal = profile.goal or "fit"
    data = load_exercises()
    lines = [f'{e["id"]} | {e["name"]["en"]} | {e["group"]} | {e["tier"][goal]}' for e in ranked(goal) if e["tier"][goal] >= 3]
    presc = data["prescription"][goal]
    user = USER_PROMPT.format(
        gender={"m": "male", "f": "female"}.get(profile.gender, "not set"),
        height=profile.height_cm or "not set", weight=profile.weight_kg or "not set",
        goal=dict(profile.GOAL).get(goal, goal), visits_30=visits_30, streak=streak,
        presc_strength=presc[0], presc_cardio=presc[1], exercises="\n".join(lines))
    return SYSTEM_PROMPT.format(language=LANG_NAMES.get(lang, "English")), user


# ---------------------------------------------------------------- week 14 · v4: AI trainer of the day (Radmir + Askhat)
# The AI does not write free text any more: it returns JSON with exercise ids from the closed list,
# so the page can show photos, the member can tick the exercises and the answer is checked by the code.
WORKOUT_SYSTEM = """You are QUAT Coach, the personal trainer in the app of QUAT gym in Almaty.
You build ONE workout for today for one gym member.
Rules:
1. Use ONLY exercise ids from the EXERCISES list. Never invent an exercise.
2. 4 to 6 exercises. Cover the muscle groups of TODAY. Prefer high tier for the goal and the member's favorites.
3. Avoid exercises of the LAST WORKOUT when there is a good alternative (variety).
4. Follow the member's WISH for today if it is safe (busy equipment, less time, easier, harder).
   Missing or busy equipment means NO exercise with that equipment at all (no barbell = no deadlift, no rows
   with a barbell, no squats with a barbell). Check the equipment column of every exercise you choose.
   If the member mentions pain or an injury: choose gentle exercises and say in the note to ask a trainer or a doctor.
5. Beginner (fewer than 4 gym visits in 30 days): machines, dumbbells and bodyweight, no barbell.
6. "sets" in the style of PRESCRIPTION, e.g. "3 x 10-12, rest 60 s". No medical advice, no diets, no calories.
7. "note": at most 2 short sentences in {language} explaining the choice, friendly, no emojis.
Answer ONLY with JSON: {{"items": [{{"id": "exercise_id", "sets": "..."}}], "note": "..."}}"""

WORKOUT_USER = """MEMBER
gender: {gender}; height: {height} cm; weight: {weight} kg; goal: {goal}
gym visits in the last 30 days: {visits_30}; beginner: {beginner}

TODAY: {day_title} · muscle groups: {groups}
PRESCRIPTION: strength {presc_strength}; cardio {presc_cardio}
SUGGESTION OF THE APP (you may keep, change or replace it): {current}
LAST WORKOUT: {last}
RATINGS OF THE LAST WORKOUTS: {ratings}
WISH FOR TODAY: {wish}
FORBIDDEN TODAY because of the wish (never use them, they are not in the list): {forbidden}

EXERCISES (id | name | group | equipment | tier for the goal, 5 = best | favorite)
{exercises}"""


def build_workout_messages(profile, day_title, groups, current, last, ratings, wish, visits_30, beginner, favorites, lang="en",
                           banned=(), reasons=()):
    goal = profile.goal or "fit"
    data = load_exercises()
    banned = set(banned)
    rows = [f'{e["id"]} | {e["name"]["en"]} | {e["group"]} | {e["equipment"]} | {e["tier"][goal]} | '
            f'{"yes" if e["id"] in favorites else "no"}'
            for e in ranked(goal) if not (beginner and e["equipment"] == "barbell") and e["id"] not in banned]
    presc = data["prescription"][goal]
    user = WORKOUT_USER.format(
        gender={"m": "male", "f": "female"}.get(profile.gender, "not set"), height=profile.height_cm or "not set",
        weight=profile.weight_kg or "not set", goal=dict(profile.GOAL).get(goal, goal), visits_30=visits_30,
        beginner="yes" if beginner else "no", day_title=day_title, groups=", ".join(groups),
        presc_strength=presc[0], presc_cardio=presc[1], current=", ".join(current) or "-", last=", ".join(last) or "-",
        ratings=ratings or "-", wish=wish or "-", exercises="\n".join(rows),
        forbidden=(", ".join(sorted(banned)) + f' ({"; ".join(reasons)})') if banned else "-")
    return WORKOUT_SYSTEM.format(language=LANG_NAMES.get(lang, "English")), user

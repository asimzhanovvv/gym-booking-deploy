"""
Wish of the member for "Redo with AI" · Radmir (week 14)

The problem: "there is no barbell" -> the AI gave the deadlift (a barbell exercise). A language model may
ignore a rule written in the prompt, so the wish is now also checked by plain code, BEFORE and AFTER the AI:

  1. excluded_by_wish(text) reads the wish in English, Russian, Kazakh or Chinese and finds what must not be
     in the workout: equipment that is busy / missing ("no barbell", "штанги нету", "гантели заняты"),
     a named exercise ("становая занята"), pain ("колено болит" -> no squats, lunges, jumps), "no jumping".
  2. These exercises are removed from the list the AI may choose from, and named in the prompt as FORBIDDEN.
  3. The answer of the AI is checked again: a forbidden exercise is thrown away and replaced from our table.
So even a careless answer of the model can never bring the barbell back.
"""
import re

from .ai_prompts import load_exercises

NEG = re.compile(r"\b(нет|нету|без|не|занят\w*|сломан\w*|no|not|without|busy|taken|broken|жоқ|бос емес|сыны\w*)\b"
                 r"|没有|没|无|不|被占|坏了|占用", re.I)

# equipment words -> equipment of exercises.json
EQUIPMENT = {
    "barbell": ["штанг", "гриф", "barbell", "杠铃"],
    "dumbbell": ["гантел", "гантель", "dumbbell", "哑铃"],
    "kettlebell": ["гир", "kettlebell", "壶铃"],
    "cable": ["блок", "кроссовер", "cable", "pulley", "绳索", "龙门架"],
}
# things that are not an "equipment" field but are needed by some exercises
NEEDS = {
    "bench": (["скам", "орындық", "bench", "卧推凳", "凳"],
              ["bench_press", "incline_db_press", "db_shoulder_press", "db_row", "hip_thrust", "step_up"]),
    "rack": (["стойк", "рама", "rack", "深蹲架"], ["back_squat", "bench_press", "overhead_press"]),
    "pullup_bar": (["турник", "перекладин", "pull-up bar", "pullup bar", "单杠"], ["pull_up", "hanging_leg_raise"]),
    "bars": (["брусь", "брусья", "dip bar", "双杠"], ["dips"]),
    "treadmill": (["дорожк", "жолақ", "treadmill", "跑步机"], ["incline_walk", "running"]),
    "bike": (["велотренаж", "велосипед", "bike", "单车"], ["hiit_bike"]),
    "rower": (["гребн", "rower", "rowing", "划船机"], ["rowing_machine"]),
    "ropes": (["канат", "арқан", "battle rope", "战绳"], ["battle_ropes", "face_pull"]),
    "sled": (["санк", "шана", "sled", "雪橇"], ["sled_push"]),
}
# pain / limits -> exercises to leave out today
PAIN = {
    "knee": (["колен", "тізе", "knee", "膝"],
             ["back_squat", "goblet_squat", "walking_lunge", "bulgarian_split_squat", "step_up", "leg_extension",
              "jump_rope", "burpees", "running", "thruster", "leg_press"]),
    "back": (["спин", "поясниц", "арқа", "бел ", "back", "lower back", "腰", "背"],
             ["deadlift", "romanian_deadlift", "back_squat", "barbell_row", "clean_and_press", "kettlebell_swing",
              "thruster", "hip_thrust", "sled_push"]),
    "shoulder": (["плеч", "иық", "shoulder", "肩"],
                 ["overhead_press", "bench_press", "dips", "lateral_raise", "db_shoulder_press", "pull_up",
                  "clean_and_press", "thruster", "battle_ropes"]),
    "wrist": (["запяст", "кисть", "білек", "wrist", "手腕"], ["push_up", "bench_press", "thruster", "clean_and_press"]),
    "jumps": (["прыж", "прыг", "секір", "jump", "跳"], ["jump_rope", "burpees"]),
}
# short names people really write
ALIASES = {"bench_press": ["жим леж", "bench press", "卧推"], "deadlift": ["станов", "deadlift", "硬拉"],
           "overhead_press": ["армейск", "жим стоя", "military press"], "back_squat": ["присед со штанг", "back squat"],
           "pull_up": ["подтяг", "pull-up", "pull up", "pullup"], "lat_pulldown": ["верхн", "лат ", "lat pulldown"],
           "leg_press": ["жим ног", "leg press"], "hip_thrust": ["ягодичн", "hip thrust"]}
PAIN_CUE = re.compile(r"бол|травм|ауыр|pain|hurt|injur|sore|疼|痛|伤|без прыж|секірусіз|no jump|不要跳", re.I)
STOP = {"с", "со", "на", "в", "и", "к", "of", "the", "a", "with", "for"}
EQUIP_WORDS = ("штанг", "гантел", "гантель", "гир", "barbell", "dumbbell", "kettlebell", "cable")
# words that many exercises share: "тяга" alone must not remove every pull exercise
GENERIC = ("тяг", "жим", "подъем", "сгибан", "разгибан", "отжиман", "мах", "присед", "press", "row", "raise",
           "curl", "squat", "pull", "walk", "тарт", "жиму", "көтер", "бүгу", "жазу",
           "стоя", "сидя", "лежа", "ног", "рук", "seated", "standing", "lying", "leg", "arm",
           "bench", "скам", "тренаж", "machine", "блок", "орындық")


def _norm(text):
    return " " + (text or "").lower().replace("ё", "е") + " "


def _clauses(text):
    """"нет штанги, но хочу ноги" -> ["нет штанги", "но хочу ноги"]: a "no" works only in its own part."""
    return [c for c in re.split(r"[,.;!?\n]|\bи\b|\band\b|\bно\b|\bbut\b|，|。|；", _norm(text)) if c.strip()]


def _name_tokens(name):
    words = [w for w in re.findall(r"\w+", name.lower().replace("ё", "е")) if len(w) >= 3 and w not in STOP]
    special = [w for w in words if not w.startswith(GENERIC + EQUIP_WORDS)]   # "становая" in "Становая тяга"
    return special or words                      # "Жим штанги лёжа": all three words must be in the wish


def _mentions(clause, name):
    """All the words of an exercise name are in the clause (by their beginning, Russian endings change)."""
    if re.search(r"[一-鿿]", name):
        return name in clause
    tokens = _name_tokens(name)
    return bool(tokens) and all(re.search(r"(?<!\w)" + re.escape(t[:max(4, len(t) - 2)]), clause) for t in tokens)


def excluded_by_wish(text):
    """-> (set of exercise ids to leave out, list of English reasons for the prompt)."""
    exercises = load_exercises()["exercises"]
    out, why = set(), []
    for clause in _clauses(text):
        negative = bool(NEG.search(clause))
        named = set()
        if negative:
            for e in exercises:
                if any(_mentions(clause, n) for n in e["name"].values()) or \
                        any(a in clause for a in ALIASES.get(e["id"], ())):
                    named.add(e["id"])
                    why.append(f"not {e['name']['en']}")
            out |= named
        if negative and not named:          # "жим штанги лёжа занят" = only this exercise, not every barbell
            for equip, words in EQUIPMENT.items():
                if any(w in clause for w in words):
                    ids = {e["id"] for e in exercises if e["equipment"] == equip}
                    out |= ids
                    why.append(f"no {equip}")
            for need, (words, ids) in NEEDS.items():
                if any(w in clause for w in words):
                    out |= set(ids)
                    why.append(f"no {need.replace('_', ' ')}")
        if PAIN_CUE.search(clause) or negative:
            for part, (words, ids) in PAIN.items():
                if any(w in clause for w in words) and (part == "jumps" or PAIN_CUE.search(clause)):
                    out |= set(ids)
                    why.append(f"{part} pain" if part != "jumps" else "no jumping")
    return out, list(dict.fromkeys(why))

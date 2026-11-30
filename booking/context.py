"""Values every page needs for the navigation · Radmir

Week 13 (2): ONE tab bar for the whole site. The tabs of a role are defined here once, so the bar never
changes when you move between pages (before, a page could overwrite the variable "role" and the guest
bar with "Log in" appeared for the admin on /staff/).
"""
import re
from pathlib import Path

from django.urls import reverse

from .i18n import get_lang
from .services import get_role

THEMES = [("dark", "Dark", "moon"), ("light", "Light", "sun"), ("auto", "System", "auto")]   # Radmir, week 14
LANGUAGES = [("en", "EN", "English"), ("ru", "RU", "Русский"), ("kk", "KZ", "Қазақша"), ("zh", "中文", "中文")]

# (url name, label, icon, big center button, url names that light this tab)
TABS = {
    # week 14 · Askhat: group classes and personal (AI) training in one tab "Training"
    "member": [("home", "Home", "mark", False, ("home", "trainers")),
               ("schedule", "Training", "dumbbell", False, ("schedule", "my_bookings", "workouts", "workout_program", "exercises")),
               ("pass", "Pass", "qr", True, ("pass",)),
               ("flames", "Flames", "flame", False, ("flames",)),
               ("profile", "Profile", "user", False, ("profile", "plans", "checkout", "notifications", "password_change"))],
    "trainer": [("trainer", "My classes", "check", False, ("trainer",)),
                ("schedule", "Schedule", "cal", False, ("schedule", "trainers")),
                ("profile", "Profile", "user", False, ("profile", "notifications", "password_change"))],
    "reception": [("desk", "Desk", "qr", False, ("desk",)),
                  ("gate", "Gate", "gate", False, ("gate",)),
                  ("schedule", "Schedule", "cal", False, ("schedule", "trainers")),
                  ("profile", "Profile", "user", False, ("profile", "notifications", "password_change"))],
    # week 14 · Ruslan: "Classes" = schedule management (create, trainers, cancel); the public schedule is lit by it too
    "gate": [("gate", "Gate", "qr", False, ("gate",)),
             ("profile", "Profile", "user", False, ("profile", "notifications", "password_change"))],
    "admin": [("report", "Reports", "chart", False, ("report", "month_report")),
              ("desk", "Desk", "qr", False, ("desk", "gate")),
              ("classes", "Classes", "cal", False, ("classes", "class_edit", "schedule", "trainers", "my_bookings")),
              ("staff", "Staff", "whistle", False, ("staff", "password_change", "profile", "notifications")),
              ("trainer", "Trainer classes", "check", False, ("trainer",))],
    "guest": [("schedule", "Classes", "cal", False, ("schedule",)),
              ("plans", "Plans", "card", False, ("plans", "checkout")),
              ("trainers", "Trainers", "whistle", False, ("trainers",)),
              ("login", "Log in", "user", False, ("login", "register"))],
}


# Radmir (week 14): version of css/js taken from the service worker. It is added to the file links
# (app.css?v=quat-v12), so after a deploy every browser loads the new files, not an old cached copy.
_SW = Path(__file__).resolve().parent / "static" / "booking" / "sw.js"
ASSET_V = (re.search(r"VERSION = '([^']+)'", _SW.read_text(encoding="utf-8")) or [None, "1"])[1]


def nav(request):
    role = get_role(request.user)
    gender, initials = "", ""
    if request.user.is_authenticated:
        profile = getattr(request.user, "profile", None)
        gender = profile.gender if profile else ""
        initials = "".join(w[:1] for w in request.user.get_full_name().split()[:2]).upper() or request.user.username[:1].upper()
    current = getattr(request.resolver_match, "url_name", "") or ""
    tabs = [{"url": reverse(name), "label": label, "icon": icon, "main": main, "on": current in names}
            for name, label, icon, main, names in TABS[role]]
    unread = request.user.notifications.filter(read_at__isnull=True).count() if request.user.is_authenticated else 0
    lang = get_lang(request)
    theme = request.COOKIES.get("theme", "dark")
    theme = theme if theme in ("dark", "light", "auto") else "dark"
    return {"theme": theme, "themes": THEMES, "theme_icon": dict((c, i) for c, _, i in THEMES)[theme],"languages": LANGUAGES, "lang_label": dict((c, s) for c, s, _ in LANGUAGES).get(lang, "EN"),
            "unread": unread, "role": role, "tabs": tabs, "initials": initials,
            "photo": "f" if gender == "f" else "m", "lang": lang, "asset_v": ASSET_V}

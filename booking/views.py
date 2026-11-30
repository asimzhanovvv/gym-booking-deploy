"""Pages of the site · Radmir (all pages) · Bakhyt (role checks) · Nizhat (report)"""
from datetime import timedelta
from functools import wraps

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Count, Q, Sum
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone

from . import gamification, stats
from .i18n import CODES, LANG_COOKIE, get_lang, remember_lang, search_words
from .models import (Booking, ClassSession, GymVisit, MemberProfile, Membership, MembershipPlan, Notification, Payment,
                     Trainer, WaitlistEntry)
from .security import MAX_FAILS, WARN_FROM, attempts_left, client_ip, lock_seconds
from .services import (DURATIONS, REPEAT_MAX, STAFF_ROLES, active_trainers, cancel_class, reassign_trainer, save_class,
                       trainer_classes, BookingError, activate_cash, active_membership, book_class, buy_membership,
                       cancel_booking, cancel_membership, check_in, close_finished_classes, create_staff, delete_account, find_member, get_role,
                       gate_check, join_waitlist, log_scan, reissue_pass, leave_waitlist, mark_attendance, refund_info, register_member, reset_staff_password, set_staff_active)

HOME = {"member": "home", "trainer": "trainer", "reception": "desk", "admin": "report", "gate": "gate"}


def role_required(*roles):
    """Bakhyt: page opens only for these roles (admin opens everything). Others get 403."""
    def deco(fn):
        @wraps(fn)
        def inner(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect(f"{reverse('login')}?next={request.path}")
            role = get_role(request.user)
            if role != "admin" and role not in roles:
                return render(request, "booking/403.html", status=403)
            return fn(request, *args, **kwargs)
        return inner
    return deco


def to_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def to_float(value):
    try:
        return round(float(str(value).replace(",", ".")), 1)
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------- classes (home)
def schedule(request):
    q = (request.GET.get("q") or "").strip()
    sessions = (ClassSession.objects.filter(start_time__gt=timezone.now(), status="scheduled")
                .select_related("trainer").prefetch_related("co_trainers")
                .annotate(taken=Count("bookings", filter=Q(bookings__status="booked"))))
    found_trainers = found_plans = []
    if q:           # search over 3 entity types: classes, trainers, plans
        # a Russian word also finds English data: "йога" -> "Yoga" (dictionary from booking/i18n.py)
        words = [q] + search_words(q)
        in_class, in_trainer, in_plan = Q(), Q(), Q()
        for w in words:
            in_class |= (Q(class_name__icontains=w) | Q(trainer__full_name__icontains=w) | Q(room__icontains=w)
                         | Q(co_trainers__full_name__icontains=w))
            in_trainer |= Q(full_name__icontains=w) | Q(specialization__icontains=w)
            in_plan |= Q(name__icontains=w)
        sessions = sessions.filter(id__in=ClassSession.objects.filter(in_class).values("id"))
        found_trainers = Trainer.objects.filter(in_trainer)
        found_plans = MembershipPlan.objects.filter(in_plan, is_active=True)
    sessions = list(sessions)
    for s in sessions:
        s.pct = min(100, round(100 * s.taken / s.capacity))
        s.full = s.taken >= s.capacity
    my_ids, my_queue = set(), {}
    if request.user.is_authenticated:
        my_ids = set(request.user.bookings.filter(status="booked").values_list("session_id", flat=True))
        my_queue = {e.session_id: e for e in request.user.waitlist.filter(status="waiting")}
    waiting = dict(WaitlistEntry.objects.filter(status="waiting").values("session_id")
                   .annotate(n=Count("id")).values_list("session_id", "n"))
    for s in sessions:                       # Radmir (week 13): waiting list on a full class
        s.waiting = waiting.get(s.id, 0)
        s.queue = my_queue.get(s.id)
        s.queue_open = s.start_time - timezone.now() >= timedelta(hours=2)
    return render(request, "booking/schedule.html", {
        "sessions": sessions, "my_ids": my_ids, "q": q, "found_trainers": found_trainers, "found_plans": found_plans,
        "plans": MembershipPlan.objects.filter(is_active=True).order_by("price")})


# ---------------------------------------------------------------- auth
def register_view(request):
    plans = MembershipPlan.objects.filter(is_active=True).order_by("price")
    if request.method == "POST":
        p = request.POST
        try:
            user = register_member(p.get("full_name"), p.get("email"), p.get("password"), p.get("phone", ""),
                                   gender=p.get("gender", "") if p.get("gender") in ("m", "f") else "",
                                   height_cm=to_int(p.get("height_cm")), weight_kg=to_float(p.get("weight_kg")),
                                   goal=p.get("goal", "") if p.get("goal") in dict(MemberProfile.GOAL) else "")
            login(request, user)
            stats.log_weight(user, user.profile.weight_kg)        # Nizhat: first point of the weight chart
            messages.success(request, "Account created. You are logged in.")
            plan_id = to_int(p.get("plan"))
            if plan_id:
                return redirect("checkout", plan_id=plan_id)
            return redirect("plans")
        except BookingError as e:
            messages.error(request, e.message)
    return render(request, "booking/register.html", {"plans": plans, "goals": MemberProfile.GOAL,
                                                     "picked": to_int(request.GET.get("plan")), "form": request.POST})


def login_view(request):
    wait = 0
    if request.method == "POST":
        email = (request.POST.get("email") or "").strip().lower()
        wait = lock_seconds(email, client_ip(request))          # Bakhyt: brute force limit
        if wait:
            messages.error(request, f"Too many wrong passwords. Try again in {wait // 60}:{wait % 60:02d}")
        else:
            user = authenticate(request, username=email, password=request.POST.get("password"))
            if user:
                login(request, user)
                if getattr(getattr(user, "profile", None), "must_change_password", False):
                    response = redirect("password_change")      # Ruslan: staff with a temporary password
                else:
                    response = redirect(request.GET.get("next") or HOME.get(get_role(user), "schedule"))
                # Radmir (week 14): a new device takes the language of the account, otherwise the device choice is saved
                profile = getattr(user, "profile", None)
                device = request.COOKIES.get(LANG_COOKIE)
                lang = device or (profile.lang if profile and profile.lang else get_lang(request))
                return remember_lang(request, response, lang)
            messages.error(request, "Wrong email or password")
            left = attempts_left(email)
            wait = lock_seconds(email, client_ip(request))
            if wait:
                messages.error(request, f"Too many wrong passwords. Try again in {wait // 60}:{wait % 60:02d}")
            elif left <= MAX_FAILS - WARN_FROM:
                messages.error(request, f"Attempts left before a 5 minute pause: {left}")
    return render(request, "booking/login.html", {"wait": wait, "email": request.POST.get("email", "")})


def logout_view(request):
    logout(request)
    return redirect("schedule")


# ---------------------------------------------------------------- group classes: book / cancel
@login_required
def book_view(request, session_id):
    if request.method == "POST":
        try:
            book_class(request.user, session_id)
            messages.success(request, "Booked! See you at the class.")
        except BookingError as e:
            messages.error(request, e.message)
            if e.code == "NO_ACTIVE_MEMBERSHIP":
                return redirect("plans")
            if e.code == "CLASS_FULL":
                messages.info(request, "You can join the waiting list. If somebody cancels, you are booked automatically.")
    back = request.POST.get("back", "")
    return redirect(back if back.startswith("/") and not back.startswith("//") else "schedule")   # week 14: from Workouts


# ---------------------------------------------------------------- Radmir (week 13): waiting list, notifications
@login_required
def waitlist_join_view(request, session_id):
    if request.method == "POST":
        try:
            e = join_waitlist(request.user, session_id)
            messages.success(request, f"You are number {e.position()} in the waiting list. We will notify you.")
        except BookingError as e:
            messages.error(request, e.message)
            if e.code == "NO_ACTIVE_MEMBERSHIP":
                return redirect("plans")
    return redirect(request.POST.get("back") or "schedule")


@login_required
def waitlist_leave_view(request, entry_id):
    if request.method == "POST":
        try:
            leave_waitlist(request.user, entry_id)
            messages.success(request, "You left the waiting list.")
        except BookingError as e:
            messages.error(request, e.message)
    return redirect(request.POST.get("back") or "my_bookings")


@login_required
def notifications_view(request):
    items = list(request.user.notifications.all()[:50])
    request.user.notifications.filter(read_at__isnull=True).update(read_at=timezone.now())   # opened = read
    return render(request, "booking/notifications.html", {"items": items})


@login_required
def cancel_view(request, booking_id):
    if request.method == "POST":
        try:
            cancel_booking(request.user, booking_id)
            messages.success(request, "Booking cancelled. The place is free again.")
        except BookingError as e:
            messages.error(request, e.message)
    return redirect("my_bookings")


@login_required
def my_bookings(request):
    from . import class_live
    from .i18n import get_lang
    queue = list(request.user.waitlist.filter(status="waiting", session__start_time__gt=timezone.now())
                 .select_related("session", "session__trainer"))
    class_live.rating_prompts(request.user)                       # Nizhat (week 14): rate the classes
    live = class_live.live_class(request.user)
    now = timezone.now()
    bookings = list(request.user.bookings.select_related("session", "session__trainer", "rating")
                    .order_by("-session__start_time")[:60])
    for b in bookings:
        b.rated = getattr(b, "rating", None) if hasattr(b, "rating") else None
        b.can_rate = (b.status == "attended" and b.rated is None and b.session.end_time() <= now
                      and b.session.end_time() > now - timedelta(days=class_live.RATE_DAYS))
    ctx = {"bookings": bookings, "queue": queue, "live": live, "rate_id": to_int(request.GET.get("rate"))}
    if live:
        s = live.session
        ctx.update({"live_start": int(s.start_time.timestamp()), "live_end": int(s.end_time().timestamp()),
                    "quotes": class_live.quotes_for(get_lang(request), live.id), "quote_every": class_live.QUOTE_EVERY_MIN})
    return render(request, "booking/my_bookings.html", ctx)


@login_required
def rate_class_view(request, booking_id):
    """Nizhat (week 14): 1-5 stars + comment for a group class the member attended."""
    from . import class_live
    if request.method == "POST":
        try:
            class_live.rate_class(request.user, booking_id, request.POST.get("stars"), request.POST.get("comment", ""))
            messages.success(request, "Thank you! The trainer and the manager see your rating.")
        except BookingError as e:
            messages.error(request, e.message)
    return redirect("my_bookings")


# ---------------------------------------------------------------- membership: plans, checkout
def plans_view(request):
    current = pending = None
    if request.user.is_authenticated:
        current = active_membership(request.user)
        pending = Membership.objects.filter(user=request.user, status="pending").select_related("plan").first()
    return render(request, "booking/plans.html", {
        "plans": MembershipPlan.objects.filter(is_active=True).order_by("price"), "current": current, "pending": pending})


@login_required
def checkout_view(request, plan_id):
    plan = MembershipPlan.objects.filter(pk=plan_id, is_active=True).first()
    if not plan:
        messages.error(request, "Plan not found")
        return redirect("plans")
    if request.method == "POST":
        try:
            m = buy_membership(request.user, plan.id, request.POST.get("method"))
            if m.status == "active":
                messages.success(request, "Payment accepted. Membership is active.")
            else:
                messages.success(request, "Almost done. Show your QR code at the front desk and pay in cash.")
            return redirect("pass")
        except BookingError as e:
            messages.error(request, e.message)
            if e.code == "ALREADY_ACTIVE":
                return redirect("pass")
    return render(request, "booking/checkout.html", {"plan": plan})


# ---------------------------------------------------------------- member app (week 13 redesign · Radmir)
WORKOUT_DAYS = [("push", "Push", "Chest, shoulders, triceps"), ("pull", "Pull", "Back, biceps"),
                ("legs", "Legs", "Legs and glutes")]


def membership_context(user):
    membership = active_membership(user)
    today = timezone.localdate()
    return {"membership": membership,
            "pending": Membership.objects.filter(user=user, status="pending").select_related("plan").first(),
            "left": membership.visits_left() if membership else None,
            "used": membership.visits_used() if membership else 0,
            "days_left": (membership.end_date - today).days if membership else 0}


@role_required("member")
def home_view(request):
    """Home tab: membership status, season banner (flames), quick actions, workouts, next class."""
    ctx = membership_context(request.user)
    ctx.update({
        "game": gamification.summary(request.user),
        "plans": MembershipPlan.objects.filter(is_active=True).order_by("price"),
        "workout_days": WORKOUT_DAYS,
        "next_booking": request.user.bookings.filter(status="booked", session__start_time__gt=timezone.now())
                               .select_related("session", "session__trainer").order_by("session__start_time").first(),
        "in_today": GymVisit.objects.filter(user=request.user, day=timezone.localdate()).exists()})
    return render(request, "booking/home.html", ctx)


@role_required("member")
def pass_view(request):
    """Pass tab: full screen barcode for the front desk scanner."""
    profile, _ = MemberProfile.objects.get_or_create(user=request.user)
    ctx = membership_context(request.user)
    from .passcode import STEP, pass_seed
    import time as _time
    ctx.update({"seed": pass_seed(profile).hex(), "step": STEP, "server_ms": int(_time.time() * 1000)})
    ctx.update({"profile": profile, "game": gamification.summary(request.user),
                "in_today": GymVisit.objects.filter(user=request.user, day=timezone.localdate()).exists(),
                "visits": request.user.visits.all()[:5]})
    return render(request, "booking/pass.html", ctx)


@role_required("member")
def flames_view(request):
    """Flames tab: season rules, weekly goal, rating of men / women (Bakhyt's gamification.py)."""
    profile = request.user.profile
    gender = request.GET.get("g") or (profile.gender if profile.gender in ("m", "f") else "m")
    return render(request, "booking/flames.html", {
        "game": gamification.summary(request.user), "gender": gender,
        "board": gamification.leaderboard(gender), "prize_places": gamification.PRIZE_PLACES,
        "week_dots": range(gamification.WEEK_GOAL), "week_goal": gamification.WEEK_GOAL})


@login_required
def profile_view(request):
    """Profile tab with two parts like Invictus: "My profile" (statistics) and "My membership"."""
    profile = getattr(request.user, "profile", None)
    if request.method == "POST" and profile:
        p = request.POST
        first, _, last = (p.get("full_name") or "").strip().partition(" ")
        request.user.first_name, request.user.last_name = first, last
        request.user.save()
        profile.phone = p.get("phone", "")[:20]
        profile.gender = p.get("gender") if p.get("gender") in ("m", "f") else ""
        profile.height_cm, profile.weight_kg = to_int(p.get("height_cm")), to_float(p.get("weight_kg"))
        profile.goal = p.get("goal") if p.get("goal") in dict(MemberProfile.GOAL) else ""
        profile.save()
        stats.log_weight(request.user, profile.weight_kg)            # Nizhat: weight history
        messages.success(request, "Profile saved.")
        return redirect(f"{reverse('profile')}?tab=edit")
    tab = request.GET.get("tab", "stats")
    if get_role(request.user) != "member" or tab not in ("stats", "membership", "edit"):
        tab = "edit"                                                 # staff: only personal data
    ctx = {"profile": profile, "goals": MemberProfile.GOAL, "tab": tab}
    trainer = getattr(request.user, "trainer", None)
    if get_role(request.user) == "trainer" and trainer:            # Nizhat (week 14): the trainer sees his results
        from . import class_live
        from .i18n import get_lang
        ctx["coach"] = class_live.trainer_page(trainer)
        ctx["coach_quote"] = class_live.quotes_for(get_lang(request), str(timezone.localdate()))[0]
    if get_role(request.user) == "member":
        today = timezone.localdate()
        year, month = to_int(request.GET.get("y")) or today.year, to_int(request.GET.get("m")) or today.month
        if not 1 <= month <= 12:
            year, month = today.year, today.month
        ctx.update(membership_context(request.user))
        m = ctx["membership"]
        ctx["refund_ok"], ctx["refund_reason"] = refund_info(m) if m else (False, "")
        game = gamification.summary(request.user)
        ctx.update({
            "game": game, "initials": "".join(w[:1] for w in request.user.get_full_name().split()[:2]).upper() or "Q",
            "total_visits": request.user.visits.count(),
            "total_classes": request.user.bookings.filter(status="attended").count(),
            "calendar": stats.month_calendar(request.user, year, month),
            "month": stats.month_numbers(request.user, year, month),
            "prev": stats.shift_month(year, month, -1), "next": stats.shift_month(year, month, 1),
            "weeks": stats.weeks_chart(request.user), "weight": stats.weight_chart(request.user),
            "history": Membership.objects.filter(user=request.user).select_related("plan").order_by("-start_date")[:5],
            "weekdays": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]})
        ctx["rings"] = [ring(ctx["total_visits"], 30, "Workouts"), ring(ctx["total_classes"], 10, "Classes"),
                        ring(game["flames"], game["level"]["next"] or game["flames"] or 1, "Flames")]
    return render(request, "booking/profile.html", ctx)


def ring(value, goal, label):
    """Circle progress for the profile (SVG stroke-dasharray, circle length 2*pi*44 = 276)."""
    pct = min(value / goal, 1) if goal else 0
    return {"value": value, "label": label, "dash": round(276 * pct, 1)}


@role_required("member")
def membership_cancel_view(request, membership_id):
    """Radmir (week 13): cancel a cash reservation or get the money back."""
    if request.method == "POST":
        try:
            m, was_paid = cancel_membership(request.user, membership_id)
            messages.success(request, "Membership cancelled. The money goes back to the same card or Kaspi."
                             if was_paid else "Reservation cancelled.")
        except BookingError as e:
            messages.error(request, e.message)
    return redirect("profile")


@role_required("member")
def delete_account_view(request):
    """Ruslan: the member deletes the account from the profile page."""
    if request.method == "POST":
        delete_account(request.user)
        logout(request)
        messages.success(request, "Your account is closed. Future bookings were cancelled.")
    return redirect("schedule")


def trainer_upcoming(trainer, now):
    """Ruslan (week 14): classes where the trainer is the main trainer or a co-trainer."""
    return (ClassSession.objects.filter(Q(trainer=trainer) | Q(co_trainers=trainer), start_time__gt=now,
                                        status="scheduled").distinct().order_by("start_time"))


def trainers_view(request):
    trainers = Trainer.objects.all().order_by("full_name")
    now = timezone.now()
    for t in trainers:
        t.upcoming = trainer_upcoming(t, now)[:4]
    return render(request, "booking/trainers.html", {"trainers": trainers})


@role_required("member")
def workouts_view(request):
    """Askhat (week 14): personal training, tab "Today": group classes that fit (better together), the workout
    of the day from the research table, start -> tick exercises -> finish with 1-5 stars."""
    from . import workout_plan as wp
    lang = get_lang(request)
    done_today = request.user.workouts.filter(day=timezone.localdate(), status="finished").first()
    open_today = request.user.workouts.filter(day=timezone.localdate()).exclude(status="finished").first()
    workout = open_today or (None if done_today and not request.GET.get("again") else wp.today_workout(request.user))
    program = wp.get_program(request.user)
    ctx = {"profile": request.user.profile, "workout": workout, "done_today": done_today, "program": program,
           "day_title": wp.DAY_TITLE.get(workout.program_day, "") if workout else "",
           "items": wp.describe(workout.items, lang) if workout else [],
           "groups": wp.group_suggestions(request.user), "beginner": wp.visits_30(request.user) < wp.BEGINNER_VISITS,
           "favorites": request.user.favorites.count()}
    from . import ai_coach                                            # Radmir (week 14): AI redo, 3 per day
    ctx.update({"ai_on": ai_coach.ai_enabled(), "ai_left": max(ai_coach.DAILY_LIMIT - ai_coach.answers_today(request.user), 0),
                "ai_limit": ai_coach.DAILY_LIMIT})
    if workout:
        ctx["done_count"] = sum(1 for i in ctx["items"] if i["done"])
    return render(request, "booking/workouts.html", ctx)


@role_required("member")
def workout_action(request, workout_id, action):
    """start / item (tick one exercise) / finish (stars + comment). fetch() gets JSON, a normal form gets a redirect."""
    from django.http import JsonResponse
    from . import workout_plan as wp
    if request.method != "POST":
        return redirect("workouts")
    ajax = request.headers.get("x-requested-with") == "fetch"
    if action == "start":
        wp.start_workout(request.user, workout_id)
    elif action == "item":
        w = wp.toggle_item(request.user, workout_id, to_int(request.POST.get("i")) or 0)
        if ajax:
            return JsonResponse({"ok": bool(w), "done": sum(1 for i in w.items if i.get("done")) if w else 0})
    elif action == "ai":                                             # Radmir (week 14): redo with AI + wish
        from . import ai_coach
        w = request.user.workouts.filter(pk=workout_id).first()
        if w:
            try:
                _, used_ai = ai_coach.redo_workout(request.user, w, get_lang(request), request.POST.get("wish", ""))
                if used_ai:
                    messages.success(request, "QUAT Coach rebuilt your workout.")
            except RuntimeError as e:
                messages.error(request, str(e))
    elif action == "finish":
        try:
            if wp.finish_workout(request.user, workout_id, request.POST.get("rating"), request.POST.get("comment")):
                messages.success(request, "Workout saved. Your rating helps to choose the next one.")
        except ValueError as e:
            messages.error(request, str(e))
    return redirect("workouts")


@role_required("member")
def program_view(request):
    """Askhat (week 14): days per week -> type of program (the code recommends one)."""
    from . import workout_plan as wp
    program = wp.get_program(request.user)
    if request.method == "POST":
        days = to_int(request.POST.get("days")) or program.days_per_week
        program.days_per_week = min(max(days, 2), 6)
        split = request.POST.get("split")
        program.split = split if split in wp.SPLIT_DAYS else wp.recommend_split(program.days_per_week)
        program.save()
        request.user.workouts.filter(status="planned").delete()        # the suggestion of today follows the new program
        messages.success(request, "Program saved.")
        return redirect("workout_program")
    days = to_int(request.GET.get("days")) or program.days_per_week
    days = min(max(days, 2), 6)
    split = request.GET.get("split") if request.GET.get("split") in wp.SPLIT_DAYS else (
        program.split if days == program.days_per_week else wp.recommend_split(days))
    preview = type(program)(user=request.user, days_per_week=days, split=split)
    return render(request, "booking/workout_program.html", {
        "program": program, "days": days, "split": split, "recommended": wp.recommend_split(days),
        "splits": type(program).SPLITS, "week": wp.week_plan(request.user, preview), "day_range": range(2, 7)})


@role_required("member")
def exercises_view(request):
    """Askhat (week 14): library of all exercises: photo, description, muscles, filters, favorites."""
    from .ai_prompts import load_exercises
    from . import workout_plan as wp
    lang = get_lang(request)
    goal = request.user.profile.goal or "fit"
    fav = set(request.user.favorites.values_list("exercise", flat=True))
    rows = []
    for e in sorted(load_exercises()["exercises"], key=lambda e: (-e["tier"][goal], e["name"]["en"])):
        rows.append({"id": e["id"], "name": e["name"].get(lang) or e["name"]["en"], "group": e["group"],
                     "group_label": wp.GROUP_LABEL[e["group"]], "equipment": e["equipment"],
                     "equipment_label": wp.EQUIPMENT_LABEL[e["equipment"]], "level": e.get("level", ""),
                     "tier": e["tier"][goal], "photo": e.get("photo"), "fav": e["id"] in fav,
                     "desc": (e.get("desc") or {}).get(lang) or (e.get("desc") or {}).get("en", ""),
                     "muscles": [wp.MUSCLE_LABEL.get(m, m) for m in e.get("muscles", [])]})
    return render(request, "booking/exercises.html", {
        "rows": rows, "groups": wp.GROUP_LABEL, "equipment": wp.EQUIPMENT_LABEL, "fav_count": len(fav),
        "goal": request.user.profile.get_goal_display() or "Stay fit"})


@role_required("member")
def favorite_view(request, exercise_id):
    from django.http import JsonResponse
    from . import workout_plan as wp
    if request.method != "POST":
        return redirect("exercises")
    try:
        on = wp.toggle_favorite(request.user, exercise_id)
    except ValueError as e:
        return JsonResponse({"ok": False, "error": str(e)}, status=404)
    if request.headers.get("x-requested-with") == "fetch":
        return JsonResponse({"ok": True, "fav": on})
    return redirect("exercises")


# ---------------------------------------------------------------- trainer: own classes, attendance
@role_required("trainer")
def trainer_view(request):
    """Radmir (week 14): "My classes" of the trainer = live list of people.
    Before, the page showed only the booking status, and a scan more than 2 hours before the class was not
    visible until the class ended. Now every person shows the pass scan of that day (turnstile or front desk):
    the trainer sees at once who is in the gym. Buttons are needed only if somebody came without a scan."""
    close_finished_classes()                  # Ruslan: ended classes get attended / no-show from the scans
    now = timezone.now()
    since = now - timedelta(hours=12)
    if get_role(request.user) == "admin":
        sessions = ClassSession.objects.filter(start_time__gt=since, status="scheduled")
    else:
        sessions = trainer_classes(request.user).filter(start_time__gt=since, status="scheduled")
    sessions = list(sessions.select_related("trainer").prefetch_related("co_trainers").order_by("start_time")[:30])
    for s in sessions:
        day = timezone.localtime(s.start_time).date()
        s.people = list(s.bookings.exclude(status="cancelled").select_related("user").order_by("booked_at"))
        scans = dict(GymVisit.objects.filter(day=day, user__in=[b.user for b in s.people])
                     .values_list("user_id", "checked_at"))
        s.live = s.start_time <= now < s.end_time()
        s.over = s.end_time() <= now
        s.today = day == timezone.localdate()
        for b in s.people:
            b.scan = scans.get(b.user_id)
        s.in_gym = sum(1 for b in s.people if b.scan or b.status == "attended")
    return render(request, "booking/trainer.html", {"sessions": sessions,
                                                    "auto_refresh": any(x.today and not x.over for x in sessions)})


@role_required("trainer")
def mark_view(request, booking_id):
    if request.method == "POST":
        try:
            b = mark_attendance(request.user, booking_id, request.POST.get("status"))
            messages.success(request, f"{b.user.get_full_name() or b.user.username}: {b.status}")
        except BookingError as e:
            messages.error(request, e.message)
    return redirect("trainer")


# ---------------------------------------------------------------- front desk: scan barcode, entry, cash
@role_required("reception")
def desk_view(request):
    code = (request.GET.get("code") or "").strip()
    member = membership = pending = None
    in_today = False
    today = timezone.localdate()
    if code:
        try:
            member = find_member(code)
            membership = active_membership(member)
            pending = Membership.objects.filter(user=member, status="pending").select_related("plan").first()
            in_today = GymVisit.objects.filter(user=member, day=today).exists()
        except BookingError as e:
            messages.error(request, e.message)
    return render(request, "booking/desk.html", {
        "code": code, "member": member, "membership": membership, "pending": pending, "in_today": in_today,
        "left": membership.visits_left() if membership else None,
        "today_visits": GymVisit.objects.filter(day=today).select_related("user", "membership__plan").order_by("-checked_at"),
        "waiting": Membership.objects.filter(status="pending").select_related("user", "plan")})


@role_required("reception")
def desk_checkin(request):
    code = request.POST.get("code", "")
    if request.method == "POST":
        try:
            visit, counted = check_in(request.user, code)
            log_scan("desk", request.user, visit.user, True, "visit" if counted else "again")   # Bakhyt (week 14)
            code = visit.user.profile.code                          # show the card by the number, not the long QR
            name = visit.user.get_full_name() or visit.user.username
            if counted:
                messages.success(request, f"{name}: entry allowed. Visit counted for today.")
            else:
                messages.success(request, f"{name}: entry allowed. Already counted today, no new visit.")
        except BookingError as e:
            messages.error(request, e.message)
            try:
                member = find_member(code)
                code = member.profile.code
            except BookingError:
                member = None
            log_scan("desk", request.user, member, False, e.code)
    return redirect(f"{reverse('desk')}?code={code}")


@role_required("reception")
def desk_cancel(request, membership_id):
    """Radmir (week 13): the member changed his mind at the front desk, the cash reservation is cancelled."""
    code = request.POST.get("code", "")
    if request.method == "POST":
        try:
            cancel_membership(request.user, membership_id, by_staff=request.user)
            messages.success(request, "Reservation cancelled.")
        except BookingError as e:
            messages.error(request, e.message)
    return redirect(f"{reverse('desk')}?code={code}")


@role_required("reception")
def desk_activate(request, membership_id):
    code = request.POST.get("code", "")
    if request.method == "POST":
        try:
            m = activate_cash(request.user, membership_id)
            messages.success(request, f"Cash accepted. {m.plan.name} is active until {m.end_date:%d.%m.%Y}.")
        except BookingError as e:
            messages.error(request, e.message)
    return redirect(f"{reverse('desk')}?code={code}")


# ---------------------------------------------------------------- admin: reports
@staff_member_required
def report_view(request):
    """Nizhat: which classes lose places because people book and do not come + basic statistics."""
    close_finished_classes()
    rows = (ClassSession.objects.values("class_name")
            .annotate(total=Count("bookings", filter=~Q(bookings__status="cancelled")),
                      no_shows=Count("bookings", filter=Q(bookings__status="no-show")),
                      cancelled=Count("bookings", filter=Q(bookings__status="cancelled")))
            .order_by("-no_shows"))
    for r in rows:
        r["pct"] = round(100 * r["no_shows"] / r["total"], 1) if r["total"] else 0
    revenue = (Payment.objects.filter(status="paid").values("membership__plan__name", "method")
               .annotate(n=Count("id"), total=Sum("amount")).order_by("-total"))
    from . import class_live                                            # Nizhat (week 14)
    class_live.notify_month_report()
    today = timezone.localdate()
    trainers = []
    for t in Trainer.objects.order_by("full_name"):
        r = class_live.trainer_stats(t, today - timedelta(days=30), today + timedelta(days=1))
        if r["sessions"]:
            r["trainer"] = t
            trainers.append(r)
    prev = today.replace(day=1) - timedelta(days=1)
    return render(request, "booking/report.html", {
        "trainers": trainers, "prev_month": prev,
        "dash": stats.club_dashboard(),                                     # Nizhat (week 13): dashboard
        "winners": {"f": gamification.leaderboard("f", limit=gamification.PRIZE_PLACES),
                    "m": gamification.leaderboard("m", limit=gamification.PRIZE_PLACES)},
        "rows": rows, "revenue": revenue,
        "visits_today": GymVisit.objects.filter(day=timezone.localdate()).count(),
        "active_members": Membership.objects.filter(status="active", end_date__gte=timezone.localdate()).count(),
        "pending_cash": Membership.objects.filter(status="pending").count(),
        "bookings_active": Booking.objects.filter(status="booked").count()})


# ---------------------------------------------------------------- language switch EN / RU / KK / ZH (texts: Askhat, booking/i18n*.py)
def back_or(request, default="schedule"):
    back = request.META.get("HTTP_REFERER") or ""
    return redirect(back if back.startswith(("http://" + request.get_host(), "https://" + request.get_host())) else default)


def set_lang(request, code):
    """Radmir (week 14): session + cookie for a year + account, so the language is not lost (see i18n.get_lang)."""
    return remember_lang(request, back_or(request), code)


THEMES = ("dark", "light", "auto")


def set_theme(request, mode):
    """Radmir (week 14): dark / light / like the phone. Saved in a cookie on this device.
    With JavaScript the page changes at once without this request (app.js), this URL is the fallback."""
    response = back_or(request)
    response.set_cookie("theme", mode if mode in THEMES else "dark", max_age=60 * 60 * 24 * 365, samesite="Lax")
    return response


# ---------------------------------------------------------------- Ruslan: staff accounts (admin only)
STAFF_LABEL = {"trainer": "Trainer", "reception": "Front desk / cashier", "admin": "Manager",
               "gate": "Turnstile tablet"}            # week 14 · Bakhyt


@role_required()                     # no roles listed = only the admin
def staff_view(request):
    created = None
    if request.method == "POST":
        p = request.POST
        try:
            user, password = create_staff(request.user, p.get("full_name"), p.get("email"), p.get("role"),
                                          p.get("phone", ""), p.get("specialization", ""))
            created = {"user": user, "password": password, "role": STAFF_LABEL[user.profile.role]}
            messages.success(request, "Staff account created.")
        except BookingError as e:
            messages.error(request, e.message)
    role_filter = request.GET.get("role", "")   # do not call it "role": that name is the user role in every template
    staff = (User.objects.filter(profile__role__in=STAFF_ROLES).select_related("profile", "trainer")
             .order_by("-is_active", "profile__role", "first_name"))
    if role_filter in STAFF_ROLES:
        staff = staff.filter(profile__role=role_filter)
    counts = {r: User.objects.filter(profile__role=r, is_active=True).count() for r in STAFF_ROLES}
    for u in staff:
        u.role_label = STAFF_LABEL[u.profile.role]
        if getattr(u, "trainer", None):                          # Ruslan (week 14): link to his classes
            u.classes_count = trainer_upcoming(u.trainer, timezone.now()).count()
    return render(request, "booking/staff.html", {
        "staff": staff, "created": created, "role_filter": role_filter, "counts": counts, "labels": STAFF_LABEL,
        "form": request.POST if request.method == "POST" and not created else {}})


@role_required()
def staff_action(request, user_id):
    if request.method == "POST":
        action = request.POST.get("action")
        try:
            if action in ("block", "unblock"):
                u = set_staff_active(request.user, user_id, action == "unblock")
                messages.success(request, f"{u.get_full_name()}: {'active' if u.is_active else 'blocked'}")
            elif action == "reset":
                u, password = reset_staff_password(request.user, user_id)
                return render(request, "booking/staff.html", {
                    "staff": [], "created": {"user": u, "password": password, "role": STAFF_LABEL[u.profile.role],
                                             "reset": True}, "labels": STAFF_LABEL, "counts": {}, "form": {}})
        except BookingError as e:
            messages.error(request, e.message)
    return redirect("staff")


@login_required
def password_change_view(request):
    """Ruslan: a staff member with a temporary password sets an own password (also open for everyone)."""
    if request.method == "POST":
        p = request.POST
        if not request.user.check_password(p.get("current", "")):
            messages.error(request, "Current password is wrong")
        elif len(p.get("new", "")) < 8:
            messages.error(request, "Password must have at least 8 characters")
        elif p.get("new") != p.get("again"):
            messages.error(request, "The two new passwords are different")
        elif p.get("new") == p.get("current"):
            messages.error(request, "The new password must be different from the temporary one")
        else:
            request.user.set_password(p["new"])
            request.user.save()
            update_session_auth_hash(request, request.user)          # stay logged in
            profile = getattr(request.user, "profile", None)
            if profile and profile.must_change_password:
                profile.must_change_password = False
                profile.save(update_fields=["must_change_password"])
            messages.success(request, "Password changed.")
            return redirect(HOME.get(get_role(request.user), "schedule"))
    return render(request, "booking/password_change.html")


# ---------------------------------------------------------------- PWA: install on the phone (Radmir, week 13)
def manifest_view(request):
    """Web app manifest: name, icons, colors. The phone shows "Add to Home screen" and opens the site
    full screen without the browser bar."""
    from django.http import JsonResponse
    from django.templatetags.static import static
    icons = [{"src": static(f"booking/icons/icon-{s}.png"), "sizes": f"{s}x{s}", "type": "image/png"} for s in (192, 512)]
    icons.append({"src": static("booking/icons/maskable-512.png"), "sizes": "512x512", "type": "image/png",
                  "purpose": "maskable"})
    data = {"name": "QUAT gym", "short_name": "QUAT", "description": "Gym membership, pass, classes and flames",
            "start_url": "/home/?source=pwa", "scope": "/", "display": "standalone", "orientation": "portrait",
            "background_color": "#0B0B0C", "theme_color": "#0B0B0C", "lang": "en", "icons": icons,
            "shortcuts": [{"name": "My pass", "url": "/pass/"}, {"name": "Classes", "url": "/"}]}
    return JsonResponse(data, content_type="application/manifest+json")


def service_worker_view(request):
    """The service worker must come from the root of the site to control every page."""
    from pathlib import Path
    from django.http import HttpResponse
    js = (Path(__file__).resolve().parent / "static" / "booking" / "sw.js").read_text(encoding="utf-8")
    response = HttpResponse(js, content_type="application/javascript")
    response["Service-Worker-Allowed"] = "/"
    response["Cache-Control"] = "no-cache"
    return response


def offline_view(request):
    return render(request, "booking/offline.html")


# ---------------------------------------------------------------- Ruslan (week 14): classes and trainers for the admin
def class_form_choices():
    """Days (today + 60) and times (06:00-22:45 every 15 min) as lists: the page shows our dropdowns, not
    the system date picker."""
    today = timezone.localdate()
    days = [(today + timedelta(days=i)) for i in range(61)]
    times = [f"{h:02d}:{m:02d}" for h in range(6, 23) for m in (0, 15, 30, 45)]
    return {"days": days, "times": times, "durations": DURATIONS, "repeats": range(1, REPEAT_MAX + 1),
            "trainers": active_trainers()}


def read_class_form(p):
    from datetime import datetime
    try:
        day = datetime.strptime(p.get("day", ""), "%Y-%m-%d").date()
        hh, mm = (int(x) for x in p.get("time", "").split(":"))
        start = timezone.make_aware(datetime(day.year, day.month, day.day, hh, mm))
    except ValueError:
        start = None
    return {"class_name": p.get("class_name"), "room": p.get("room"), "start_time": start,
            "duration_min": p.get("duration_min"), "capacity": p.get("capacity"), "trainer": p.get("trainer"),
            "co_trainers": p.getlist("co_trainers"), "repeat": p.get("repeat")}


@role_required()                     # only the admin / manager
def classes_view(request):
    """Schedule management: new class (one time or every week), list of the next 14 days, problems to solve."""
    if request.method == "POST":
        try:
            created = save_class(request.user, read_class_form(request.POST))
            messages.success(request, f"Saved: {len(created)} classes." if len(created) > 1 else "Class saved.")
            return redirect("classes")
        except BookingError as e:
            messages.error(request, e.message)
    now = timezone.now()
    trainer_id = to_int(request.GET.get("trainer"))
    days = to_int(request.GET.get("days")) or 14
    qs = (ClassSession.objects.filter(start_time__gt=now - timedelta(hours=3), start_time__lt=now + timedelta(days=days))
          .select_related("trainer", "trainer__user").prefetch_related("co_trainers")
          .annotate(taken=Count("bookings", filter=Q(bookings__status="booked"))).order_by("start_time"))
    if trainer_id:
        qs = qs.filter(id__in=ClassSession.objects.filter(Q(trainer_id=trainer_id) | Q(co_trainers=trainer_id)).values("id"))
    groups, problems = [], []
    for s in qs:
        s.blocked = bool(s.trainer.user_id and not s.trainer.user.is_active)
        if s.status == "scheduled" and s.blocked:
            problems.append(s)
        day = timezone.localtime(s.start_time).date()
        if not groups or groups[-1]["day"] != day:
            groups.append({"day": day, "items": []})
        groups[-1]["items"].append(s)
    form = request.POST if request.method == "POST" else {}
    ctx = {"groups": groups, "problems": problems, "trainer_id": trainer_id, "period": days, "form": form,
           "periods": (7, 14, 30, 60),
           "form_co": [to_int(x) for x in (request.POST.getlist("co_trainers") if form else [])],
           "all_trainers": Trainer.objects.order_by("full_name")}
    ctx.update(class_form_choices())
    return render(request, "booking/classes.html", ctx)


@role_required()
def class_edit_view(request, session_id):
    s = (ClassSession.objects.filter(pk=session_id).select_related("trainer").prefetch_related("co_trainers").first())
    if not s:
        messages.error(request, "Class not found")
        return redirect("classes")
    if request.method == "POST":
        try:
            if request.POST.get("action") == "cancel":
                cancel_class(request.user, s.id, request.POST.get("reason", ""))
                messages.success(request, "Class cancelled. Members and trainers got a notification.")
                return redirect("classes")
            save_class(request.user, read_class_form(request.POST), session_id=s.id)
            messages.success(request, "Class saved.")
            return redirect("class_edit", session_id=s.id)
        except BookingError as e:
            messages.error(request, e.message)
    local = timezone.localtime(s.start_time)
    form = request.POST if request.method == "POST" else {
        "class_name": s.class_name, "room": s.room, "day": local.date().isoformat(), "time": f"{local:%H:%M}",
        "duration_min": str(s.duration_min), "capacity": s.capacity, "trainer": str(s.trainer_id)}
    co = ([to_int(x) for x in request.POST.getlist("co_trainers")] if request.method == "POST"
          else [t.pk for t in s.co_trainers.all()])
    ctx = {"s": s, "form": form, "form_co": co, "people": s.bookings.exclude(status="cancelled").select_related("user"),
           "queue": s.waitlist.filter(status="waiting").select_related("user"),
           "editable": s.status == "scheduled" and s.end_time() > timezone.now(),
           "started": s.start_time <= timezone.now()}
    ctx.update(class_form_choices())
    if local.date() not in ctx["days"]:                       # a class further than 60 days: keep its day in the list
        ctx["days"] = [local.date()] + ctx["days"]
    return render(request, "booking/class_edit.html", ctx)


@role_required()
def reassign_view(request):
    if request.method == "POST":
        try:
            moved, skipped = reassign_trainer(request.user, request.POST.get("from"), request.POST.get("to"))
            messages.success(request, f"Moved: {len(moved)} classes.")
            for s in skipped:
                when = timezone.localtime(s.start_time)
                messages.error(request, f"Not moved, the trainer is busy: {s.class_name} {when:%d.%m %H:%M}")
        except BookingError as e:
            messages.error(request, e.message)
    return redirect("classes")


# ---------------------------------------------------------------- Bakhyt (week 14): turnstile tablet, new QR code
@role_required("gate", "reception")
def gate_view(request):
    """Full screen camera for the tablet at the turnstile. Green = come in, red = go to the front desk."""
    return render(request, "booking/gate.html", {"recent": __import__("booking.models", fromlist=["ScanLog"])
                  .ScanLog.objects.filter(place="gate").select_related("user")[:6]})


@role_required("gate", "reception")
def gate_check_view(request):
    from django.http import JsonResponse
    if request.method != "POST":
        return JsonResponse({"ok": False, "title": "POST only"}, status=405)
    data = gate_check(request.user, request.POST.get("code", ""))
    from .i18n import get_lang, translate
    lang = get_lang(request)
    if lang != "en":                       # the JSON is not HTML, so the middleware does not translate it
        data = {k: translate(v, lang) if isinstance(v, str) and k != "name" else v for k, v in data.items()}
    return JsonResponse(data)


@login_required
def reissue_pass_view(request):
    """Member: "my QR code was shared / phone lost". Front desk: the same for the member on the screen."""
    if request.method == "POST":
        if get_role(request.user) in ("reception", "admin") and request.POST.get("code"):
            try:
                member = find_member(request.POST["code"])
                reissue_pass(member)
                messages.success(request, "New QR code issued. The old one does not work any more.")
                return redirect(f"{reverse('desk')}?code={member.profile.code}")
            except BookingError as e:
                messages.error(request, e.message)
                return redirect("desk")
        if get_role(request.user) == "member":
            reissue_pass(request.user)
            messages.success(request, "New QR code issued. The old one does not work any more.")
    return redirect("pass")


# ---------------------------------------------------------------- Nizhat (week 14): month report for the manager
@staff_member_required
def month_report_view(request):
    from . import class_live
    today = timezone.localdate()
    prev = today.replace(day=1) - timedelta(days=1)
    year, month = to_int(request.GET.get("y")) or prev.year, to_int(request.GET.get("m")) or prev.month
    if not 1 <= month <= 12:
        year, month = prev.year, prev.month
    rep = class_live.month_report(year, month)
    rep.update({"prev": stats.shift_month(year, month, -1), "next": stats.shift_month(year, month, 1),
                "title": f"{rep['start']:%B %Y}"})
    return render(request, "booking/month_report.html", rep)

"""
Login protection · Bakhyt (Architecture & Security, week 13)

Problem: anyone can try passwords again and again (brute force).
Rule:   5 wrong passwords in a row for one email -> this email is locked for 5 minutes.
        30 wrong passwords from one IP in 15 minutes -> this IP is locked for 15 minutes
        (stops one computer that tries many different emails).
Where:  every attempt is a row in the table LoginAttempt (email, IP, success, time).
        A correct password starts the count again. The admin can unlock an email in /admin/.
How:    LockoutBackend checks the lock BEFORE the password is checked, so it works for our login page
        and for the Django admin login. The signals below write every attempt into the table.
"""
from datetime import timedelta

from django.contrib.auth.backends import ModelBackend
from django.contrib.auth.hashers import PBKDF2PasswordHasher
from django.contrib.auth.signals import user_logged_in, user_login_failed
from django.dispatch import receiver
from django.utils import timezone

MAX_FAILS = 5                       # wrong passwords in a row for one email
LOCK_TIME = timedelta(minutes=5)
WARN_FROM = 3                       # after the 3rd mistake we show how many attempts are left
IP_MAX_FAILS = 30
IP_WINDOW = timedelta(minutes=15)


def client_ip(request):
    if request is None:
        return None
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")      # behind nginx on the server
    return (forwarded.split(",")[0].strip() or request.META.get("REMOTE_ADDR")) or None


def normalize(username):
    return (username or "").strip().lower()[:150]


def fails_in_a_row(username):
    """Wrong attempts after the last correct login (or admin unlock), newest first."""
    from .models import LoginAttempt
    rows = LoginAttempt.objects.filter(username=normalize(username)).order_by("-created_at")[:MAX_FAILS + 1]
    out = []
    for r in rows:
        if r.success:
            break
        out.append(r)
    return out


def lock_seconds(username, ip=None):
    """0 = login allowed. Otherwise seconds until the next try."""
    from .models import LoginAttempt
    now = timezone.now()
    fails = fails_in_a_row(username)
    wait = 0
    if len(fails) >= MAX_FAILS:
        wait = (fails[0].created_at + LOCK_TIME - now).total_seconds()
    if ip:
        recent = LoginAttempt.objects.filter(ip=ip, success=False, created_at__gte=now - IP_WINDOW)
        if recent.count() >= IP_MAX_FAILS:
            first = recent.order_by("-created_at")[IP_MAX_FAILS - 1]
            wait = max(wait, (first.created_at + IP_WINDOW - now).total_seconds())
    return max(int(wait + 0.999), 0)


def attempts_left(username):
    return max(MAX_FAILS - len(fails_in_a_row(username)), 0)


class LockoutBackend(ModelBackend):
    """Normal Django login, but a locked email or IP is refused without checking the password."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        if username and lock_seconds(username, client_ip(request)):
            return None
        return super().authenticate(request, username=username, password=password, **kwargs)


@receiver(user_login_failed)
def _failed(sender, credentials, request=None, **kwargs):
    from .models import LoginAttempt
    username = normalize(credentials.get("username"))
    if username:
        LoginAttempt.objects.create(username=username, ip=client_ip(request), success=False)


@receiver(user_logged_in)
def _ok(sender, request, user, **kwargs):
    from .models import LoginAttempt
    LoginAttempt.objects.create(username=normalize(user.get_username()), ip=client_ip(request), success=True)


class FastTestHasher(PBKDF2PasswordHasher):
    """Only for `manage.py test`: same algorithm (pbkdf2_sha256), fewer rounds, so 40 tests run in seconds."""
    iterations = 1000

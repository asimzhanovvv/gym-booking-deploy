"""
QR pass · Bakhyt (Architecture & Security, week 14)

The barcode of week 13 was only the member number: anybody could type 10000001 or print a barcode.
Week 14 (1): a QR code with a signature, QUAT1.<code>.<signature>. It was the same picture every day, so a
screenshot sent to a friend opened the turnstile too.

Week 14 (2): the QR code is DYNAMIC, like in bank apps. It changes every 30 seconds:

    QUAT2.<member code>.<time window>.<signature>
    time window = unix time // 30
    signature   = first 12 letters (base32) of HMAC-SHA256(seed, "<time window>")
    seed        = HMAC-SHA256(SECRET_KEY, "quat-seed:<code>:<pass version>")   (32 bytes, one per member)

  * the phone builds the code itself from the seed (static/booking/pass.js), so the pass works without internet;
  * the server accepts the current window and the 2 before it (about 1-1.5 minutes), so a screenshot or a photo
    of somebody's phone is refused soon after;
  * the turnstile lets every code in only ONCE (ScanLog.token), so even a fresh photo does not open it twice;
  * the old fixed QUAT1 codes are refused: "open the pass in the app again";
  * pass_version: "New QR code" changes the seed, the old phone / copied seed stops working at once;
  * the secret key never leaves the server; the seed of one member cannot make codes for another member.
"""
import base64
import hashlib
import hmac
import time

from django.conf import settings

PREFIX = "QUAT2"
OLD_PREFIX = "QUAT1"
STEP = 30                  # seconds one code lives on the screen
PAST, FUTURE = 2, 1        # windows accepted before / after "now": slow scan, phone clock a bit off


def window_now(at=None):
    return int((time.time() if at is None else at) // STEP)


def pass_seed(profile):
    """Secret of one member (bytes). Given to the member's own pass page only."""
    msg = f"quat-seed:{profile.code}:{profile.pass_version}".encode()
    return hmac.new(settings.SECRET_KEY.encode(), msg, hashlib.sha256).digest()


def _sig(seed, window):
    digest = hmac.new(seed, str(window).encode(), hashlib.sha256).digest()
    return base64.b32encode(digest).decode()[:12]


def qr_payload(profile, window=None):
    """Text inside the member's QR code right now (or in the given time window)."""
    w = window_now() if window is None else window
    return f"{PREFIX}.{profile.code}.{w}.{_sig(pass_seed(profile), w)}"


def read_scan(text, at=None):
    """Returns (member code or email, signed). Signed = a valid, fresh QR of our system.
    Raises ValueError("bad" / "expired" / "old") for a QR that looks like ours but cannot be accepted."""
    text = (text or "").strip()
    upper = text.upper()
    if upper.startswith(OLD_PREFIX + "."):
        raise ValueError("old")                          # fixed QR of the first version: no longer accepted
    if upper.startswith(PREFIX + "."):
        parts = text.split(".")
        if len(parts) != 4 or not parts[1].isdigit() or not parts[2].isdigit():
            raise ValueError("bad")
        from .models import MemberProfile
        try:
            profile = MemberProfile.objects.get(user_id=int(parts[1]) - 10000000)
        except MemberProfile.DoesNotExist:
            raise ValueError("bad")
        w = int(parts[2])
        if not hmac.compare_digest(parts[3].upper(), _sig(pass_seed(profile), w)):
            raise ValueError("bad")                      # fake, or made before "New QR code"
        now = window_now(at)
        if not now - PAST <= w <= now + FUTURE:
            raise ValueError("expired")                  # screenshot / photo from earlier
        return parts[1], True
    return text, False


def scan_token(text):
    """One code = one entry at the turnstile: "<member code>.<time window>" of a valid QUAT2 code."""
    parts = (text or "").strip().split(".")
    return f"{parts[1]}.{parts[2]}" if len(parts) == 4 else ""

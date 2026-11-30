"""
QR pass · Bakhyt (Architecture & Security, week 14)

The barcode of week 13 was only the member number: anybody could type 10000001 or print a barcode.
Now the pass is a QR code with a signature:  QUAT1.<member code>.<signature>
signature = first 12 letters of HMAC-SHA256(SECRET_KEY, "quat-pass:<code>:<pass version>") in base32.

  * the secret key is only on the server, so a QR code cannot be made by hand;
  * the turnstile (/gate/) accepts ONLY signed codes; the front desk may still type the 8 digits or the email
    (the cashier sees the person and the photo of the name);
  * pass_version lets the admin "re-issue" a lost / shared pass: old QR codes stop working at once.
"""
import base64
import hashlib
import hmac

from django.conf import settings

PREFIX = "QUAT1"


def _sign(code, version):
    msg = f"quat-pass:{code}:{version}".encode()
    digest = hmac.new(settings.SECRET_KEY.encode(), msg, hashlib.sha256).digest()
    return base64.b32encode(digest).decode()[:12]


def qr_payload(profile):
    """Text inside the member's QR code."""
    return f"{PREFIX}.{profile.code}.{_sign(profile.code, profile.pass_version)}"


def read_scan(text):
    """Returns (member code or email, signed). Signed = a valid QR of our system.
    Raises ValueError for a QR that looks like ours but has a wrong signature (fake or re-issued pass)."""
    text = (text or "").strip()
    if text.upper().startswith(PREFIX + "."):
        parts = text.split(".")
        if len(parts) != 3 or not parts[1].isdigit():
            raise ValueError("bad")
        from .models import MemberProfile
        try:
            profile = MemberProfile.objects.get(user_id=int(parts[1]) - 10000000)
        except MemberProfile.DoesNotExist:
            raise ValueError("bad")
        if not hmac.compare_digest(parts[2].upper(), _sign(parts[1], profile.pass_version)):
            raise ValueError("bad")
        return parts[1], True
    return text, False

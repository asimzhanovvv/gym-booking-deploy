"""Barcode of the member code · Radmir. Interleaved 2 of 5 (ITF): digits only, any scanner reads it.
Week 14 · Bakhyt: {% qrcode profile %} = QR code with the signed pass (booking/passcode.py), drawn by segno as SVG."""
from django import template
from django.utils.safestring import mark_safe

register = template.Library()

PATTERN = {"0": "nnwwn", "1": "wnnnw", "2": "nwnnw", "3": "wwnnn", "4": "nnwnw",
           "5": "wnwnn", "6": "nwwnn", "7": "nnnww", "8": "wnnwn", "9": "nwnwn"}


def itf_widths(code):
    """List of widths: bar, space, bar, space ... (1 = narrow, 3 = wide)."""
    code = "".join(ch for ch in str(code) if ch.isdigit())
    if len(code) % 2:
        code = "0" + code
    seq = [1, 1, 1, 1]                                   # start
    for i in range(0, len(code), 2):
        bars, spaces = PATTERN[code[i]], PATTERN[code[i + 1]]
        for b, s in zip(bars, spaces):
            seq += [3 if b == "w" else 1, 3 if s == "w" else 1]
    return seq + [3, 1, 1]                               # stop


@register.simple_tag
def barcode(code, height=110):
    unit, quiet = 3, 30
    x, rects = quiet, []
    for i, w in enumerate(itf_widths(code)):
        if i % 2 == 0:
            rects.append(f'<rect x="{x}" y="12" width="{w * unit}" height="{height}"/>')
        x += w * unit
    total = x + quiet
    return mark_safe(
        f'<svg class="barcode" role="img" aria-label="Member barcode {code}" viewBox="0 0 {total} {height + 24}" '
        f'xmlns="http://www.w3.org/2000/svg"><rect width="{total}" height="{height + 24}" fill="#fff"/>'
        f'<g fill="#000">{"".join(rects)}</g></svg>')


@register.simple_tag
def qrcode(profile):
    import segno
    from ..passcode import qr_payload
    qr = segno.make(qr_payload(profile), error="m")
    svg = qr.svg_inline(scale=10, border=2, dark="#0B0B0C", light="#FFFFFF", omitsize=True)
    return mark_safe(svg.replace("<svg ", f'<svg class="qr" role="img" aria-label="Member QR code {profile.code}" ', 1))

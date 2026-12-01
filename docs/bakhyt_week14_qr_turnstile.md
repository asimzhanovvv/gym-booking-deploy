# Week 14 · Bakhyt · QR pass, scanner at the front desk, turnstile tablet (FR-30)

## Why QR with a signature
The barcode of week 13 was only the member number (10000001): it can be typed or printed by anybody.
Now: `QUAT1.<member code>.<signature>`, signature = HMAC-SHA256 with the SECRET_KEY of the server (`booking/passcode.py`).
| Rule | |
|---|---|
| Turnstile | accepts ONLY a signed QR of our app |
| Front desk | QR from the camera, a USB scanner, or the code / email typed by hand (the cashier sees the person) |
| Lost phone / shared screenshot | "New QR code" (member on the pass page or the cashier): `pass_version + 1`, old QR codes stop working at once |
| Drawing | `{% qrcode profile %}` with the library **segno** (SVG, works offline in the PWA). Added to requirements.txt |

## Camera scanner (`static/booking/scanner.js`)
Chrome / Android: built-in BarcodeDetector. iPhone: jsQR (Apache 2.0, `static/booking/vendor/`), loaded only when needed.
The camera works only on **https://** or localhost, so the server needs the certificate (certbot, see deploy).

## Front desk /desk/
"Scan with camera" -> the scan lets the member in at once: `check_in()` counts the visit of the day (and a day of the membership) and marks today's classes attended. A second scan the same day = "Already counted today".

## Turnstile tablet /gate/
- New role `gate` (kiosk account, created on the Staff page as "Turnstile tablet"): opens only this page, full screen, no menu, screen does not sleep.
- Camera on -> scan -> **green** "Welcome, Arman! Visit counted · 8 visits left" or **red** with the reason ("No active membership", "QR code is not valid", "This is not a QUAT pass") + sound. After 2-3 seconds ready for the next person. The same QR is ignored for 4 seconds.
- Every scan (allowed or not) is a row in `booking_scanlog` (place, member, ok, result, time): the front desk sees the last scans.

## Database (migration 0013)
`memberprofile.pass_version`, role `gate`, new table `scanlog`.

## Tests
`test_bakhyt_FR30_*` (4 tests): signed QR, green / red at the gate + scan log, desk scan marks the class, new QR code stops the old one, translated answer.

## Update: dynamic QR code (like bank apps)
Problem: the signed QR was the same picture every day, so a screenshot sent to a friend opened the turnstile.

Now the code changes every 30 seconds: `QUAT2.<member code>.<time window>.<signature>`.
- time window = unix time // 30; signature = HMAC-SHA256(seed of the member, window), 12 letters base32;
- seed = HMAC-SHA256(SECRET_KEY, code + pass version): the phone builds the codes itself (`static/booking/pass.js`,
  WebCrypto + `vendor/qrcode.min.js`, MIT), so the pass works without internet; a red line shows when the next code comes;
- the server accepts the current window and 2 before it (about 1-1.5 min): an old screenshot or photo is refused
  ("QR code is out of date");
- the turnstile lets every code in only once (`scanlog.token`, migration 0016): a fresh photo is refused too
  ("This QR code was already used"); the tablet itself does not ask again while the member still holds the phone;
- the old fixed `QUAT1` codes are refused; "New QR code" changes the seed, the old phone stops working at once;
- the front desk still may type the 8 digits or the email (the cashier sees the person).

Scanning animation (front desk and turnstile): breathing corner frame, red laser line with a glow, the frame turns
green for a moment when a code is read (`scanner.js` adds `.hit`).

Test: `test_bakhyt_FR30_dynamic_qr_expires_and_opens_the_gate_once`.

# Week 14 · Radmir · Light theme, language that is not lost, navigation for computer and phone (FR-28)

## 1. Light theme
| What | How |
|---|---|
| Choice | language menu in the header (globe) -> Theme: Dark / Light / System |
| Stored | cookie `theme` for 1 year on this device (a phone and a computer can have different themes) |
| No flash | the server writes `data-theme` on `<html>`; for "System" a tiny script in `<head>` picks light / dark before the page is painted |
| Design | the same design, other values of the CSS variables (`html[data-theme=light]` in app.css). Photo blocks (hero, QUAT Burn, workout cards) stay dark like a poster |
| Without JS | the link `/theme/light/` saves the cookie and returns to the same page |

## 2. Language was reset to English (bug)
Why: the language was only in the session. Log out clears the session, a new login on a phone (PWA) starts a new session -> English.
Fix (`booking/i18n.py`, `get_lang()` / `remember_lang()`):
1. session -> 2. cookie `lang` on this device for 1 year -> 3. English.
The choice is also saved in the account (`MemberProfile.lang`, migration 0011): a new phone takes the language of the account at the first login.

## 3. Navigation (teacher feedback + Radmir's request)
| Device | Navigation |
|---|---|
| Computer (wide screen + mouse) | tabs in the header, red line under the active one. No floating bubble |
| Phone / tablet | Liquid Glass tab bar at the bottom (like iOS), slightly matte glass |
Phone tab bar is smoother: sizes are measured once on touch, the lens follows the finger with `translate3d` once per frame and without CSS transition, the spring is only on release. The page no longer has non-passive `touchmove` / `touchend` listeners (they slowed down every scroll); zoom is blocked by CSS `touch-action: pan-y`.
Pass tab: the red circle did not fit into the lens. Now all tabs have one size: red QR icon, and the lens becomes red glass on this tab.
Phone header: icons without frames, theme moved into the language menu.

## 4. Our dropdowns
Every `<select>` on the site becomes a glass dropdown (`app.js`, part 6). The real select stays hidden in the form, so the server gets the same value. Keyboard: arrows, Escape.

## Tests
`tests_week14.py`: `test_radmir_FR28_*` (language after log out / new device, theme switch).

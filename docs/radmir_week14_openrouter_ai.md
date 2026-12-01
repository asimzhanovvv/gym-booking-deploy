# Week 14 · Radmir · AI trainer through OpenRouter (FR-33)

## Model
OpenRouter = one API key for many AI models. We use the cheapest DeepSeek that answers well:
`deepseek/deepseek-v4-flash-0731` (about $0.05 per 1M input tokens and $0.27 per 1M output tokens, Nov 2026).
One workout = about 2 000 tokens in + 300 out = less than 0.1 tenge. If the model is busy, OpenRouter tries `deepseek/deepseek-v4.1-flash-1017`.

## What the AI does
It does not write free text. It rebuilds the **workout of the day** (Askhat's personal training) and answers JSON:
`{"items": [{"id": "goblet_squat", "sets": "3 x 12"}, ...], "note": "two sentences in the member's language"}`
The code checks the answer before saving: only ids from our exercise list, no doubles, 3-7 exercises, safe "sets" text. A wrong answer is refused ("AI is not available now"), the old workout stays.

## Redo with a wish (3 times a day)
Button "Redo with AI" -> window "What to change?" with quick chips (The machine is busy, Only 40 minutes, Easier, Harder, No jumping) and a free text up to 200 letters, e.g. "the bench press is busy". The wish goes into the prompt (`WISH FOR TODAY`). Limit: 3 AI answers per member per day (`AiAdvice` rows, also a log to check the quality).

## Prompt (booking/ai_prompts.py, v4, with Askhat)
System: only ids from the list, 4-6 exercises for the muscle groups of today, prefer high tier and favorites, avoid the last workout, follow a safe wish, with pain -> gentle exercises + "ask a trainer or a doctor", beginner without barbell, no diets / calories, note in the member's language, JSON only.
User: member data, today's day and groups, prescription, the app's suggestion, last workout, last ratings with comments, the wish, the exercise list with tier and favorite flag.

## Security
Key only in `.env` on the server (`OPENROUTER_API_KEY`), never in git. Without a key or internet the button gives "another variant" from our algorithm, the app keeps working.

## Tests
`test_radmir_FR33_*` (3, OpenRouter is mocked): request format and key header, wish in the prompt, fake ids dropped, 3 per day, bad answer / no internet, fallback without a key.

## Update: the wish is checked by code, not only by the AI
Bug from a real test: wish "штанги нету" -> the AI replaced the barbell row with the deadlift (also a barbell).
A language model can ignore a rule in the prompt, so `booking/wish.py` reads the wish in EN / RU / KK / ZH:
- missing or busy equipment ("нет штанги", "гантели заняты", "no barbell", "没有杠铃", "штанга жоқ") -> every exercise with it;
- a named exercise ("становая занята", "жим лёжа занят") -> only this one (not every barbell exercise);
- bench / rack / pull-up bar / treadmill... -> exercises that need them;
- pain ("колено болит", "knee hurts") and "без прыжков" -> squats, lunges, jumps... are left out.
These exercises are removed from the list sent to the AI, named as FORBIDDEN in the prompt, and thrown out of the
answer again; missing places are filled from our table. The "another variant" without a key follows the wish too.
While the AI works the sheet shows the coach "thinking" (glowing orb + 4 steps) instead of a frozen button.

Test: `test_radmir_FR33_wish_no_barbell_is_checked_by_code`.

## Update: tabs open at once
The free server answers in 0.3-0.5 s (it is far from Almaty). The service worker loads the other tabs in the
background after a page is shown and the tab under the finger as soon as it is touched; the tab then opens
from the ready answer. Answers live up to 45 s, are used once and are thrown away after any form, so a page never
shows old data after booking or paying.

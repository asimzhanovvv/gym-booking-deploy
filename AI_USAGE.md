# AI usage · Team 10 · Gym Booking System (QUAT gym)

Using AI was allowed in our course if we can explain and check what we submit. Here is exactly how we used it.

## Tools
| Tool | Where | What for |
|---|---|---|
| **Claude (Anthropic)** | during development of our weekly tasks | help with writing and debugging code (first versions of functions, pages and tests), first drafts of translations (RU / KZ / ZH), documentation, diagrams and report drafts |
| **DeepSeek through OpenRouter** | inside the product (not for writing code) | the AI trainer rebuilds the workout of the day from the member's wish, 3 times a day |

## How we worked with the AI
1. The teacher gave a task to every member in the weekly table ("Assignments 9-14").
2. We wrote down our own rules for the task (for example: one counted visit per day, cash is activated at the front desk, the AI trainer uses only our exercise list) and used Claude to help write and debug the code and tests for them.
3. We worked in one shared copy of the project. The result was split into commits, one commit per feature, and every member committed his own part from his own GitHub account (from week 13; in weeks 11-12 Radmir uploaded the zip archives of the team, see README).
4. Before committing, the owner read his part, ran all tests (`run_tests.bat`) and checked the page in the browser and on a phone. Every member can explain his part at the defence.

## What we checked or changed (real examples)
| Problem we found | How we found it | What we changed |
|---|---|---|
| AI trainer gave the deadlift when the member wrote "no barbell" | real test on a phone (Radmir) | `booking/wish.py`: the wish is read by code in 4 languages, forbidden exercises are removed before and after the AI |
| A screenshot of the signed QR still opened the turnstile | we tried to share a screenshot | dynamic QR every 30 s, one entry per code (`passcode.py`, `ScanLog.token`) |
| Phones showed new pages with old CSS after a deploy | check on the live server | version of the files in every link (`?v=`), service worker version |
| Tabs opened slowly on iPhone (0.3-0.5 s free server) | manual test on iPhone | tabs are loaded in advance by the service worker; loading line |
| Trainer statistics counted a class twice for a co-trainer | numbers did not match a manual count | count from a list of ids (`id__in`) |
| New texts stayed in English in RU / KZ / ZH | test `test_askhat_FR16_no_english_left_on_main_pages` | added the texts, renamed a label with an apostrophe |
| The language came back to English after log out | manual test | language saved in a cookie and in the account |
| The trainer did not see people who came by the scan | question at the weekly check | "My classes" page with the scan of every person |

## AI inside the product (OpenRouter)
- The model gets only: gender, height, weight, goal, visits in 30 days, today's muscle groups, our exercise list, ratings of past workouts and the member's wish. No name, email or phone.
- The answer must be JSON with exercise ids from our list. Unknown ids, doubles, wrong "sets" text and forbidden exercises are thrown away; empty places are filled from our table.
- 3 answers per member per day. Without a key or internet the app gives another variant from our table.
- The key is only in `.env` on the server (`OPENROUTER_API_KEY`), never in git.

## Limits we know
- The AI is not a doctor: with pain the note says to ask a trainer; the code removes painful exercises by simple word rules.
- The research table (45 exercises, tier 1-5 per goal) started from an AI draft; Askhat checked every score with 4 written criteria.

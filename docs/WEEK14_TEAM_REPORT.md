# Week 14 · отчёт команды 10 · Gym Booking System (QUAT gym)

Пара: понедельник, 16:00. Каждый показывает своё, объясняет и называет план на следующую неделю.
Прочитай свой раздел и свой файл `docs/*_week14_*.md` до пары. Часть, которую не можешь объяснить, не засчитают.

## Задачи недели
| Участник | Задача | Что сделано | Файл |
|---|---|---|---|
| Радмир | подключить OpenRouter API AI | ИИ-тренер на DeepSeek через OpenRouter: пересобирает тренировку дня, 3 раза в день с уточнением; светлая тема; язык больше не сбрасывается; навигация в шапке на ПК; плавный таббар; "Мои занятия" у тренера | `radmir_week14_*.md` |
| Бахыт | баркод -> QR, сканер у работников, страница турникета | подписанный QR в пропуске, камера на ресепшене, планшет турникета (зелёный / красный), журнал сканов, новый QR | `bakhyt_week14_qr_turnstile.md` |
| Руслан | назначать тренеров на занятия, менять / добавлять тренера | страница "Занятия": создание (каждую неделю), тренер + помощники, смена тренера, отмена, замена заблокированного, проверка занятости | `ruslan_week14_class_management.md` |
| Асхат | библиотека упражнений, вкладка тренировок, любимые | вкладка "Тренировки" (групповые + личная), программа по дням недели, тренировка дня, оценка 1-5, библиотека 45 упражнений с фото, избранное, требования FR-28..35 | `askhat_week14_training_library.md` |
| Нижат | таймер-кольцо, цитаты, уведомление, оценка | кольцо до конца занятия, 100 фраз, "молодец" + звёзды, статистика тренера, отчёт за месяц, отчёт тестов | `nizhat_week14_*.md` |

## Как запустить
1. `git pull`. 2. `reset_data.bat`, потом `run.bat` (поставит segno для QR). 3. Логины: `LOGINS.md`.
4. `run_tests.bat`: **90 тестов**, `OK`. 5. ИИ: файл `.env` рядом с `manage.py` со строкой `OPENROUTER_API_KEY=...` (только у Радмира и на сервере, в git не коммитить).

## Командная часть (Радмир, 30 секунд)
EN: "This week the gym works without paper: the turnstile tablet reads a signed QR code from the app, the trainer sees at once who came, the manager plans classes and trainers and gets a monthly report with advice. Members got personal training with an AI trainer, and they rate group classes. 90 automated tests pass."

## Порядок показа (6-8 минут)
Бахыт (QR + турникет) -> Радмир (тренер видит скан, тема / язык) -> Руслан (занятия и тренеры) -> Нижат (кольцо, оценка, отчёт) -> Асхат (тренировки, библиотека) -> Радмир (ИИ пересобирает тренировку).

---
## 1. Бахыт
**Показать:** `member2` открывает Пропуск (QR). Второе окно / планшет: `gate@gym.kz` -> камера -> зелёный экран "Welcome". Пропуск `member18` -> красный "No active membership". Ресепшн `reception@gym.kz` -> "Сканировать камерой". "Новый QR-код" -> старый скриншот больше не проходит.
**Говорить (EN):** "The barcode was only the member number, anybody could type it. Now the QR has an HMAC signature made with the secret key of the server, so it cannot be made by hand. The turnstile accepts only signed codes. A scan counts the visit of the day and marks today's classes. If a phone is lost, a new QR code makes the old one invalid. Every scan, allowed or refused, is saved in a log."
**Не говорить:** что планшет открывает настоящий турникет (это экран для охраны / турникета, реле не подключено). Камера работает только по https или на localhost.

## 2. Радмир (часть 1)
**Показать:** `daniyar@gym.kz` -> "Мои занятия": у отсканированных зелёная точка и время скана. Глобус -> Тема -> Светлая. Переключить RU -> выйти -> войти: язык остался. На ПК вкладки в шапке, на телефоне таббар.
**Ответ на вопрос "зачем тренеру вкладка посещаемости":** раньше там была только кнопка отметки, а скан засчитывал занятие, только если до начала меньше 2 часов, поэтому тренер не видел пришедших. Теперь это "Мои занятия": список людей со сканом дня, руками меняют только тех, кто пришёл без скана.
**Говорить (EN):** "The language was stored only in the session, and log out clears the session. Now it is in a cookie for a year and in the account, so a new phone gets it too. The light theme is the same design with other CSS variables."

## 3. Руслан
**Показать:** `manager@gym.kz` -> Занятия -> новое занятие каждую неделю на 4 недели с помощником. Попробовать поставить тренера на то же время -> ошибка "already has". Открыть Yoga -> сменить тренера -> у записанного клиента уведомление. Отменить занятие с причиной. "Заменить тренера".
**Говорить (EN):** "A class has a main trainer and co-trainers, a many-to-many table. Before saving we check that no trainer and no hall has another class at the same time. Changing a trainer or the time notifies the booked members and both trainers. More places go to the waiting list. A cancelled class is not deleted, it gets the status cancelled, so the history stays."

## 4. Нижат
**Показать:** `member2` после скана -> Тренировки -> Мои записи: кольцо, время до конца, фраза. (Показать окно "Молодец" можно на занятии, которое скоро кончится, или в тестах.) `aliya@gym.kz` -> Профиль: совет, тренд по неделям, отзывы. `manager` -> Отчёты -> "Отчёт за месяц": что добавить, что убрать, лучшие тренеры.
**Говорить (EN):** "The ring is counted on the phone from the start and the end of the class, a new line every five minutes from 100 lines in four languages. A rating is one row per booking and only after the member attended. The month report uses simple rules: a full class or a waiting list means add classes, below 40 percent means fewer classes, a rating below 3.5 means talk to the trainer. 28 new tests, 90 in total."

## 5. Асхат
**Показать:** `member1` -> Тренировки: сверху групповые "под твою цель", ниже тренировка дня с фото. Программа: 5 дней -> рекомендует Push / pull / legs. Начать, отметить упражнения, завершить, 5 звёзд. Упражнения: фильтры, ♥.
**Говорить (EN):** "Group classes and personal training are one tab, and the app suggests a group class first. The workout of the day uses my research table: tier times ten, plus points for favorites, minus points for exercises of the last workout, and the stars of past workouts. Two or three days a week means full body, four means upper and lower, five or six means push, pull, legs."
**Не говорить:** что фото наши (они из открытой базы free-exercise-db, public domain).

## 6. Радмир (часть 2, ИИ)
**Показать:** `member1` -> Тренировки -> "Переделать с ИИ" -> чип "Тренажёр занят" + текст -> новая тренировка с пометкой "Составил QUAT Coach". Счётчик 2/3.
**Говорить (EN):** "The AI goes through OpenRouter, the model is the cheapest DeepSeek, one workout costs less than 0.1 tenge. The AI returns JSON with exercise ids, and the code checks every id against our list before saving. The member's wish goes into the prompt. Three redos per day. The key is only in .env on the server."
**Не говорить:** что ИИ даёт медицинские советы (в промпте запрещено, при боли он советует тренера / врача).

---
## Plan week 15 (для таблицы)
| Участник | Plan week 15 |
|---|---|
| Радмир | final polish of the app, final presentation, help with deploy update |
| Бахыт | update the Oracle server: HTTPS for the camera, .env with the AI key, real turnstile relay research |
| Руслан | database diagram (ERD) for the final defense, backup and restore of the database |
| Асхат | final requirements document, use cases for the new features, user guide |
| Нижат | final test report, load test (many scans at once), bug fixes |

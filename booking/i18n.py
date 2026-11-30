"""
Four languages: English (default), Russian, Kazakh, Chinese · Askhat (texts) + Radmir (switch in the header)

How it works: every page is written in English. If the visitor chose another language (saved in the session),
TranslateMiddleware takes the ready HTML and replaces each English text with the text from the dictionary:
RU below, KK in i18n_kk.py, ZH in i18n_zh.py (week 13).
To translate a new text: add one line  "English text": "translation"  to RU, KK and ZH.
"""
import re

RU = {
    # navigation
    "Classes": "Занятия", "Trainers": "Тренеры", "My pass": "Мой пропуск", "Pass": "Пропуск", "Workouts": "Тренировки",
    "Profile": "Профиль", "Membership": "Абонемент", "My classes": "Мои занятия", "Schedule": "Расписание",
    "Front desk": "Ресепшн", "Desk": "Ресепшн", "Reports": "Отчёты", "Attendance": "Посещаемость", "Admin panel": "Админ-панель",
    "Log in": "Войти", "Log out": "Выйти", "Join": "Регистрация",
    # home
    "Train": "Тренируйся", "every day.": "каждый день.", "Pay once.": "Плати один раз.", "Stronger": "Сильнее",
    "One membership opens the gym floor and the group classes. Show your barcode at the front desk, book a class in two clicks.":
        "Один абонемент открывает тренажёрный зал и групповые занятия. Покажи штрихкод на ресепшене, запишись на занятие в два клика.",
    "Join the gym": "Вступить в клуб", "See plans": "Смотреть абонементы",
    "Group classes · booked separately from gym entry": "Групповые занятия · запись отдельно от входа в зал",
    "Search": "Найти", "Search: class, trainer, plan": "Поиск: занятие, тренер, абонемент", "Places": "Места",
    "Book": "Записаться", "Full": "Мест нет", "Booked ✓": "Записан ✓", "Log in to book": "Войди, чтобы записаться",
    "My bookings": "Мои записи", "Plans": "Абонементы", "Clear search": "Сбросить поиск",
    "Nothing found. Try another word.": "Ничего не найдено. Попробуй другое слово.",
    "No classes in the schedule yet.": "В расписании пока нет занятий.",
    # plans
    "Unlimited gym visits": "Безлимитные посещения зала", "Group classes included": "Групповые занятия включены",
    "Choose": "Выбрать", "Join with this plan": "Вступить с этим абонементом",
    "One active membership at a time. A visit is counted once per day: leave and come back as many times as you want.":
        "Одновременно действует один абонемент. Посещение считается один раз в день: выходи и возвращайся сколько угодно.",
    "Your membership": "Твой абонемент", "Open my pass": "Открыть пропуск", "Waiting for cash payment": "Ожидает оплаты наличными",
    "Monthly unlimited": "Месяц безлимит", "12 visits": "12 посещений", "Year unlimited": "Год безлимит",
    # login / register
    "Log": "Вход", "in.": "в клуб.", "Welcome": "Привет", "Email": "Email", "Password": "Пароль",
    "No account yet?": "Ещё нет аккаунта?", "Step 1 of 2 · account, then payment": "Шаг 1 из 2 · аккаунт, затем оплата",
    "About you": "О тебе", "Full name": "Имя и фамилия", "Phone": "Телефон",
    "Password · 8 characters or more": "Пароль · от 8 символов", "Body and goal": "Параметры и цель",
    "Optional. Used for your statistics and workout advice.": "Необязательно. Нужно для статистики и советов по тренировкам.",
    "Gender": "Пол", "Not set": "Не указано", "Male": "Мужской", "Female": "Женский", "Height, cm": "Рост, см",
    "Weight, kg": "Вес, кг", "Goal": "Цель", "Lose weight": "Похудеть", "Build muscle": "Набрать мышцы",
    "Stay fit": "Поддерживать форму", "Get stronger": "Стать сильнее",
    "Membership · you can pay right after": "Абонемент · оплатить можно сразу после", "Decide later": "Решу позже",
    "Create account": "Создать аккаунт", "Already a member?": "Уже есть аккаунт?",
    # checkout
    "Step 2 of 2 · your order": "Шаг 2 из 2 · твой заказ", "Change plan": "Сменить абонемент", "How do you pay?": "Как оплатить?",
    "QR or invoice": "QR или счёт", "Bank card": "Банковская карта", "Cash at the front desk": "Наличными на ресепшене",
    "by your barcode": "по твоему штрихкоду", "Kaspi.kz · demo": "Kaspi.kz · демо", "Bank card · demo": "Банковская карта · демо",
    "Open the Kaspi.kz app, scan the QR at the front desk or pay the invoice sent to your phone, then confirm here.":
        "Открой приложение Kaspi.kz, отсканируй QR на ресепшене или оплати счёт, отправленный на телефон, затем подтверди здесь.",
    "Card number": "Номер карты", "Expiry": "Срок", "Cash": "Наличные",
    "We reserve the plan. At the front desk show the barcode from \"My pass\": the administrator scans it, takes the cash and activates the membership.":
        "Мы бронируем абонемент. На ресепшене покажи штрихкод из «Моего пропуска»: администратор сканирует его, принимает наличные и активирует абонемент.",
    "Reserve and show barcode": "Забронировать и показать штрихкод",
    "Test payment. No real money is charged and card data is not saved.": "Тестовая оплата. Деньги не списываются, данные карты не сохраняются.",
    # pass
    "Show this at the front desk": "Покажи это на ресепшене", "QUAT gym · member": "QUAT gym · клиент",
    "waiting for payment": "ожидает оплаты", "no membership": "нет абонемента", "In the gym today": "Сегодня в зале",
    "Today is already counted. Come and go freely.": "Сегодняшний день уже засчитан. Входи и выходи свободно.",
    "Valid until": "Действует до", "Visits left": "Осталось посещений", "unlimited plan": "безлимитный абонемент",
    "Days visited": "Дней посещено", "one visit = one day": "одно посещение = один день",
    "Show the barcode at the front desk. After the payment the membership becomes active at once.":
        "Покажи штрихкод на ресепшене. После оплаты абонемент сразу станет активным.",
    "Pay online instead": "Оплатить онлайн", "No active membership": "Нет активного абонемента",
    "The barcode works after you choose a plan.": "Штрихкод заработает после выбора абонемента.", "Choose a plan": "Выбрать абонемент",
    "Next group class": "Следующее групповое занятие", "Last gym visits": "Последние посещения зала",
    "No visits yet. Your first scan at the front desk appears here.": "Посещений пока нет. Первый скан на ресепшене появится здесь.",
    "In development · week 13": "В разработке · неделя 13", "Statistics": "Статистика",
    "Visits by week, group classes attended, weight progress and other body numbers will be shown here.":
        "Здесь будут посещения по неделям, групповые занятия, прогресс веса и другие показатели.",
    # profile, bookings, trainers, workouts
    "Personal data": "Личные данные", "Save": "Сохранить", "Active": "Активен", "Unlimited gym visits": "Безлимитные посещения зала",
    "Show barcode": "Показать штрихкод", "History": "История", "My class bookings": "Мои записи на занятия",
    "All classes": "Все занятия", "Cancel": "Отменить", "No bookings yet": "Записей пока нет",
    "Cancellation closes 2 hours before the class.": "Отмена закрывается за 2 часа до занятия.",
    "No upcoming classes": "Ближайших занятий нет", "Classes of this trainer": "Занятия этого тренера",
    "Your goal": "Твоя цель", "Height": "Рост", "Weight": "Вес", "In development · week 14": "В разработке · неделя 14",
    "Exercises for your goal": "Упражнения под твою цель",
    "A selection of exercises and training advice built from your goal, height and weight will appear here.":
        "Здесь появится подборка упражнений и советы по тренировкам под твою цель, рост и вес.",
    "Update my data": "Обновить мои данные",
    # trainer, desk, reports
    "A trainer sees only own classes and marks who came.": "Тренер видит только свои занятия и отмечает, кто пришёл.",
    "Attended": "Пришёл", "No-show": "Не пришёл", "Nobody booked yet": "Пока никто не записался",
    "No classes assigned to you": "Тебе не назначены занятия",
    "Scan the barcode or type the code / email": "Отсканируй штрихкод или введи код / email", "Find member": "Найти клиента",
    "Plan": "Абонемент", "Check in": "Отметить вход", "Let in again": "Пропустить снова",
    "Already counted today. A second entry does not use a visit.": "Сегодня уже засчитано. Повторный вход не тратит посещение.",
    "Counts one visit for today.": "Засчитает одно посещение за сегодня.", "Cash payment": "Оплата наличными",
    "Cash accepted, activate": "Наличные приняты, активировать", "Nobody checked in yet": "Пока никто не отметился",
    "Waiting for cash": "Ждут оплаты наличными", "No pending payments": "Нет ожидающих оплат",
    "active": "активен", "waiting for cash": "ждёт наличные", "booked": "записан", "cancelled": "отменено",
    "attended": "пришёл", "no-show": "не пришёл",
    "Active memberships": "Активные абонементы", "Class bookings": "Записи на занятия", "No-show report": "Отчёт о неявках",
    "Trainers mark attended / no-show on the Attendance page.": "Тренеры отмечают явку на странице «Посещаемость».",
    "Class": "Занятие", "Bookings": "Записи", "No-shows": "Неявки", "No-show %": "Неявки %", "Cancelled": "Отменено",
    "Revenue by plan": "Выручка по абонементам", "Method": "Способ", "Payments": "Платежи", "Total": "Итого",
    "No payments yet": "Платежей пока нет", "Open admin panel (CRUD)": "Открыть админ-панель (CRUD)",
    "Error 403": "Ошибка 403", "No access": "Нет доступа", "Back to classes": "Назад к занятиям",
    # messages from the server
    "Account created. You are logged in.": "Аккаунт создан. Вход выполнен.", "Wrong email or password": "Неверный email или пароль",
    "Booked! See you at the class.": "Запись создана! Ждём на занятии.",
    "Booking cancelled. The place is free again.": "Запись отменена. Место снова свободно.",
    "Payment accepted. Membership is active.": "Оплата принята. Абонемент активен.",
    "Almost done. Show your barcode at the front desk and pay in cash.": "Почти готово. Покажи штрихкод на ресепшене и оплати наличными.",
    "Profile saved.": "Профиль сохранён.", "Password must have at least 8 characters": "Пароль должен быть не короче 8 символов",
    "This email is already registered": "Этот email уже зарегистрирован", "Class is full": "Мест нет",
    "You need an active membership to book": "Для записи нужен активный абонемент",
    "You already booked this class": "Ты уже записан на это занятие", "This class has already started": "Занятие уже началось",
    "Cancellation closes 2 hours before the class": "Отмена закрывается за 2 часа до занятия",
    "You already have an active membership": "У тебя уже есть активный абонемент",
    "No visits left on your membership": "Посещения по абонементу закончились", "Member not found": "Клиент не найден",
    "No active membership. Entry is not allowed": "Нет активного абонемента. Вход запрещён",
    "Choose a payment method": "Выбери способ оплаты",
    # names from the test data, roles, small words
    "Yoga": "Йога", "CrossFit": "Кроссфит", "Boxing": "Бокс", "Pilates": "Пилатес", "Functional": "Функциональный тренинг",
    "Aliya Nurlanovna": "Алия Нурлановна", "Daniyar Seitov": "Данияр Сеитов", "Front Desk": "Ресепшн",
    "Expired Member": "Клиент с истёкшим абонементом", "Yoga, pilates": "Йога, пилатес", "CrossFit, boxing": "Кроссфит, бокс",
    "member": "клиент", "trainer": "тренер", "reception": "ресепшн", "admin": "админ", "guest": "гость", "Member": "Клиент",
    "Trainer": "Тренер", "unlimited": "безлимит", "pending": "ожидает оплаты", "expired": "истёк", "frozen": "заморожен",
    "paid": "оплачено", "card": "карта", "cash": "наличные", "kaspi": "Kaspi",
    "Main": "Главное меню", "Language": "Язык", "Tabs": "Вкладки", "My pass, barcode": "Мой пропуск, штрихкод",
    "Group classes": "Групповые занятия", "Checkout": "Оплата", "Gym Booking System": "Система записи в спортзал",
    "Team 10": "Команда 10", "test data": "тестовые данные", "Test accounts": "Тестовые аккаунты",
    "No membership. The member chooses a plan in the app, then you scan the barcode again.":
        "Абонемента нет. Клиент выбирает абонемент в приложении, затем отсканируй штрихкод ещё раз.",
    "Danger zone": "Опасная зона", "Delete my account": "Удалить мой аккаунт",
    "Your account is closed and future bookings are cancelled. Payment history stays for reports.":
        "Аккаунт будет закрыт, будущие записи отменены. История платежей останется для отчётов.",
    "Your account is closed. Future bookings were cancelled.": "Твой аккаунт закрыт. Будущие записи отменены.",
    "The administrator account is managed in the admin panel.": "Аккаунт администратора управляется в админ-панели.",
    "Unknown status": "Неизвестный статус", "Booking not found": "Запись не найдена", "Class not found": "Занятие не найдено",
    "You can cancel only your own booking": "Отменить можно только свою запись",
    "This booking cannot be cancelled": "Эту запись нельзя отменить", "Plan not found": "Абонемент не найден",
    "Membership not found": "Абонемент не найден", "This membership is not waiting for payment": "Этот абонемент не ждёт оплаты",
    "This member already has an active membership": "У клиента уже есть активный абонемент",
    "No visits left on this membership": "Посещения по этому абонементу закончились",
    "You can mark attendance only in your own classes": "Отмечать явку можно только в своих занятиях",
    "This booking was cancelled": "Эта запись была отменена",
    # week 13 · Bakhyt: login limit
    "Wait": "Подожди",
    # week 13 · Ruslan: staff accounts
    "Staff": "Персонал", "Accounts of trainers, front desk (cashiers) and managers. Members register themselves.":
        "Аккаунты тренеров, ресепшена (кассиров) и менеджеров. Клиенты регистрируются сами.",
    "New temporary password": "Новый временный пароль", "Account created": "Аккаунт создан", "shown only once": "показывается один раз",
    "Give this password to the employee. At the first login the system asks to set an own password.":
        "Передай этот пароль сотруднику. При первом входе система попросит задать свой пароль.",
    "Done": "Готово", "Front desk / cashier": "Ресепшн / кассир", "Managers": "Менеджеры",
    "Manager": "Менеджер", "Show all": "Показать всех", "Team": "Команда", "Name": "Имя", "Role": "Роль",
    "Last login": "Последний вход", "Status": "Статус", "never": "никогда", "blocked": "заблокирован",
    "temporary password": "временный пароль", "New password": "Новый пароль", "Block": "Заблокировать",
    "Unblock": "Разблокировать", "No staff yet": "Сотрудников пока нет", "Add staff": "Добавить сотрудника",
    "Email (login)": "Email (логин)", "Specialization (trainer)": "Специализация (для тренера)",
    "A temporary password is created. It is not saved anywhere in plain text.":
        "Создаётся временный пароль. Он нигде не хранится в открытом виде.",
    "Staff account created.": "Аккаунт сотрудника создан.", "Choose a role": "Выбери роль",
    "Full name and email are required": "Нужны имя и email", "Staff account not found": "Сотрудник не найден",
    "You cannot block your own account": "Нельзя заблокировать свой аккаунт",
    "Security": "Безопасность",
    "You logged in with a temporary password from the administrator. Set your own password to continue.":
        "Ты вошёл с временным паролем от администратора. Задай свой пароль, чтобы продолжить.",
    "Current password": "Текущий пароль", "New password · 8 characters or more": "Новый пароль · от 8 символов",
    "New password again": "Новый пароль ещё раз", "Save password": "Сохранить пароль",
    "Current password is wrong": "Текущий пароль неверный", "The two new passwords are different": "Новые пароли не совпадают",
    "The new password must be different from the temporary one": "Новый пароль должен отличаться от временного",
    "Password changed.": "Пароль изменён.",
    # week 13 · Ruslan: attendance from the pass scan
    "Attendance is marked by the pass scan at the front desk. Change it only if somebody came without a scan.":
        "Явка отмечается сканом пропуска на ресепшене. Меняй вручную, только если человек пришёл без скана.",
    "pass scan": "скан пропуска", "auto, no scan": "авто, скана не было",
    # week 13 · Radmir: waiting list, notifications
    "Join waiting list": "Встать в лист ожидания", "Waiting list": "Лист ожидания", "Leave queue": "Выйти из очереди",
    "If somebody cancels, the first in the queue is booked automatically and gets a notification. The queue closes 2 hours before the class.":
        "Если кто-то отменит запись, первый в очереди записывается автоматически и получает уведомление. Очередь закрывается за 2 часа до занятия.",
    "Notifications": "Уведомления", "new": "новое", "No notifications yet": "Уведомлений пока нет",
    "You can join the waiting list. If somebody cancels, you are booked automatically.":
        "Можно встать в лист ожидания. Если кто-то отменит запись, ты запишешься автоматически.",
    "You left the waiting list.": "Ты вышел из листа ожидания.",
    "The waiting list closes 2 hours before the class": "Лист ожидания закрывается за 2 часа до занятия",
    "There are free places. Just book the class": "Есть свободные места. Просто запишись",
    "You are already in the waiting list": "Ты уже в листе ожидания",
    # week 13 · Radmir: payment cancelled / refund
    "Cancel and get money back": "Отменить и вернуть деньги", "Cancel reservation": "Отменить бронь",
    "Possible within 3 days after the payment if the membership was not used.":
        "Можно в течение 3 дней после оплаты, если абонемент не использовался.",
    "Membership cancelled. The money goes back to the same card or Kaspi.": "Абонемент отменён. Деньги вернутся на ту же карту или Kaspi.",
    "Reservation cancelled.": "Бронь отменена.", "This membership cannot be cancelled": "Этот абонемент нельзя отменить",
    "Money back is possible only within 3 days after the payment": "Вернуть деньги можно только в течение 3 дней после оплаты",
    "The membership was already used, money back is not possible": "Абонемент уже использовался, возврат невозможен",
    "This is not your membership": "Это не твой абонемент", "refunded": "возвращено",
    # week 13 · Bakhyt: gamification
    "Flames": "Огоньки", "Streak": "Стрик", "This week": "Эта неделя",
    "Start": "Старт", "Bronze": "Бронза", "Silver": "Серебро", "Gold": "Золото", "Black": "Блэк",
    # week 13 · Radmir: new app design (home, pass, flames, profile), PWA
    "Home": "Главная", "Flames": "Огоньки", "Season": "Сезон", "Details": "Подробнее",
    "Collect flames for every gym day, keep the weekly streak and fight for a free month.":
        "Собирай огоньки за каждый день в зале, держи недельный стрик и борись за бесплатный месяц.",
    "Workouts for your goal": "Тренировки под твою цель", "Push": "Жим", "Pull": "Тяга", "Legs": "Ноги",
    "Chest, shoulders, triceps": "Грудь, плечи, трицепс", "Back, biceps": "Спина, бицепс", "Legs and glutes": "Ноги и ягодицы",
    "Maybe today?": "Может, сегодня?", "App": "Приложение", "Install QUAT on the home screen": "Установи QUAT на главный экран", "Install": "Установить", "Account": "Аккаунт",
    "iPhone: Share → Add to Home Screen. Android: the button installs it.":
        "iPhone: Поделиться → На экран «Домой». Android: установка по кнопке.",
    "Quick actions": "Быстрые действия", "No membership": "Нет абонемента", "Almaty": "Алматы", "Start today": "Начни сегодня",
    "One membership: gym + group classes from": "Один абонемент: зал + групповые занятия от",
    "Entry by barcode from the app": "Вход по штрихкоду из приложения", "All your progress in the app": "Весь твой прогресс в приложении",
    "show your barcode at the front desk": "покажи штрихкод на ресепшене", "Plans": "Абонементы",
    "From the first to the last day of the month collect flames and climb the rating.":
        "С первого по последний день месяца собирай огоньки и поднимайся в рейтинге.",
    "This month": "В этом месяце", "Place": "Место", "How to get flames": "Как получить огоньки",
    "Come to the gym": "Ходи в зал", "Every gym day: 1 flame": "За каждый день в зале: 1 огонёк",
    "Go to group classes": "Ходи на групповые", "Every class attended: 1 more flame": "За каждое посещённое занятие: ещё 1 огонёк",
    "Reach the weekly goal": "Выполни недельную цель", "Fight for a free month": "Борись за бесплатный месяц",
    "Rating": "Рейтинг", "Women": "Женщины", "Men": "Мужчины", "you": "ты",
    "Nobody has flames this month yet. Be the first!": "В этом месяце огоньков ещё ни у кого нет. Будь первым!",
    "Offline": "Нет сети", "No internet": "Нет интернета",
    "The pages you opened before (and your pass with the barcode) still work. Booking and payment need the internet.":
        "Страницы, которые ты уже открывал (и пропуск со штрихкодом), работают. Для записи и оплаты нужен интернет.",
    "The administrator scans the barcode. One visit is counted per day: leave and come back freely.":
        "Администратор сканирует штрихкод. Посещение считается один раз в день: выходи и возвращайся свободно.",
    "Close": "Закрыть", "My profile": "Мой профиль", "My membership": "Мой абонемент", "Edit profile": "Изменить профиль",
    "Activity": "Активность", "Mon": "Пн", "Tue": "Вт", "Wed": "Ср", "Thu": "Чт", "Fri": "Пт", "Sat": "Сб", "Sun": "Вс",
    "gym day": "день в зале", "• class": "• занятие", "Visits": "Посещения", "Classes": "Занятия", "Workouts": "Тренировки",
    "Gym days per week": "Дней в зале в неделю", "12 weeks": "12 недель",
    "Add your weight in the profile to see the progress.": "Добавь вес в профиле, чтобы видеть прогресс.",
    "Settings": "Настройки", "Previous month": "Прошлый месяц", "Next month": "Следующий месяц",
    "Change password": "Сменить пароль", "Level": "Уровень", "Start training today!": "Начни тренировки сегодня!",
    "Everything starts with the first visit.": "Всё начинается с первого визита.", "Goal not set": "Цель не указана",
    "Open my pass": "Открыть пропуск", "All classes": "Все занятия",
    # week 13 · Radmir: AI coach
    "Your week": "Твоя неделя", "beginner plan": "план для новичка", "full plan": "полный план",
    "Fewer than 4 gym days in 30 days: machines, dumbbells and bodyweight first.":
        "Меньше 4 дней в зале за 30 дней: сначала тренажёры, гантели и свой вес.",
    "Best exercises for your goal from our research table (tier 4-5 first).":
        "Лучшие упражнения под твою цель из нашей таблицы исследования (сначала с оценкой 4-5).",
    "AI · QUAT Coach": "ИИ · QUAT Coach", "Ask again": "Спросить ещё раз", "Ask QUAT Coach": "Спросить QUAT Coach",
    "The coach sees your goal, height, weight, visits and streak and chooses only from our exercise list. It is not medical advice.":
        "Тренер видит твою цель, рост, вес, посещения и стрик и выбирает только из нашего списка упражнений. Это не медицинский совет.",
    "AI is not connected on this server yet. The plan above is built from the exercise research without AI.":
        "ИИ на этом сервере пока не подключён. План выше составлен по таблице упражнений без ИИ.",
    "Top exercises for your goal": "Лучшие упражнения под твою цель", "Exercise": "Упражнение", "Group": "Группа",
    "legs": "ноги", "push": "жим", "pull": "тяга", "core": "кор", "cardio": "кардио", "full": "всё тело",
    "QUAT Coach answered.": "QUAT Coach ответил.", "AI is not connected on this server": "ИИ на сервере не подключён",
    "Daily limit reached": "Дневной лимит исчерпан", "AI is not available now": "ИИ сейчас недоступен",
    "Set your goal in the profile: the plan below is for \"Stay fit\" now.": "Укажи цель в профиле: сейчас план ниже для «Поддерживать форму».",
    # week 13 · Nizhat: dashboard
    "Revenue this month": "Выручка за месяц", "End in 7 days": "Заканчиваются за 7 дней", "members to call": "кому позвонить",
    "Gym visits per day": "Посещения зала по дням", "14 days": "14 дней", "Busiest hours": "Загруженные часы",
    "scans of 30 days": "сканы за 30 дней", "30 days": "30 дней", "Sessions": "Занятий", "Booked": "Записано",
    "Fill rate": "Заполняемость", "Came": "Пришли", "Show rate": "Явка",
    "Fill rate = booked places / all places. Show rate = came / (came + no-show), marked by the pass scan.":
        "Заполняемость = занятые места / все места. Явка = пришли / (пришли + не пришли), по скану пропуска.",
    "All time. Attendance comes from the pass scan, trainers can change it on the Attendance page.":
        "За всё время. Явка берётся из скана пропуска, тренер может изменить её на странице «Посещаемость».",
    "Season winners": "Победители сезона", "flames": "огоньки",
    "Top 5 women and top 5 men of this month get a free month.": "Топ-5 девушек и топ-5 мужчин месяца получают бесплатный месяц.",
    "Nobody yet": "Пока никого", "No classes yet": "Занятий пока нет", "You are not in this waiting list": "Тебя нет в этом листе ожидания",
}

# texts with a changing part: {0}, {1} are the parts, each part is translated too
RULES = [(re.compile(p), t) for p, t in [
    (r"^(\d+) days left$", "осталось дней: {0}"), (r"^(\d+) days$", "{0} дней"), (r"^(\d+) min$", "{0} мин"),
    (r"^(\d+) visits$", "{0} посещений"), (r"^(\d+) upcoming$", "ближайших: {0}"), (r"^of (\d+)$", "из {0}"),
    (r"^(\d+) of (\d+) visits left$", "осталось {0} из {1} посещений"),
    (r"^(\d+) gym visits · one visit = one day$", "{0} посещений зала · одно посещение = один день"),
    (r"^(\d+) days · (\d+) gym visits, one per day · group classes included$", "{0} дней · {1} посещений зала, одно в день · групповые занятия включены"),
    (r"^(\d+) days · unlimited gym visits · group classes included$", "{0} дней · безлимитные посещения зала · групповые занятия включены"),
    (r"^I paid (.+)$", "Я оплатил {0}"), (r"^Pay (.+)$", "Оплатить {0}"),
    (r"^Hall (.+)$", "Зал {0}"), (r"^Member (\d+)$", "Участник {0}"), (r"^until (.+)$", "до {0}"),
    (r"^(\S+) to (\S+)$", "{0} по {1}"), (r"^· (.+)$", "· {0}"), (r"^password (.+)$", "пароль {0}"),
    (r"^Member: (.+)$", "Клиент: {0}"), (r"^Trainer: (.+)$", "Тренер: {0}"), (r"^Front desk: (.+)$", "Ресепшн: {0}"),
    (r"^Admin: (.+)$", "Админ: {0}"), (r'^Results for "(.*)"$', 'Результаты по запросу "{0}"'),
    (r"^Valid until (.+)\. You can choose the next plan when this one ends\.$", "Действует до {0}. Следующий абонемент можно выбрать, когда закончится этот."),
    (r'^This page is not available for the role "(.+)"\.$', 'Эта страница недоступна для роли "{0}".'),
    (r"^(.+) is reserved\. Show your barcode at the front desk, or pick another way to pay below\.$", "Абонемент «{0}» забронирован. Покажи штрихкод на ресепшене или выбери другой способ оплаты ниже."),
    (r"^(.+): (attended|no-show)$", "{0}: {1}"),
    (r"^(.+): entry allowed\. Visit counted for today\.$", "{0}: вход разрешён. Посещение за сегодня засчитано."),
    (r"^(.+): entry allowed\. Already counted today, no new visit\.$", "{0}: вход разрешён. Сегодня уже засчитано, новое посещение не списано."),
    (r"^Cash accepted\. (.+) is active until (.+)\.$", "Наличные приняты. Абонемент «{0}» активен до {1}."),
    (r"^Account of (.+) is closed\.$", "Аккаунт {0} закрыт."),
    (r"^Too many wrong passwords\. Try again in (\S+)$", "Слишком много неверных паролей. Попробуй снова через {0}"),
    (r"^(.+): (active|blocked)$", "{0}: {1}"),
    (r"^level ([^·]+)$", "уровень {0}"), (r"^Level ([^·]+)$", "Уровень {0}"),
    (r"^(January|February|March|April|May|June|July|August|September|October|November|December) (\d{4})$", "{0} {1}"),
    (r"^(\d+) of (\d+) flames to the next level$", "{0} из {1} огоньков до следующего уровня"),
    (r"^(\d+) gym days in one week: 2 flames and \+1 week to the streak$", "{0} дня в зале за неделю: 2 огонька и +1 неделя к стрику"),
    (r"^(\d+) women and (\d+) men with the most flames of the month$", "{0} девушек и {1} мужчин с наибольшим числом огоньков за месяц"),
    (r"^Places 1-(\d+) get a free month at the end of the season\. Only the first name is shown\.$",
     "Места 1-{0} получают бесплатный месяц в конце сезона. Показывается только имя."),
    (r"^(\d+) this month$", "{0} в этом месяце"), (r"^Day (\d)$", "День {0}"), (r"^tier (\d) of 5$", "оценка {0} из 5"),
    (r"^([\d.]+) cm$", "{0} см"), (r"^([\d.]+) kg$", "{0} кг"), (r"^(\d)/3 today$", "{0}/3 сегодня"),
    (r"^(\d+ x [\d-]+), rest (.+)$", "{0}, отдых {1}"),
    (r"^(\d+) min, intervals 30 s hard / 60 s easy$", "{0} мин, интервалы 30 с быстро / 60 с легко"),
    (r"^(\d+-\d+) min, intervals 30 s hard / 60 s easy$", "{0} мин, интервалы 30 с быстро / 60 с легко"),
    (r"^(\d+) min easy, as warm-up$", "{0} мин легко, как разминка"), (r"^(\d+) min steady$", "{0} мин в ровном темпе"), (r"^(\d+) new this month$", "новых за месяц: {0}"),
    (r"^(\d+) in 14 days$", "{0} за 14 дней"), (r"^refunds (.+)$", "возвраты {0}"), (r"^this week (\d+)/(\d+)$", "эта неделя {0}/{1}"),
    (r"^(\d+) no-shows$", "неявок: {0}"), (r"^(\d+) flames$", "огоньков: {0}"), (r"^next level at (\d+)$", "следующий уровень с {0}"), (r"^weeks with (\d+) gym days$", "недель с {0} днями в зале"),
    (r"^\+2 flames at (\d+) days$", "+2 огонька за {0} дня"),
    (r"^Refund of (\d+) KZT for (.+) is sent to the same card or Kaspi\.$", "Возврат {0} ₸ за «{1}» отправлен на ту же карту или Kaspi."),
    (r"^Reservation of (.+) is cancelled\.$", "Бронь абонемента «{0}» отменена."),
    (r"^In queue · #(\d+)$", "В очереди · №{0}"), (r"^#(\d+) in queue$", "№{0} в очереди"),
    (r"^(\d+) in waiting list$", "в очереди: {0}"),
    (r"^You are number (\d+) in the waiting list\. We will notify you\.$", "Ты номер {0} в листе ожидания. Мы пришлём уведомление."),
    (r"^You got a place in (.+) on (\S+) at (\S+)\. You are booked\.$", "Освободилось место: {0}, {1} в {2}. Ты записан."),
    (r"^A place in (.+) became free, but you have no active membership\.$", "В {0} освободилось место, но у тебя нет активного абонемента."),
    (r"^Attempts left before a 5 minute pause: (\d+)$", "Осталось попыток до паузы 5 минут: {0}"),
]]

MONTHS_RU = {"January": "Январь", "February": "Февраль", "March": "Март", "April": "Апрель", "May": "Май", "June": "Июнь",
             "July": "Июль", "August": "Август", "September": "Сентябрь", "October": "Октябрь", "November": "Ноябрь",
             "December": "Декабрь"}
RU.update(MONTHS_RU)

DAYS = {"Monday": "Понедельник", "Tuesday": "Вторник", "Wednesday": "Среда", "Thursday": "Четверг", "Friday": "Пятница",
        "Saturday": "Суббота", "Sunday": "Воскресенье", "Mon": "Пн", "Tue": "Вт", "Wed": "Ср", "Thu": "Чт", "Fri": "Пт",
        "Sat": "Сб", "Sun": "Вс"}
WORDS = re.compile(r"\b(" + "|".join(DAYS) + r")\b(?=,? \d)")

# week 13 · Askhat: Kazakh and Chinese
from .i18n_kk import DAYS_KK, KK, RULES_KK  # noqa: E402
from .i18n_zh import DAYS_ZH, RULES_ZH, ZH  # noqa: E402
from . import i18n_week14 as W14  # noqa: E402   week 14: texts of all members in one file

for _en, _ru, _kk, _zh in W14.TEXTS:
    RU[_en], KK[_en], ZH[_en] = _ru, _kk, _zh
# week 14 · Bakhyt: the pass is a QR code now. Every old text with "barcode" gets a copy with "QR code"
for _d, _old, _new in ((RU, "штрихкод", "QR-код"), (KK, "штрихкод", "QR-код"), (ZH, "条形码", "二维码")):
    for _en in [k for k in _d if "barcode" in k]:
        _d[_en.replace("barcode", "QR code")] = _d[_en].replace(_old, _new).replace(_old.capitalize(), _new)
for _rules, _old, _new, _raw in ((RULES, "штрихкод", "QR-код", False), (RULES_KK, "штрихкод", "QR-код", True),
                                 (RULES_ZH, "条形码", "二维码", True)):
    for _r in [r for r in _rules if "barcode" in (r[0] if _raw else r[0].pattern)]:
        _pat = (_r[0] if _raw else _r[0].pattern).replace("barcode", "QR code")
        _rules.append((_pat if _raw else re.compile(_pat), _r[1].replace(_old, _new)))
for _p, _ru, _kk, _zh in W14.RULES:
    RULES.append((re.compile(_p), _ru)); RULES_KK.append((_p, _kk)); RULES_ZH.append((_p, _zh))


def _lang(texts, rules, days):
    rules = [(re.compile(p), t) for p, t in rules]
    return {"texts": texts, "rules": rules, "days": days,
            "words": re.compile(r"\b(" + "|".join(days) + r")\b(?=,? \d)")}


LANGS = {"ru": {"texts": RU, "rules": RULES, "days": DAYS, "words": WORDS},
         "kk": _lang(KK, RULES_KK, DAYS_KK), "zh": _lang(ZH, RULES_ZH, DAYS_ZH)}
CODES = ("en", "ru", "kk", "zh")

TEXT = re.compile(r">([^<>]+)<")
ATTR = re.compile(r'(placeholder|aria-label)="([^"]+)"')


def translate_one(core, lang="ru"):
    L = LANGS[lang]
    if core in L["texts"]:
        return L["texts"][core]
    for pattern, tr in L["rules"]:
        m = pattern.match(core)
        if m:
            return tr.format(*[translate_one(g, lang) or g for g in m.groups()])
    return None


def translate(text, lang="ru"):
    core = text.strip()
    if not core:
        return text
    out = translate_one(core, lang)
    if out is None and " · " in core:            # "Yoga · Hall A · 60 min": translate every part
        out = " · ".join(translate_one(part.strip(), lang) or part for part in core.split(" · "))
    if out is None:
        out = core
    L = LANGS[lang]
    out = L["words"].sub(lambda m: L["days"][m.group(0)], out)        # week days inside dates
    return text.replace(core, out)


def translate_html(html, lang="ru"):
    html = TEXT.sub(lambda m: ">" + translate(m.group(1), lang) + "<", html)
    return ATTR.sub(lambda m: f'{m.group(1)}="{translate(m.group(2), lang)}"', html)


def search_words(q):
    """Askhat: a word in any language also finds the English data: "йога" / "瑜伽" -> "Yoga"."""
    q = q.lower()
    return [en for L in LANGS.values() for en, tr in L["texts"].items() if q in tr.lower() and len(en) < 40]


LANG_COOKIE = "lang"
YEAR = 60 * 60 * 24 * 365


def get_lang(request):
    """Week 14 · Radmir: the language survives log out / log in and a restart of the phone app.
    Order: session -> cookie on this device (1 year) -> English."""
    lang = request.session.get("lang") or request.COOKIES.get(LANG_COOKIE) or "en"
    return lang if lang in CODES else "en"


def remember_lang(request, response, lang):
    """Save the choice in the session, in a cookie for a year and in the account (other devices)."""
    lang = lang if lang in CODES else "en"
    request.session["lang"] = lang
    response.set_cookie(LANG_COOKIE, lang, max_age=YEAR, samesite="Lax")
    profile = getattr(request.user, "profile", None) if request.user.is_authenticated else None
    if profile is not None and profile.lang != lang:
        profile.lang = lang
        profile.save(update_fields=["lang"])
    return response


class TranslateMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        lang = get_lang(request)
        if (lang in LANGS and not request.path.startswith("/admin")
                and response.get("Content-Type", "").startswith("text/html") and not response.streaming):
            response.content = translate_html(response.content.decode("utf-8"), lang).encode("utf-8")
        return response

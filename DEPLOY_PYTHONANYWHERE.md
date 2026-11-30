# QUAT gym · деплой на PythonAnywhere (для друга и его ИИ-агента)

Это **теневой репозиторий только для деплоя** (`gym-booking-deploy`). Основной репозиторий команды с историей коммитов — `gym-booking-system`, там коммиты по шагам. Сюда Радмир кладёт готовую версию, сервер берёт код отсюда.

Сайт: `https://YOURNAME.pythonanywhere.com` (YOURNAME = логин на PythonAnywhere).
Стек: Django 6 + SQLite, без отдельной базы. Нужен **Python 3.12 или 3.13**.

---
## 0. Правила про секреты (обязательно)
| Секрет | Где хранится | Где НЕ должен быть |
|---|---|---|
| `DJANGO_SECRET_KEY` | только в `~/gym-booking-deploy/.env` на сервере (создаётся скриптом сам) | GitHub, чаты, скриншоты. **Не менять после запуска**: от него зависят входы и подписи QR-пропусков |
| `OPENROUTER_API_KEY` (ИИ-тренер) | только в `.env` на сервере. Радмир передаёт его лично (Telegram), не в репозиторий | GitHub, issues, коммиты, логи ИИ-агента |
| Пароль админа сайта | меняется сразу после первого запуска (шаг 5) | этот файл |
| Доступ к приватному репо | deploy key (SSH-ключ сервера, только чтение), шаг 1 | личный пароль GitHub на сервере |
| База `db.sqlite3` | только на сервере, в `.gitignore` | GitHub |

`.env` и `db.sqlite3` уже в `.gitignore`. Перед любым `git add` проверяй `git status`: этих файлов там быть не должно. Права на файл: `chmod 600 .env`.

---
## 1. Доступ сервера к GitHub (репозиторий приватный)
В **Bash console** на PythonAnywhere:
```bash
ssh-keygen -t ed25519 -C "pythonanywhere-gym" -f ~/.ssh/gym_deploy -N ""
cat ~/.ssh/gym_deploy.pub
cat >> ~/.ssh/config <<'CFG'
Host github.com
  IdentityFile ~/.ssh/gym_deploy
  IdentitiesOnly yes
CFG
```
Скопировать строку `ssh-ed25519 ...` -> GitHub -> репозиторий `gym-booking-deploy` -> Settings -> Deploy keys -> Add deploy key -> вставить, **Allow write access НЕ ставить** -> Add.
(Добавить ключ может только владелец репо, Радмир. Если ты не владелец, скинь ему публичный ключ: он не секретный. Приватный файл `~/.ssh/gym_deploy` никому не отправлять.)

## 2. Скачать код
```bash
cd ~
git clone git@github.com:asimzhanovvv/gym-booking-deploy.git gym-booking-deploy
```
Если спросит `Are you sure you want to continue connecting` -> `yes`.

## 3. Установка одной командой
```bash
bash ~/gym-booking-deploy/pythonanywhere/first_setup.sh
```
Скрипт: создаёт virtualenv `~/.virtualenvs/gym`, ставит зависимости, создаёт `.env` с новым секретным ключом и твоим логином, делает миграции, собирает статику, заливает тестовые данные.
Потом вписать ключ ИИ:
```bash
nano ~/gym-booking-deploy/.env      # строка OPENROUTER_API_KEY=... (ключ от Радмира), Ctrl+O, Enter, Ctrl+X
```

## 4. Веб-приложение (вкладка Web)
1. **Add a new web app** -> Next -> **Manual configuration** (не "Django"!) -> **Python 3.13** (или 3.12, как у virtualenv).
2. **Virtualenv**: `/home/YOURNAME/.virtualenvs/gym`
3. **Code**: Source code `/home/YOURNAME/gym-booking-deploy`, Working directory тот же.
4. **WSGI configuration file** (ссылка на `/var/www/YOURNAME_pythonanywhere_com_wsgi.py`): удалить всё, вставить содержимое `pythonanywhere/wsgi.py` из репо, заменить `YOURNAME`, Save.
5. **Static files**: URL `/static/` -> Directory `/home/YOURNAME/gym-booking-deploy/staticfiles`
6. **Security**: включить **Force HTTPS** (камера для QR работает только по https).
7. Зелёная кнопка **Reload**. Открыть сайт.

## 5. Сразу после первого запуска
```bash
cd ~/gym-booking-deploy && ~/.virtualenvs/gym/bin/python manage.py changepassword admin
```
Тестовые аккаунты (`member1@gym.kz`, `gate@gym.kz` и др., пароль `gym12345`) открытые: это демо для преподавателя. Для настоящих клиентов их не использовать.

## 6. Обновление (каждый раз, когда Радмир запушил новую версию)
```bash
bash ~/gym-booking-deploy/pythonanywhere/update.sh
```
Делает: `git pull`, зависимости, миграции, статику, перезапуск сайта. База и `.env` не трогаются.
Сбросить демо-данные (СТИРАЕТ всё в базе): `cd ~/gym-booking-deploy && ~/.virtualenvs/gym/bin/python manage.py seed`, затем снова шаг 5.

## 7. Задача по расписанию (вкладка Tasks, по желанию)
Daily task, время любое: `/home/YOURNAME/.virtualenvs/gym/bin/python /home/YOURNAME/gym-booking-deploy/manage.py close_classes`
(закрывает прошедшие занятия: пришёл / не пришёл. Это же делается само при открытии страниц тренера и отчётов.)

## 8. Проверка
| Что | Как |
|---|---|
| Сайт открывается | главная, вход `member1@gym.kz` / `gym12345` |
| QR | Пропуск -> QR-код |
| Камера | `reception@gym.kz` -> Ресепшн -> "Сканировать камерой" (нужен https) |
| Турникет | `gate@gym.kz` на планшете |
| ИИ | `member1` -> Тренировки -> Личная · AI -> "Переделать с ИИ" -> пометка "Составил QUAT Coach" |
| Ошибки | Web -> **Error log** и **Server log** |

## 9. Частые проблемы
| Симптом | Причина / решение |
|---|---|
| `DisallowedHost` | в `.env` неверный `DJANGO_ALLOWED_HOSTS`, должен быть `YOURNAME.pythonanywhere.com`. Reload |
| CSRF 403 при входе | `DJANGO_CSRF_TRUSTED_ORIGINS=https://YOURNAME.pythonanywhere.com` (с https). Reload |
| Нет стилей | шаг 4.5 (Static files) + `collectstatic`, путь `staticfiles` |
| `SyntaxError` / Django не ставится | virtualenv на Python < 3.12. Удалить `~/.virtualenvs/gym`, Account -> System image -> новейший, снова шаг 3 |
| ИИ: "AI is not available now" | нет ключа в `.env` или он неверный; `openrouter.ai` есть в allowlist бесплатного аккаунта. После правки `.env` нажать Reload |
| `Permission denied (publickey)` при git | шаг 1: deploy key не добавлен или `~/.ssh/config` не создан |
| Камера не включается | сайт открыт по http: включить Force HTTPS |

---
## Для ИИ-агента (Claude / Cursor / др.), который помогает с деплоем
Выполняй шаги 1-8 по порядку. Ограничения:
1. **Никогда** не коммить и не выводить в ответ содержимое `.env`, `~/.ssh/gym_deploy`, `db.sqlite3`. Ключ OpenRouter не запрашивай в чате и не вставляй в файлы репозитория: пользователь вписывает его сам через `nano`.
2. Не меняй `DJANGO_SECRET_KEY` в существующем `.env`.
3. Код приложения в этом репо не правь: исправления делает Радмир в основном репо, сюда приходит готовая версия. Если нужна правка для сервера, опиши её пользователю.
4. `manage.py seed` стирает базу: запускай только при первой установке или по явной просьбе.
5. Команды выполняй в Bash console PythonAnywhere; настройки вкладки Web (Manual configuration, virtualenv, static, Force HTTPS, Reload) делаются в браузере.
6. После любой правки `.env` или кода: Reload веб-приложения (или `touch` WSGI-файла).

---
## Для Радмира: как обновлять этот репо
Готовая версия = папка `Source`. Скопировать изменённые файлы `booking/`, `gym/`, `manage.py` из `Source` в эту папку (без `tests*.py`, `.env`, `db.sqlite3`), затем:
```
git add -A
git status          # .env и db.sqlite3 в списке быть не должно
git commit -m "Update to week N"
git push
```
и написать другу: "обновил, запусти update.sh".

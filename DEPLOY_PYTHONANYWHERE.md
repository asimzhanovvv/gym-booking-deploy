# QUAT gym · деплой на PythonAnywhere

Сайт: **https://quatgym.pythonanywhere.com** (аккаунт PythonAnywhere `quatgym`, бесплатный).
Код на сервер берётся из этого репозитория (`asimzhanovvv/gym-booking-deploy`, публичный, без секретов).
Основной репозиторий команды с коммитами по шагам: `gym-booking-system`.

Стек: Django 6 + SQLite, Python 3.12.

---
## Как устроено на сервере (уже настроено 30.11.2026)
| Что | Где |
|---|---|
| Код | `~/gym-booking-deploy` (git clone по HTTPS) |
| Секреты и настройки | `~/gym-booking-deploy/.env` (в git его нет) |
| База | `~/gym-booking-deploy/db.sqlite3` (в git её нет) |
| Virtualenv | `~/.virtualenvs/gym_env` (ссылка `~/.virtualenvs/gym` ведёт туда же) |
| WSGI | `/var/www/quatgym_pythonanywhere_com_wsgi.py`, указывает на `~/gym-booking-deploy` |
| Статика | вкладка Web -> Static files: `/static/` -> `/home/quatgym/gym-booking-deploy/staticfiles` |
| Старая версия (неделя 13) | `~/gym-booking-system` и архив `~/backup-week13-2026-11-30.tgz` |

Бесплатный аккаунт ходит в интернет только по HTTP(S) через allowlist: GitHub по SSH **не работает**, поэтому репозиторий публичный и клонируется по `https://`. `openrouter.ai` в allowlist есть.

---
## 0. Секреты
| Секрет | Где хранится | Где НЕ должен быть |
|---|---|---|
| `DJANGO_SECRET_KEY` | только `.env` на сервере | GitHub, чаты, скриншоты. **Не менять**: от него зависят входы и подписи QR-пропусков |
| `OPENROUTER_API_KEY` | только `.env` на сервере, вписывает владелец ключа сам | GitHub, коммиты, чат с ИИ-агентом |
| Пароль аккаунта PythonAnywhere | у владельца аккаунта | этот файл, чаты |
| `db.sqlite3` | только сервер | GitHub |

Перед любым `git add` проверять `git status`: `.env` и `db.sqlite3` там быть не должно (они в `.gitignore`).

## 1. Обновить сайт (каждый раз после push в этот репо)
Bash console на PythonAnywhere:
```bash
bash ~/gym-booking-deploy/pythonanywhere/update.sh
```
Делает: `git pull`, зависимости, миграции, статику, перезапуск сайта. База и `.env` не трогаются.

## 2. Вписать или сменить ключ OpenRouter
Files -> `/home/quatgym/gym-booking-deploy/.env` -> строка `OPENROUTER_API_KEY=` -> ключ сразу после `=` -> Save. Затем Web -> **Reload**.

## 3. Раз в месяц
Web -> **Run until 1 month from today**, иначе бесплатный сайт отключат.

## 4. Проверка
| Что | Как |
|---|---|
| Сайт | главная и вход открываются |
| QR | Пропуск -> QR-код |
| Камера | Ресепшн -> "Сканировать камерой" (только по https) |
| ИИ | Тренировки -> Личная · AI -> "Переделать с ИИ" -> пометка "Составил QUAT Coach" |
| Ошибки | Web -> **Error log** и **Server log** |

## 5. Частые проблемы
| Симптом | Решение |
|---|---|
| После обновления вид "разъехался" (огромные иконки, нет стилей) | браузер держит старый CSS: Ctrl+F5. Чтобы этого не было у других, при каждом изменении css/js поднимать `VERSION` в `booking/static/booking/sw.js` (`quat-v12` -> `quat-v13`): ссылки на файлы получают новый `?v=` |
| `DisallowedHost` / CSRF 403 | в `.env`: `DJANGO_ALLOWED_HOSTS=quatgym.pythonanywhere.com`, `DJANGO_CSRF_TRUSTED_ORIGINS=https://quatgym.pythonanywhere.com`, Reload |
| Нет стилей вообще | Static files путь из таблицы выше + `collectstatic` (делает `update.sh`) |
| ИИ: "AI is not available now" | нет или неверный ключ в `.env`, после правки Reload |
| Камера не включается | сайт открыт по http: Web -> Force HTTPS |
| `git pull` ругается на локальные изменения | файлы на сервере руками не править; `git status`, затем `git checkout -- <файл>` |

## 6. Откат на неделю 13 (если всё сломалось)
В WSGI-файле заменить путь на `/home/quatgym/gym-booking-system`, в Static files на `/home/quatgym/gym-booking-system/staticfiles`, Reload. Новая база (с миграциями 0011-0015) остаётся в `~/gym-booking-deploy`.

## 7. Установка на новый аккаунт с нуля
```bash
cd ~ && git clone https://github.com/asimzhanovvv/gym-booking-deploy.git
bash ~/gym-booking-deploy/pythonanywhere/first_setup.sh
```
Скрипт создаёт `~/.virtualenvs/gym`, `.env` с новым секретом, миграции, статику, тестовые данные. Потом вкладка Web: Manual configuration, Python 3.12/3.13, virtualenv `~/.virtualenvs/gym`, WSGI из `pythonanywhere/wsgi.py` (заменить `YOURNAME`), Static files как выше, Force HTTPS, Reload. Сразу сменить пароль админа: `~/.virtualenvs/gym/bin/python ~/gym-booking-deploy/manage.py changepassword admin`.

---
## Для ИИ-агента
1. Никогда не выводи и не коммить `.env`, `db.sqlite3`. Ключ OpenRouter не запрашивай: его вписывает человек.
2. Не меняй `DJANGO_SECRET_KEY`.
3. Код на сервере не правь руками: только `update.sh`. Правки идут через репозиторий.
4. `manage.py seed` стирает базу: только при установке с нуля или по явной просьбе.
5. После правки `.env` или кода: Reload (или `touch` WSGI-файла).

## Для Радмира: как обновлять этот репо
Скопировать изменённые файлы `booking/`, `gym/`, `manage.py` из `Source` в эту папку (без `tests*.py`, `.env`, `db.sqlite3`), затем `push_update.bat` (или вручную `git add -A`, `git status`, `git commit`, `git push`), потом на сервере шаг 1.

# AI Best Friend — Telegram MVP

Добро пожаловать! Это минимально жизнеспособная версия (MVP) «ИИ‑подруги» для Telegram.
Фичи MVP:
- Онбординг с выбором тона/границ/частоты сообщений
- Ежедневный проактивный чек‑ин (JobQueue) в выбранное время
- Память: заметки и короткие факты о пользователе (SQLite)
- Ответы ИИ с учётом профиля и последних заметок
- Команды: /start /profile /help /erase /reset

## Быстрый старт (без Docker)
1) Создайте бота у @BotFather → получите **BOT_TOKEN**.
2) Создайте API‑ключ в вашем LLM‑провайдере (по умолчанию OpenAI) → **OPENAI_API_KEY**.
3) Скопируйте `.env.example` в `.env` и заполните значения.
4) Установите Python 3.10+.
5) Установка зависимостей:
   ```bash
   python -m venv .venv && source .venv/bin/activate  # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
6) Запустите бота (polling):
   ```bash
   python -m app.main
   ```
   В Telegram откройте вашего бота и отправьте `/start`.

## Запуск в Docker
```bash
docker compose up --build
```
По умолчанию используется polling (без внешнего вебхука). Для прод выката можно включить вебхук позднее.

## Переменные окружения (.env)
- BOT_TOKEN=токен_бота_от_BotFather
- OPENAI_API_KEY=ваш_ключ_OpenAI
- MODEL=gpt-4o-mini  # можно заменить на другой
- TZ=Europe/Berlin   # часовой пояс по умолчанию
- CHECKIN_HOUR=9     # дефолтное время ежедневного сообщения (0-23)

## Структура
```
ai_best_friend_telegram_mvp/
├── app/
│   ├── __init__.py
│   ├── main.py         # вход, обработчики Telegram, расписание
│   ├── config.py       # загрузка .env
│   ├── db.py           # SQLite, таблицы, CRUD
│   ├── llm.py          # вызовы LLM
│   ├── prompts.py      # системные промпты и шаблоны
│   ├── safety.py       # фильтры и безопасные ответы
│   └── utils.py        # утилиты (время, формат)
├── scripts/
│   └── seed.py         # пример добавления заметок/тестов
├── requirements.txt
├── docker-compose.yml
├── .env.example
└── README.md
```

## Дальше по плану
- Поддержка голосовых (STT/TTS)
- Mini App (календарь настроения, платёжка)
- Персистентная память на Postgres + pgvector
- Контент‑модерация расширенная + кризисные сценарии

Удачи! — ваш технический сооснователь 🛠️


**Язык: русский (RU-only на старте). Имя подруги: Ника.**


Новые команды:
- `/checkin_now` — прислать утренний вопрос прямо сейчас (для теста)
- `/sethour <0-23>` — изменить час ежедневного сообщения

# FitBook: запись на тренировки
React + Flask + SQLite/PostgreSQL, JWT. Требования и таблица эндпоинтов: [SPEC.md](SPEC.md).

## Локальный запуск (Windows)
Нужны Python 3.12+ и Node.js LTS.

Бэкенд:

    cd backend
    python -m venv venv
    venv\Scripts\python -m pip install -r requirements.txt
    copy .env.example .env
    venv\Scripts\python -m flask --app app create-admin
    venv\Scripts\python -m flask --app app run

Фронтенд (во втором терминале): `cd frontend`, `npm install`, `npm run dev`, открыть http://localhost:5173.

Тесты: `venv\Scripts\python -m pytest`. Стиль: `venv\Scripts\python -m ruff check .`, `npm run lint`.

## Переменные окружения
| Переменная | Где | Назначение |
|---|---|---|
| JWT_SECRET_KEY | backend | ключ подписи токенов, от 32 символов |
| DATABASE_URL | backend | адрес БД |
| CORS_ORIGIN | backend | адрес фронтенда без `/` в конце |
| ADMIN_EMAIL, ADMIN_PASSWORD | backend | для команды create-admin |
| VITE_API_URL | frontend | адрес API без `/` в конце |

## Запуск в облаке
1. Neon: создать базу PostgreSQL и скопировать строку подключения.
2. Render, Web Service из этого репозитория: Root Directory `backend`, Build `pip install -r requirements.txt`, Start `gunicorn "app:create_app()"`. Задать DATABASE_URL, JWT_SECRET_KEY, CORS_ORIGIN.
3. Vercel: Root Directory `frontend`, задать VITE_API_URL (адрес Render).
4. Администратор: локально указать в `.env` DATABASE_URL от Neon и выполнить create-admin.

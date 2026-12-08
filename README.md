# Task FastAPI — CRUD користувачів

Асинхронний REST API на **FastAPI + SQLAlchemy 2 (async) + PostgreSQL (asyncpg)**.

## Що зроблено

### API (`/users`)

Метод

Шлях

Опис

Коди відповіді

`POST`

`/users/`

створити користувача

`201`, `409` дублікат, `422` невалідні дані

`GET`

`/users/{id}`

отримати користувача

`200`, `404`, `422`

`PATCH`

`/users/{id}`

часткове оновлення

`200`, `404`, `409`, `422`

`DELETE`

`/users/{id}`

видалити користувача

`204`, `404`

`GET`

`/health`

перевірка стану сервісу

`200`

### Виправлені баги

1.  **`POST /users/` не повертав `id`.** Ендпоінт мав `response_model=UserCreate`, тепер має `UserResponse`.
2.  **Дублікат `username`/`email` давав `500`.** Тепер `UserService` перехоплює `IntegrityError`, робить `rollback()` і кидає доменне `UserAlreadyExistsError`, а роутер перетворює його на `409 Conflict`. Так само для `PATCH`. Унікальність перевіряє сама БД (UNIQUE-обмеження), без попереднього `SELECT`, тому немає race condition.

### Тести (`app/tests`)

-   **21 тест**: CRUD, `404`, `422` (валідація), `409` (дублікати), порожній `PATCH`, повторне видалення, працездатність сесії після помилки, ізоляція тестів.
-   Тести працюють на **окремій базі PostgreSQL `task_fastapi_test`**, бойова `task_fastapi` не зачіпається (у `conftest.py` є запобіжник: назва бази мусить закінчуватися на `_test`).
-   **Ізоляція:** кожен тест іде всередині зовнішньої транзакції, яка відкочується наприкінці. Сесія створена з `join_transaction_mode="create_savepoint"`, тому `commit()` у сервісі фіксує лише SAVEPOINT.
-   **HTTP без сервера:** `httpx.AsyncClient` + `ASGITransport`, залежність `get_db` підміняється через `app.dependency_overrides`.

### Інше

-   `.gitignore`: `.env`, `.venv`, кеші, налаштування IDE.
-   `requirements-dev.txt`: залежності для тестів.
-   `Dockerfile`, сервіс `app` у `docker-compose.yml`, `.dockerignore`, `.env.example`.
-   У `requirements.txt` додано `asyncpg`, `email-validator`, `uvicorn`, `SQLAlchemy[asyncio]` (greenlet).

## Структура

```
.
├── main.py                  # FastAPI app, lifespan, CORS
├── app/
│   ├── api/routers/users.py # HTTP-шар: ендпоінти, коди відповідей
│   ├── user/
│   │   ├── models.py        # SQLAlchemy-модель User
│   │   ├── schemas.py       # Pydantic-схеми
│   │   └── services.py      # бізнес-логіка, робота з БД
│   ├── core/
│   │   ├── config.py        # налаштування з .env
│   │   └── database.py      # engine, сесії, get_db
│   └── tests/
│       ├── conftest.py      # фікстури: тестова БД, сесія, клієнт
│       └── test_users.py
├── Dockerfile               # образ застосунку
├── docker-compose.yml       # db (PostgreSQL 17) + app
└── pytest.ini
```

## Запуск через Docker (рекомендовано)

Потрібен лише Docker.

```bash
cp .env.example .env        # за потреби змінити паролі/порти
docker compose up -d --build
```

-   API: [http://localhost:8000](http://localhost:8000), документація: [http://localhost:8000/docs](http://localhost:8000/docs)
-   PostgreSQL з хоста: `localhost:5440`
-   Зупинити: `docker compose down` (з видаленням даних БД: `docker compose down -v`)

Як це влаштовано:

-   `app` стартує лише після того, як `db` пройшов healthcheck (`depends_on: condition: service_healthy`).
-   Усередині docker-мережі застосунок ходить у БД за адресою `db:5432`; compose перевизначає `POSTGRES_HOST`/`POSTGRES_PORT` з `.env`, тож той самий `.env` працює і локально, і в Docker.
-   `.env` не потрапляє в образ (`.dockerignore`), змінні передає compose.
-   Процес у контейнері працює від непривілейованого користувача `appuser`.

## Локальний запуск (без Docker для застосунку)

```bash
docker compose up -d db
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn main:app --reload
```

## Тести

Один раз створити тестову базу:

```bash
docker exec -it task-fastapi-db psql -U postgres -c "CREATE DATABASE task_fastapi_test;"
```

Запуск:

```bash
pytest -v
```
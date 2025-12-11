# Movies API

Асинхронный API для онлайн-кинотеатра на FastAPI с Elasticsearch и Redis. Предоставляет быстрый поиск фильмов, жанров и персон с кэшированием.

## Что умеет

### Фильмы
- Список фильмов с пагинацией и сортировкой
- Поиск фильмов по названию и описанию
- Детальная информация о фильме
- Фильтрация по жанру
- Похожие фильмы

### Жанры
- Список всех жанров
- Детальная информация о жанре
- Фильмы по жанру

### Персоны
- Поиск персон (актёры, режиссёры, сценаристы)
- Детальная информация о персоне
- Фильмы с участием персоны

### Интеграция и безопасность
- **Интеграция с Auth-сервисом** ⭐ NEW
- **JWT аутентификация** ⭐ NEW
- **Проверка ролей пользователей** ⭐ NEW
- **Graceful Degradation при отказе Auth** ⭐ NEW

### Производительность
- Кэширование в Redis (TTL: 5 минут)
- Асинхронные запросы к Elasticsearch
- Пагинация для больших результатов

### Мониторинг
- **Distributed Tracing с Jaeger** ⭐ NEW
- **x-request-id для корреляции логов** ⭐ NEW
- Health check endpoint

## Технологии

**Backend:**
- FastAPI 0.104.1
- Python 3.11+
- Uvicorn (ASGI server)

**Поиск:**
- Elasticsearch 8.x для полнотекстового поиска

**Кэш:**
- Redis 7 для кэширования результатов

**Аутентификация:**
- httpx для интеграции с Auth-сервисом
- JWT токены

**Tracing:**
- OpenTelemetry + Jaeger для distributed tracing

**Тесты:**
- pytest + pytest-asyncio
- Функциональные тесты

## Структура проекта

```
movies_api/
├── app/
│   ├── main.py              # Точка входа
│   └── src/
│       ├── api/
│       │   ├── dependencies.py  # Auth dependencies
│       │   └── v1/
│       │       ├── films.py     # Фильмы
│       │       ├── genres.py    # Жанры
│       │       └── persons.py   # Персоны
│       ├── core/
│       │   ├── config.py        # Настройки
│       │   ├── auth_client.py   # HTTP клиент для Auth
│       │   └── tracing.py       # OpenTelemetry setup
│       ├── db/
│       │   ├── elastic.py       # Elasticsearch
│       │   └── redis.py         # Redis
│       ├── middleware/
│       │   ├── auth.py          # Auth middleware
│       │   └── request_id.py    # x-request-id middleware
│       ├── models/              # Pydantic модели
│       │   ├── film.py
│       │   ├── genre.py
│       │   └── person.py
│       └── services/            # Бизнес-логика
│           ├── film.py
│           ├── genre.py
│           └── person.py
├── docker-compose.yml
└── requirements.txt
```

## Быстрый старт

### Клонирование и настройка

```bash
git clone <repository_url>
cd movies_api

# Скопировать конфиг
cp .env.example .env

# Отредактировать .env
nano .env
```

### Запуск через Docker

```bash
# Запустить всё (Elasticsearch, Redis, Movies API)
docker-compose up -d

# Посмотреть логи
docker-compose logs -f movies-api

# Загрузить тестовые данные в Elasticsearch
docker-compose exec movies-api python load_data.py
```

### Проверка

```bash
# Health check
curl http://localhost:8001/health

# Документация
open http://localhost:8001/docs

# Список фильмов
curl http://localhost:8001/api/v1/films
```

## Конфигурация

Основные параметры в `.env`:

```env
# Приложение
DEBUG=False
PROJECT_NAME=Movies API

# Elasticsearch
ELASTIC_HOST=elasticsearch
ELASTIC_PORT=9200

# Redis
REDIS_HOST=redis
REDIS_PORT=6379
CACHE_EXPIRE_IN_SECONDS=300

# Auth Service Integration
AUTH_SERVICE_URL=http://auth-service:8000
AUTH_CACHE_TTL=300
GRACEFUL_DEGRADATION_ENABLED=True

# Jaeger Tracing
JAEGER_ENABLED=True
JAEGER_HOST=jaeger
JAEGER_PORT=6831
SERVICE_NAME=movies-api

# CORS
CORS_ORIGINS=["http://localhost:3000"]
```

## API Endpoints

### Films
- `GET /api/v1/films` - список фильмов (пагинация, сортировка, фильтр по жанру)
- `GET /api/v1/films/search` - поиск фильмов по названию/описанию
- `GET /api/v1/films/{film_id}` - детали фильма
- `GET /api/v1/films/{film_id}/similar` - похожие фильмы

### Genres
- `GET /api/v1/genres` - список жанров
- `GET /api/v1/genres/{genre_id}` - детали жанра

### Persons
- `GET /api/v1/persons/search` - поиск персон
- `GET /api/v1/persons/{person_id}` - детали персоны
- `GET /api/v1/persons/{person_id}/films` - фильмы персоны

### System
- `GET /health` - статус сервиса

Полная документация: http://localhost:8001/docs

## Примеры использования

### Список фильмов

```bash
# Первая страница
curl "http://localhost:8001/api/v1/films?page=1&size=50"

# С сортировкой по рейтингу
curl "http://localhost:8001/api/v1/films?sort=-imdb_rating"

# Фильтр по жанру
curl "http://localhost:8001/api/v1/films?genre=action"
```

### Поиск фильмов

```bash
curl "http://localhost:8001/api/v1/films/search?query=star+wars"
```

### Детали фильма

```bash
curl "http://localhost:8001/api/v1/films/12345678-1234-1234-1234-123456789012"
```

### С аутентификацией

```bash
# Получить токен от Auth-сервиса
TOKEN=$(curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"login": "user", "password": "password"}' \
  | jq -r '.access_token')

# Использовать токен
curl "http://localhost:8001/api/v1/films" \
  -H "Authorization: Bearer $TOKEN"
```

### С x-request-id

```bash
curl "http://localhost:8001/api/v1/films" \
  -H "x-request-id: my-custom-request-id" \
  -v
```

Response будет содержать тот же `x-request-id`:

```
< x-request-id: my-custom-request-id
```

## Интеграция с Auth-сервисом

### Архитектура

Movies API интегрирован с Auth-сервисом для проверки JWT токенов:

```
Client → Movies API → Auth Service
         ↓ (verify token)
         ↓ (cache result)
         ↓ (handle request)
```

### AuthMiddleware

Автоматически:
1. Извлекает JWT токен из `Authorization: Bearer <token>`
2. Проверяет токен через Auth-сервис (`GET /api/v1/auth/verify`)
3. Кэширует результат в Redis (TTL: 5 минут)
4. Сохраняет информацию о пользователе в `request.state.user`

### Использование в endpoints

**Опциональная аутентификация:**

```python
from fastapi import Request
from src.api.dependencies import get_current_user

@router.get("/films")
async def get_films(request: Request):
    user = get_current_user(request)
    if user:
        # Пользователь аутентифицирован
        user_id = user["user_id"]
        roles = user["roles"]
    # Доступ разрешен всем
```

**Обязательная аутентификация:**

```python
from fastapi import Depends
from src.api.dependencies import require_auth

@router.get("/favorites")
async def get_favorites(user: dict = Depends(require_auth)):
    user_id = user["user_id"]
    # Только для аутентифицированных пользователей
```

**Проверка роли:**

```python
from fastapi import Depends
from src.api.dependencies import require_role

@router.get("/premium-content", dependencies=[Depends(require_role("premium"))])
async def premium_content():
    # Только для пользователей с ролью "premium"
    pass
```

### Graceful Degradation

При недоступности Auth-сервиса:

**Уровень 1: Используется кэш**
```
Auth Service DOWN → Redis Cache HIT → Request processed with cached user info
```

**Уровень 2: Публичный доступ**
```
Auth Service DOWN → Redis Cache MISS → Allow public access (request.state.user = None)
```

**Логирование:**
```
WARNING - Auth service unavailable, using graceful degradation
WARNING - No cached data available, allowing public access
```

### Настройка

В `.env`:

```env
# URL Auth-сервиса
AUTH_SERVICE_URL=http://auth-service:8000

# TTL кэша проверки токенов (секунды)
AUTH_CACHE_TTL=300

# Включить graceful degradation
GRACEFUL_DEGRADATION_ENABLED=True
```

## Distributed Tracing с Jaeger

### Запуск Jaeger

Jaeger уже включен в `docker-compose.yml`:

```bash
docker-compose up -d jaeger
```

**Jaeger UI:** http://localhost:16686

### Настройка

В `.env`:

```env
JAEGER_ENABLED=True
JAEGER_HOST=jaeger
JAEGER_PORT=6831
SERVICE_NAME=movies-api
```

### Использование

**Просмотр traces:**

1. Открыть http://localhost:16686
2. Выбрать Service: `movies-api`
3. Нажать "Find Traces"
4. Кликнуть на trace для просмотра деталей

**Сквозная трассировка:**

Traces показывают полный путь запроса через Movies API и Auth-сервис:

```
Trace: GET /api/v1/films
Duration: 150ms
x-request-id: abc123

├─ movies-api: GET /api/v1/films (150ms)
│  ├─ movies-api: AuthMiddleware (50ms)
│  │  └─ movies-api: HTTP GET auth-service/verify (45ms)
│  │     └─ auth-service: GET /api/v1/auth/verify (40ms)
│  │        ├─ auth-service: Redis GET (2ms)
│  │        └─ auth-service: PostgreSQL SELECT (15ms)
│  └─ movies-api: Elasticsearch search (80ms)
```

**x-request-id propagation:**

Movies API автоматически передает `x-request-id` в Auth-сервис для связывания traces.

**Корреляция логов:**

Все логи содержат `request_id`:

```
2025-12-07 10:00:00 - INFO - Incoming request: GET /api/v1/films - request_id: abc123
2025-12-07 10:00:00 - DEBUG - Propagating x-request-id: abc123
2025-12-07 10:00:01 - INFO - Response: GET /api/v1/films - Status: 200 - request_id: abc123
```

Поиск всех логов для запроса:

```bash
docker-compose logs | grep "abc123"
```

### Отключение Tracing

```env
JAEGER_ENABLED=False
```

## Кэширование

### Стратегия кэширования

**Что кэшируется:**
- Результаты поиска фильмов
- Детали фильмов
- Списки жанров
- Детали персон
- **Результаты проверки токенов** ⭐ NEW

**TTL:**
- Данные из Elasticsearch: 5 минут (300 секунд)
- Проверка токенов: 5 минут (300 секунд)

**Cache Keys:**
```
# Фильмы
films:list:{page}:{size}:{sort}:{genre}
films:search:{query}:{page}:{size}
films:detail:{film_id}

# Жанры
genres:list
genres:detail:{genre_id}

# Персоны
persons:search:{query}:{page}:{size}
persons:detail:{person_id}

# Auth токены
auth:token:{sha256(token)}
```

### Инвалидация кэша

Кэш автоматически истекает через TTL. Для ручной инвалидации:

```bash
# Очистить весь кэш
docker-compose exec redis redis-cli FLUSHDB

# Очистить конкретный ключ
docker-compose exec redis redis-cli DEL "films:list:1:50::-"
```

## Elasticsearch

### Индексы

- `movies` - фильмы
- `genres` - жанры
- `persons` - персоны (актёры, режиссёры, сценаристы)

### Загрузка данных

```bash
# Загрузить тестовые данные
docker-compose exec movies-api python load_data.py

# Проверить индексы
curl http://localhost:9200/_cat/indices?v
```

### Поиск

Используется полнотекстовый поиск Elasticsearch:

```bash
# Поиск фильмов
curl "http://localhost:8001/api/v1/films/search?query=star+wars"

# Поиск персон
curl "http://localhost:8001/api/v1/persons/search?query=harrison+ford"
```

## Тестирование

### Функциональные тесты

```bash
# Установить зависимости
pip install -r requirements.txt

# Запустить тесты
pytest app/src/tests/functional/ -v

# С покрытием
pytest app/src/tests/functional/ --cov=src --cov-report=html
```

### Структура тестов

```
tests/functional/
├── conftest.py              # Фикстуры
├── test_films.py            # Тесты фильмов
├── test_genres.py           # Тесты жанров
└── test_persons.py          # Тесты персон
```

## Мониторинг

### Health Check

```bash
curl http://localhost:8001/health
```

Ответ покажет статус Elasticsearch и Redis:

```json
{
  "status": "healthy",
  "elasticsearch": "connected",
  "redis": "connected"
}
```

### Логи

```bash
# Все логи
docker-compose logs -f movies-api

# Последние 100 строк
docker-compose logs --tail=100 movies-api

# С временными метками
docker-compose logs -t movies-api

# Поиск по request-id
docker-compose logs movies-api | grep "abc123"
```

### Метрики

**Производительность:**
- Без кэша: ~100-200ms (Elasticsearch query)
- С кэшем: ~1-5ms (Redis lookup)
- Улучшение: 20-200x быстрее

**Кэш hit rate:**
- Проверить в Redis:
```bash
docker-compose exec redis redis-cli INFO stats | grep keyspace_hits
```

## Deployment

### Production настройки

В `.env` поменять:

```env
DEBUG=False
LOG_LEVEL=WARNING
CORS_ORIGINS=["https://your-domain.com"]

# Увеличить TTL кэша для production
CACHE_EXPIRE_IN_SECONDS=600

# Настроить Auth-сервис
AUTH_SERVICE_URL=https://auth.your-domain.com
```

### С nginx

```nginx
server {
    listen 80;
    server_name api.your-domain.com;

    location / {
        proxy_pass http://localhost:8001;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Request-ID $request_id;
    }
}
```

### Масштабирование

**Горизонтальное масштабирование:**
- Запустить несколько инстансов Movies API
- Использовать load balancer (nginx, HAProxy)
- Redis и Elasticsearch - shared между инстансами

**Вертикальное масштабирование:**
- Увеличить ресурсы Elasticsearch
- Увеличить Redis memory
- Настроить connection pools

## Troubleshooting

### Elasticsearch не подключается

```bash
# Проверить статус
docker-compose ps elasticsearch

# Посмотреть логи
docker-compose logs elasticsearch

# Проверить индексы
curl http://localhost:9200/_cat/indices?v

# Перезапустить
docker-compose restart elasticsearch
```

### Redis не отвечает

```bash
# Проверить
docker-compose exec redis redis-cli ping

# Посмотреть статистику
docker-compose exec redis redis-cli INFO

# Перезапустить
docker-compose restart redis
```

### Auth-сервис недоступен

**Проверка:**
```bash
curl http://localhost:8000/health
```

**Поведение:**
- Movies API продолжает работать (graceful degradation)
- Используется кэш проверки токенов
- Публичные endpoints доступны без аутентификации

**Логи:**
```bash
docker-compose logs movies-api | grep "Auth service"
```

### Медленные запросы

**Проверить:**
1. Кэш работает (Redis доступен)
2. Elasticsearch индексы созданы
3. Данные загружены в Elasticsearch

**Оптимизация:**
- Увеличить TTL кэша
- Добавить индексы в Elasticsearch
- Настроить Elasticsearch sharding

### CORS ошибки

Добавь свой домен в `.env`:

```env
CORS_ORIGINS=["http://localhost:3000","https://your-domain.com"]
```

## Разработка

### Локальный запуск (без Docker)

```bash
# Установить зависимости
pip install -r requirements.txt

# Запустить Elasticsearch и Redis отдельно
# или через docker-compose up elasticsearch redis

# Запустить сервер
cd app
python main.py

# Или через uvicorn
uvicorn main:app --reload --host 0.0.0.0 --port 8001
```

### Добавление новых endpoints

1. Создать модель в `models/`
2. Создать сервис в `services/`
3. Создать endpoint в `api/v1/`
4. Добавить тесты в `tests/functional/`

### Просмотр Jaeger traces во время разработки

```bash
# Запустить только Jaeger
docker-compose up -d jaeger

# Открыть UI
open http://localhost:16686
```

## Архитектура

### Слои приложения

```
┌─────────────────────────────────────┐
│         API Layer (FastAPI)         │
│  - Endpoints (films, genres, etc)   │
│  - Request validation               │
│  - Response serialization           │
└──────────────┬──────────────────────┘
               ↓
┌─────────────────────────────────────┐
│      Middleware Layer               │
│  - AuthMiddleware (JWT verify)      │
│  - RequestIDMiddleware (tracing)    │
└──────────────┬──────────────────────┘
               ↓
┌─────────────────────────────────────┐
│       Service Layer                 │
│  - Business logic                   │
│  - Cache management                 │
│  - Data transformation              │
└──────────────┬──────────────────────┘
               ↓
┌─────────────────────────────────────┐
│       Data Layer                    │
│  - Elasticsearch (search)           │
│  - Redis (cache)                    │
│  - Auth Service (token verify)      │
└─────────────────────────────────────┘
```

### Зависимости между сервисами

```
Movies API ──→ Auth Service (JWT verification)
           ──→ Elasticsearch (data)
           ──→ Redis (cache)
           ──→ Jaeger (tracing)
``

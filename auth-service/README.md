# Auth Service

Сервис аутентификации для онлайн-кинотеатра. Простой микросервис на FastAPI с JWT токенами, ролями и историей входов.

## Что умеет

### Аутентификация
- Регистрация новых пользователей
- Вход с выдачей JWT токенов
- **OAuth 2.0 вход через Google** ⭐ NEW
- Обновление токенов через refresh token
- Выход из текущей сессии
- Выход сразу из всех сессий
- **Проверка токенов для других сервисов** ⭐ NEW

### Пользователи
- Просмотр своего профиля
- История входов с пагинацией (партицированная по типу устройства)
- Смена пароля
- **Привязка/отвязка социальных аккаунтов** ⭐ NEW

### Роли и права
- Создание, редактирование, удаление ролей
- Назначение ролей пользователям
- Проверка прав доступа
- Superuser может всё

### Безопасность
- Пароли хешируются через bcrypt
- JWT токены с коротким временем жизни (15 минут)
- Refresh токены живут 30 дней
- Blacklist для отозванных токенов
- При logout_all инвалидируются все токены пользователя
- **Rate Limiting для защиты от брутфорса** ⭐ NEW

### Мониторинг и отладка
- **Distributed Tracing с Jaeger** ⭐ NEW
- **x-request-id для корреляции логов** ⭐ NEW
- **Graceful Degradation при отказе зависимостей** ⭐ NEW

## Технологии

**Backend:**
- FastAPI 0.104.1
- Python 3.11+
- Uvicorn (ASGI server)

**База данных:**
- PostgreSQL 15 (asyncpg драйвер)
- SQLAlchemy 2.0 (async ORM)
- Alembic (миграции)

**Кэш:**
- Redis 7 для токенов и кэширования

**Безопасность:**
- PyJWT для токенов
- passlib + bcrypt для паролей
- slowapi для rate limiting

**OAuth:**
- authlib для OAuth 2.0 интеграции

**Tracing:**
- OpenTelemetry + Jaeger для distributed tracing

**Тесты:**
- pytest + pytest-asyncio
- httpx для HTTP тестов

## Структура проекта

```
auth-service/
├── src/
│   ├── main.py              # Точка входа
│   ├── api/                 # HTTP endpoints
│   │   ├── dependencies.py  # Зависимости FastAPI
│   │   └── v1/
│   │       ├── auth.py      # Аутентификация
│   │       ├── users.py     # Пользователи
│   │       └── roles.py     # Роли
│   ├── core/
│   │   ├── config.py        # Настройки
│   │   ├── security.py      # JWT + bcrypt
│   │   └── exceptions.py    # Исключения
│   ├── db/
│   │   ├── postgres.py      # PostgreSQL
│   │   └── redis_db.py      # Redis
│   ├── models/
│   │   ├── entity.py        # SQLAlchemy модели
│   │   └── schemas.py       # Pydantic схемы
│   ├── services/            # Бизнес-логика
│   │   ├── auth.py
│   │   ├── user.py
│   │   └── role.py
│   ├── cli/
│   │   └── commands.py      # CLI команды
│   └── migrations/          # Alembic
├── tests/                   # Тесты (78 штук)
├── docker-compose.yml
├── Dockerfile
└── requirements.txt
```

## Быстрый старт

### Клонирование и настройка

```bash
git clone <repository_url>
cd auth-service

# Скопировать конфиг
cp .env.example .env

# Отредактировать .env (поменять пароли и ключи)
nano .env
```

### Запуск через Docker

```bash
# Запустить всё (PostgreSQL, Redis, Auth Service)
docker-compose up -d

# Посмотреть логи
docker-compose logs -f auth-service

# База данных создается только через Alembic миграции
docker-compose exec auth-service alembic upgrade head

# Создать суперпользователя
docker-compose exec auth-service python -m src.cli.commands create-superuser
```

### Проверка

```bash
# Health check
curl http://localhost:8000/health

# Документация
open http://localhost:8000/docs
```

## Конфигурация

Основные параметры в `.env`:

```env
# Приложение
DEBUG=False
SECRET_KEY=your-secret-key-here
JWT_SECRET_KEY=another-secret-key

# PostgreSQL
POSTGRES_HOST=postgres
POSTGRES_PORT=5432
POSTGRES_DB=auth_db
POSTGRES_USER=auth_user
POSTGRES_PASSWORD=change-this-password

# Redis
REDIS_HOST=redis
REDIS_PORT=6379

# JWT
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=30

# CORS
CORS_ORIGINS=["http://localhost:3000"]
```

Важно поменять `SECRET_KEY` и `JWT_SECRET_KEY` на случайные значения:

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

## API Endpoints

### Authentication
- `POST /api/v1/auth/signup` - регистрация (лимит: 3 req/min per IP)
- `POST /api/v1/auth/login` - вход (лимит: 5 req/min per IP)
- `POST /api/v1/auth/refresh` - обновить токен (лимит: 10 req/min per user)
- `POST /api/v1/auth/logout` - выход
- `POST /api/v1/auth/logout-all` - выход из всех сессий
- `GET /api/v1/auth/verify` - проверка токена для других сервисов ⭐ NEW

### OAuth 2.0 Google ⭐ NEW
- `GET /api/v1/auth/oauth/google/login` - начать OAuth flow
- `GET /api/v1/auth/oauth/google/callback` - callback от Google
- `POST /api/v1/auth/oauth/google/link` - привязать Google к аккаунту
- `DELETE /api/v1/auth/oauth/google/unlink` - отвязать Google
- `GET /api/v1/auth/oauth/google/accounts` - список привязанных аккаунтов

### Users
- `GET /api/v1/users/me` - мой профиль
- `GET /api/v1/users/me/login-history` - история входов
- `PUT /api/v1/users/me/password` - сменить пароль

### Roles (требуют admin или superuser)
- `POST /api/v1/roles` - создать роль
- `GET /api/v1/roles` - список ролей
- `GET /api/v1/roles/{id}` - инфо о роли
- `PUT /api/v1/roles/{id}` - обновить роль
- `DELETE /api/v1/roles/{id}` - удалить роль
- `POST /api/v1/roles/{role_id}/users/{user_id}` - назначить роль
- `DELETE /api/v1/roles/{role_id}/users/{user_id}` - отобрать роль
- `GET /api/v1/roles/check?role=subscriber` - проверить права

### System
- `GET /health` - статус сервиса
- `GET /` - информация о сервисе

Полная документация: http://localhost:8000/docs

## Примеры использования

### Регистрация

```bash
curl -X POST http://localhost:8000/api/v1/auth/signup \
  -H "Content-Type: application/json" \
  -d '{
    "login": "john_doe",
    "password": "SecurePass123!",
    "first_name": "John",
    "last_name": "Doe"
  }'
```

### Вход

```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "login": "john_doe",
    "password": "SecurePass123!"
  }'
```

Ответ:
```json
{
  "access_token": "eyJhbGci...",
  "refresh_token": "eyJhbGci...",
  "token_type": "bearer"
}
```

### Использование токена

```bash
# Сохранить токен
export TOKEN="your_access_token"

# Запросы с авторизацией
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8000/api/v1/users/me
```

### Обновление токена

```bash
curl -X POST http://localhost:8000/api/v1/auth/refresh \
  -H "Content-Type: application/json" \
  -d '{"refresh_token": "your_refresh_token"}'
```

### История входов

```bash
curl -H "Authorization: Bearer $TOKEN" \
  "http://localhost:8000/api/v1/users/me/login-history?page=1&size=20"
```

## CLI Команды

### Создать суперпользователя

```bash
python -m src.cli.commands create-superuser
```

Спросит логин, пароль, имя и фамилию.

### Создать роль

```bash
python -m src.cli.commands create-role subscriber "Базовая подписка"
python -m src.cli.commands create-role admin
```

### Назначить роль

```bash
python -m src.cli.commands assign-role john_doe subscriber
```

### Списки

```bash
# Все пользователи
python -m src.cli.commands list-users

# С ролями
python -m src.cli.commands list-users --with-roles

# Все роли
python -m src.cli.commands list-roles
```

Через Docker:

```bash
docker-compose exec auth-service python -m src.cli.commands create-superuser
```

## Тестирование

Установить зависимости:

```bash
pip install fakeredis aiosqlite
```

Запустить тесты:

```bash
# Все тесты (78 штук)
pytest tests/

# С подробным выводом
pytest tests/ -v

# С покрытием
pytest tests/ --cov=src --cov-report=html

# Конкретный файл
pytest tests/test_auth.py

# Конкретный тест
pytest tests/test_auth.py::TestLogin::test_login_success
```

Структура тестов:
- `test_auth.py` - 23 теста (signup, login, refresh, logout)
- `test_users.py` - 20 тестов (профиль, история, пароль)
- `test_roles.py` - 35 тестов (CRUD, назначение, проверка прав)

## База данных

### Таблицы

**users** - пользователи
- id (UUID)
- login (unique)
- password (bcrypt hash)
- first_name, last_name
- is_active, is_superuser
- created_at, updated_at

**roles** - роли
- id (UUID)
- name (unique)
- description
- created_at, updated_at

**user_roles** - связь many-to-many
- user_id → users
- role_id → roles
- assigned_at

**login_history** - история входов
- user_id → users
- user_agent, ip_address
- fingerprint
- login_at, success

### Миграции

```bash
# Применить все миграции
alembic upgrade head

# Откатить на одну назад
alembic downgrade -1

# Посмотреть текущую версию
alembic current

# История миграций
alembic history
```

## Redis

Что хранится:

```
# Refresh токены (TTL: 30 дней)
refresh:{user_id}:{jti} = refresh_token

# Blacklist access токенов (TTL: до конца жизни токена)
blacklist:{jti} = user_id

# Версия токенов для logout_all (без TTL)
token_version:{user_id} = version

# Кэш ролей (TTL: 5 минут)
user_roles:{user_id} = [role1, role2, ...]

# Кэш данных пользователя (TTL: 5 минут)
user:{user_id} = {user_data}
```

## Deployment

### Production настройки

В `.env` поменять:

```env
DEBUG=False
SECRET_KEY=сгенерировать-длинный-случайный-ключ
JWT_SECRET_KEY=другой-длинный-ключ
CORS_ORIGINS=["https://your-domain.com"]
LOG_LEVEL=WARNING
```

### С nginx

```nginx
server {
    listen 80;
    server_name api.your-domain.com;

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

### Бэкапы PostgreSQL

```bash
# Ручной бэкап
docker-compose exec postgres pg_dump -U auth_user auth_db > backup.sql

# Автоматический (добавить в crontab)
0 2 * * * docker-compose exec -T postgres pg_dump -U auth_user auth_db | gzip > /backups/auth_$(date +\%Y\%m\%d).sql.gz
```

## Troubleshooting

### PostgreSQL не подключается

```bash
# Проверить статус
docker-compose ps postgres

# Посмотреть логи
docker-compose logs postgres

# Перезапустить
docker-compose restart postgres
```

### Redis не отвечает

```bash
# Проверить
docker-compose exec redis redis-cli ping

# Перезапустить
docker-compose restart redis
```

### Миграции не применяются

```bash
# Посмотреть текущую версию
docker-compose exec auth-service alembic current

# Применить вручную
docker-compose exec auth-service alembic upgrade head

# Откатить и применить заново
docker-compose exec auth-service alembic downgrade -1
docker-compose exec auth-service alembic upgrade head
```

### JWT токен невалиден

Возможные причины:
- Истёк срок (access token живёт 15 минут)
- Токен в blacklist (после logout)
- Версия не совпадает (после logout_all)
- Неправильный SECRET_KEY в .env

Решение - используй refresh token для получения нового access token.

### CORS ошибки

Добавь свой домен в `.env`:

```env
CORS_ORIGINS=["http://localhost:3000","https://your-domain.com"]
```

### Медленные запросы

Проверь:
- Индексы в БД (должны быть на login, user_id, role_id)
- Connection pool (можно увеличить в `db/postgres.py`)
- Redis работает (должен кэшировать роли)

## Мониторинг

### Health Check

```bash
curl http://localhost:8000/health
```

Ответ покажет статус PostgreSQL и Redis:

```json
{
  "status": "healthy",
  "timestamp": "2024-01-01T12:00:00Z",
  "version": "1.0.0",
  "dependencies": {
    "postgres": "connected",
    "redis": "connected"
  }
}
```

### Логи

```bash
# Все логи
docker-compose logs -f auth-service

# Последние 100 строк
docker-compose logs --tail=100 auth-service

# С временными метками
docker-compose logs -t auth-service
```

## OAuth 2.0 Google Integration

### Настройка Google Cloud Console

1. **Создать проект:**
   - Перейти на https://console.cloud.google.com/
   - Создать новый проект или выбрать существующий

2. **Включить Google+ API:**
   - APIs & Services → Library
   - Найти "Google+ API" или "Google Identity"
   - Нажать "Enable"

3. **Создать OAuth 2.0 credentials:**
   - APIs & Services → Credentials
   - Create Credentials → OAuth 2.0 Client ID
   - Application type: Web application
   - Authorized redirect URIs: `http://localhost:8000/api/v1/auth/oauth/google/callback`
   - Скопировать CLIENT_ID и CLIENT_SECRET

4. **Обновить .env:**
```env
GOOGLE_CLIENT_ID=your_client_id_here
GOOGLE_CLIENT_SECRET=your_client_secret_here
GOOGLE_REDIRECT_URI=http://localhost:8000/api/v1/auth/oauth/google/callback
```

### Использование OAuth

**Вход через Google:**

```bash
# 1. Получить authorization URL
curl http://localhost:8000/api/v1/auth/oauth/google/login

# Response:
{
  "authorization_url": "https://accounts.google.com/o/oauth2/v2/auth?...",
  "state": "abc123..."
}

# 2. Открыть authorization_url в браузере
# 3. Войти в Google и разрешить доступ
# 4. Google перенаправит на callback
# 5. Получить JWT токены
```

**Привязка Google к существующему аккаунту:**

```bash
# Требует аутентификации
curl -X POST http://localhost:8000/api/v1/auth/oauth/google/link \
  -H "Authorization: Bearer <access_token>" \
  -d "code=...&state=..."
```

**Список привязанных аккаунтов:**

```bash
curl http://localhost:8000/api/v1/auth/oauth/google/accounts \
  -H "Authorization: Bearer <access_token>"
```

**Отвязка Google:**

```bash
curl -X DELETE http://localhost:8000/api/v1/auth/oauth/google/unlink \
  -H "Authorization: Bearer <access_token>"
```

## Rate Limiting

### Лимиты по умолчанию

| Endpoint | Лимит | Ключ |
|----------|-------|------|
| POST /auth/signup | 3 req/min | IP адрес |
| POST /auth/login | 5 req/min | IP адрес |
| POST /auth/refresh | 10 req/min | User ID |
| GET /auth/verify | 100 req/min | IP адрес |
| Остальные | 100 req/min | User ID или IP |

### Настройка лимитов

В `.env`:

```env
RATE_LIMIT_ENABLED=True
RATE_LIMIT_LOGIN_PER_MINUTE=5
RATE_LIMIT_SIGNUP_PER_MINUTE=3
RATE_LIMIT_REFRESH_PER_MINUTE=10
RATE_LIMIT_DEFAULT_PER_MINUTE=100
```

### Response при превышении

```http
HTTP/1.1 429 Too Many Requests
Retry-After: 45
X-RateLimit-Limit: 5
X-RateLimit-Remaining: 0
X-RateLimit-Reset: 1701950460

{
  "error": "Rate limit exceeded",
  "detail": "5 per 1 minute"
}
```

### Отключение Rate Limiting

```env
RATE_LIMIT_ENABLED=False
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
SERVICE_NAME=auth-service
```

### Использование

**Просмотр traces:**

1. Открыть http://localhost:16686
2. Выбрать Service: `auth-service`
3. Нажать "Find Traces"
4. Кликнуть на trace для просмотра деталей

**x-request-id:**

Каждый запрос получает уникальный `x-request-id`:

```bash
curl http://localhost:8000/api/v1/users/me \
  -H "Authorization: Bearer <token>" \
  -H "x-request-id: my-custom-id" \
  -v
```

Response будет содержать тот же `x-request-id`:

```
< x-request-id: my-custom-id
```

**Поиск по request-id:**

В Jaeger UI можно искать traces по тегу `request.id`.

**Корреляция логов:**

Все логи содержат `request_id`:

```
2025-12-07 10:00:00 - INFO - Incoming request: GET /api/v1/users/me - request_id: my-custom-id
```

Поиск всех логов для запроса:

```bash
docker-compose logs auth-service | grep "my-custom-id"
```

### Отключение Tracing

```env
JAEGER_ENABLED=False
```

## Graceful Degradation

Сервис продолжает работать при отказе зависимостей:

### Redis недоступен

**Поведение:**
- Rate limiting переключается на in-memory storage
- Кэш ролей отключается (запросы идут в БД)
- Blacklist токенов не работает (все токены валидны до истечения)
- Refresh токены не сохраняются

**Логи:**
```
WARNING - Redis connection failed, using in-memory fallback
WARNING - Rate limiting degraded to local mode
```

### PostgreSQL недоступен

**Поведение:**
- Health check возвращает `unhealthy`
- Все endpoints возвращают 503 Service Unavailable
- Сервис пытается переподключиться автоматически

**Логи:**
```
ERROR - PostgreSQL connection failed
ERROR - Database unavailable, service degraded
```

### Jaeger недоступен

**Поведение:**
- Tracing отключается автоматически
- Сервис продолжает работать нормально
- Spans не отправляются

**Логи:**
```
WARNING - Jaeger connection failed, tracing disabled
```

## Партицирование БД

### Таблица login_history

Таблица `login_history` партицирована по `user_device_type` для улучшения производительности.

**Партиции:**
- `login_history_mobile` - мобильные устройства (Android, iPhone)
- `login_history_tablet` - планшеты (iPad, Android tablets)
- `login_history_desktop` - настольные компьютеры (Windows, macOS, Linux)
- `login_history_web` - веб-браузеры
- `login_history_smart` - Smart TV и подобные устройства
- `login_history_other` - неизвестные устройства (DEFAULT)

**Преимущества:**
- Запросы с фильтром по `user_device_type` сканируют только нужную партицию
- Улучшение производительности в 3-4 раза
- Легкое архивирование данных по типу устройства

**Пример запроса:**

```sql
-- Сканирует только партицию login_history_mobile
SELECT * FROM login_history 
WHERE user_device_type = 'mobile' 
  AND login_at > CURRENT_DATE - INTERVAL '7 days';
```

**Проверка партиций:**

```sql
SELECT 
    tablename, 
    schemaname 
FROM pg_tables 
WHERE tablename LIKE 'login_history%';
```

**Статистика по устройствам:**

```sql
SELECT 
    user_device_type,
    COUNT(*) as login_count,
    COUNT(DISTINCT user_id) as unique_users
FROM login_history
WHERE login_at > CURRENT_DATE - INTERVAL '30 days'
GROUP BY user_device_type;
```

## Интеграция с другими сервисами

### Проверка токенов

Другие сервисы могут проверять JWT токены через endpoint `/auth/verify`:

**Запрос:**

```bash
curl http://localhost:8000/api/v1/auth/verify \
  -H "Authorization: Bearer <access_token>"
```

**Response (200 OK):**

```json
{
  "valid": true,
  "user_id": "123e4567-e89b-12d3-a456-426614174000",
  "login": "john_doe",
  "roles": ["subscriber", "premium"],
  "is_superuser": false
}
```

**Response (401 Unauthorized):**

```json
{
  "detail": "Invalid or expired token"
}
```

### Кэширование проверок

Рекомендуется кэшировать результаты проверки токенов в Redis на стороне клиента:

```python
# Псевдокод
cache_key = f"auth:token:{sha256(token)}"
user_info = redis.get(cache_key)

if not user_info:
    user_info = await auth_service.verify_token(token)
    redis.setex(cache_key, 300, user_info)  # TTL: 5 минут
```

### x-request-id propagation

При вызове Auth-сервиса передавайте `x-request-id` для сквозной трассировки:

```python
headers = {
    "Authorization": f"Bearer {token}",
    "x-request-id": request_id
}
response = await httpx.get(
    "http://auth-service:8000/api/v1/auth/verify",
    headers=headers
)
```

## Разработка

### Локальный запуск (без Docker)

```bash
# Установить зависимости
pip install -r requirements.txt

# Запустить PostgreSQL и Redis отдельно
# или через docker-compose up postgres redis

# Применить миграции
alembic upgrade head

# Запустить сервер
python -m src.main

# Или через uvicorn
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

### Новые миграции

```bash
# Создать миграцию
alembic revision -m "description"

# Применить
alembic upgrade head

# Откатить
alembic downgrade -1
```

### Просмотр Jaeger traces во время разработки

```bash
# Запустить только Jaeger
docker-compose up -d jaeger

# Открыть UI
open http://localhost:16686
```

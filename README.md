# Помощник инженера

Учебный стенд: интерфейс на Angular, агент на FastAPI (GigaChat), поиск по регламентам в Qdrant.

## Требования

- Windows 10/11 (PowerShell)
- Docker Desktop (запущен, статус Running)
- Python 3.11+
- Node.js 20 или 22

Проверка:

```powershell
docker version
python --version
node -v
```

## 1. Ключ GigaChat

1. Возьмите **Authorization key** в кабинете GigaChat: https://developers.sber.ru/studio
2. В корне проекта скопируйте пример настроек:

```powershell
copy .env.example .env
```

3. Откройте `.env` и вставьте ключ в `GIGACHAT_CREDENTIALS=` (без кавычек).
4. В том же `.env` раскомментируйте строку адреса базы:

```
QDRANT_URL=http://localhost:6333
```

Файл `.env` в git не попадает. Без ключа страница откроется, но «Отправить» вернёт ошибку «ключ не задан».

## 2. Qdrant

В корне проекта:

```powershell
docker compose up -d qdrant
```

Проверка:

```powershell
docker ps
```

Должен быть контейнер `qdrant` со статусом `Up` и портом `6333:6333`. Панель: http://localhost:6333/dashboard

Если Qdrant уже был запущен ранее (контейнер с именем `qdrant` есть в `docker ps -a`), достаточно:

```powershell
docker start qdrant
```

Если при создании нового контейнера возникает ошибка `ports are not available ... forbidden` - порт 6333 зарезервирован Windows. Освободите его (от администратора):

```powershell
net stop winnat
net start winnat
```

или смените маппинг в `docker-compose.yml` на `16333:6333` и пропишите в `.env`:

```
QDRANT_URL=http://localhost:16333
```

## 3. Backend

Новый терминал, из папки `backend`:

```powershell
cd backend
python -m venv .venv
Set-ExecutionPolicy -Scope Process Bypass
& .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Дождитесь `Application startup complete`. Первый старт скачивает модель эмбеддингов - несколько минут, нужен интернет.

Проверка:

```powershell
curl http://127.0.0.1:8000/api/health
```

Ожидаем `"ok": true` и `"ready": true`. Если `"ready": false` - ключ GigaChat не подхватился: проверьте `.env` и перезапустите uvicorn.

После правок `.env` backend нужно перезапустить: `Ctrl+C`, затем снова `uvicorn ...`.

## MCP-сервер инструментов

Отдельный терминал, из папки `backend` с активированным `venv`:

```powershell
cd backend
& .\.venv\Scripts\Activate.ps1
python -m mcp_server.server
```

Ожидаем:

```StreamableHTTP session manager started
Uvicorn running on http://127.0.0.1:8001
```

Не закрывайте этот терминал, MCP-сервер должен работать постоянно.

## 4. Frontend

Ещё один терминал, из папки `frontend`:

```powershell
cd frontend
npm install
npm start
```

Откройте адрес из терминала - обычно http://localhost:4200

Запросы к `/api` уходят на backend (`127.0.0.1:8000`) через `proxy.conf.json` - отдельно прописывать адрес API не нужно.

## 5. Проверка

На странице есть поле обращения и кнопка «Отправить». После ответа агента заявку можно подтвердить. Подтверждение дневной лимит не тратит.

Лимит новых запусков за календарный день задаётся в `.env` как `DAILY_RUN_LIMIT` (по умолчанию 200). Счётчик лежит в `backend/outbox/daily_quota.json`. Готовые пакеты заявок пишутся в `backend/outbox/` (папку можно очистить, кроме `.gitkeep`).

## 6. Проверка MCP-контура
Чтобы убедиться, что инструменты учёта и записи действительно работают в отдельном контуре:

Остановите MCP-сервер (Ctrl+C в его терминале).

Отправьте на странице запрос с кодом оборудования (например, «НМ-205»).

Запрос должен вернуть ошибку Client failed to connect: All connection attempts failed.

Запустите MCP-сервер обратно: python -m mcp_server.server.

Убедитесь, что всё снова работает.

Это подтверждает, что агент зависит от MCP-сервера как от самостоятельного сервиса, а не от локальных функций в процессе FastAPI.

## 7. Остановка

- backend и frontend - `Ctrl+C` в их терминалах;
- Qdrant - `docker compose stop qdrant`.
- MCP-сервер - `Ctrl+C` в его терминале;

## Если не запускается

**`docker` не находится или daemon не запущен.** Откройте Docker Desktop и дождитесь Running.

**Backend висит на `Waiting for application startup`.** Проверьте `.env`: `QDRANT_URL=http://localhost:6333` должна быть раскомментирована. Проверьте, что Qdrant отвечает: `curl http://localhost:6333`.

**`uvicorn` не распознан.** Активация venv не выполнена или слетела. Выполните `& .\.venv\Scripts\Activate.ps1` (при необходимости сначала `Set-ExecutionPolicy -Scope Process Bypass`) либо запускайте напрямую: `.\.venv\Scripts\uvicorn.exe app.main:app --reload --host 127.0.0.1 --port 8000`.

**Страница есть, «Отправить» пишет, что ключ не задан.** В `.env` пустой `GIGACHAT_CREDENTIALS`. Перезапустите uvicorn.

**Backend не видит Qdrant.** Контейнер должен быть `Up`, а в `.env` - `QDRANT_URL=http://localhost:6333`. Адрес `http://qdrant:6333` работает только внутри Docker.

**Порт занят.** 8000 - API, 4200 - frontend, 6333 - Qdrant. Закройте прошлые процессы или смените порт.

**Первый запуск обрывается на скачивании модели.** Нужен доступ к Hugging Face. Повторите ту же команду - уже скачанное не качается заново.

**`npm install` не ставит пакеты.** Проверьте `node -v` (20 или 22) и доступ к registry.npmjs.org.
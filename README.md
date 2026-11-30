# Telegram-бот заявок о поломках ТС

Python 3.11+, aiogram 3, OpenAI API, Supabase PostgreSQL + Storage, Redis для сохранения состояний диалога. Бот регистрирует водителя, анализирует свободный текст, последовательно собирает недостающие сведения, принимает 1–5 фото, показывает сводку и отправляет подтверждённую заявку в группу диспетчеров. Диспетчеры с разрешёнными Telegram ID меняют статус; водитель получает уведомление.

## 1. Что реализовано

- Регистрация: имя, контакт Telegram (с проверкой владельца контакта) или номер, госномер.
- Разбор сообщения OpenAI в JSON: категория, срочность, место, груз; при ошибке API — безопасный сценарий уточнения.
- Один вопрос за раз; уточнения срочности/груза кнопками.
- Фото от 1 до 5, загрузка в Supabase Storage; метаданные в PostgreSQL.
- Подтверждение/исправление; запись заявки с уникальным Telegram update ID.
- Карточка в группе, кнопки статусов, уведомление водителя.
- Ротация `logs/app.log`, `logs/errors.log`, `logs/requests.log`; Redis FSM; повторные попытки сетевых операций.

## 2. Что установить

Для простого запуска: Python 3.11+, Git. Для Docker-запуска: Docker Desktop. Создайте аккаунты Telegram, Supabase и OpenAI. Бесплатные тарифы внешних сервисов могут иметь ограничения.

## 3. Создать Telegram-бота

1. Откройте Telegram и найдите **@BotFather**.
2. Нажмите Start, отправьте `/newbot`.
3. Введите отображаемое имя, затем username, заканчивающийся на `bot`.
4. BotFather выдаст токен. Скопируйте его в `.env` в `BOT_TOKEN=`. Никому не отправляйте токен.

## 4. Создать группу диспетчеров и узнать ID

1. В Telegram создайте группу, например «Диспетчерская — поломки».
2. Добавьте созданного бота в группу и выдайте право отправлять сообщения.
3. Добавьте диспетчеров, узнайте их Telegram user ID (например, через надёжного бота-информатора ID или собственный getUpdates после тестового сообщения).
4. Чтобы получить chat ID группы, временно отправьте сообщение в группу, затем откройте в браузере `https://api.telegram.org/bot<ВАШ_ТОКЕН>/getUpdates` и найдите `message.chat.id` (обычно отрицательное число). Не публикуйте URL с токеном. После получения удалите сообщение.
5. В `.env`: `DISPATCHER_CHAT_ID=-100...`, `DISPATCHER_IDS=111111111,222222222` (числовые user ID через запятую).

## 5. Создать Supabase

1. Откройте https://supabase.com/ и войдите/зарегистрируйтесь.
2. Нажмите **New project**, выберите организацию, имя проекта и регион.
3. Задайте сильный пароль базы данных и сохраните его в менеджере паролей. Дождитесь создания проекта.
4. В левом меню откройте **SQL Editor → New query**.
5. Откройте `migrations/001_initial_schema.sql`, скопируйте весь текст в редактор и нажмите **Run**.
6. Для создания закрытого Storage bucket выполните `migrations/002_storage_bucket.sql` через SQL Editor. Альтернатива: **Storage → New bucket**, имя `breakdown-photos`, выключите Public bucket.
7. Откройте **Project Settings → API**. Скопируйте Project URL в `SUPABASE_URL`, а `service_role` secret key в `SUPABASE_SERVICE_ROLE_KEY`. Этот ключ обладает широкими правами: храните только на сервере, никогда не публикуйте и не помещайте в клиентское приложение.

## 6. Настроить OpenAI

1. Откройте https://platform.openai.com/api-keys.
2. Создайте собственный API key и скопируйте его сразу (полный ключ повторно может не показываться).
3. Добавьте способ оплаты/лимит расходов при необходимости.
4. Вставьте ключ в `OPENAI_API_KEY`. В проекте по умолчанию используется `gpt-4o-mini`; при отсутствии доступа задайте поддерживаемую вашей учётной записью модель в `OPENAI_MODEL`.
5. Ключ из приложенного тестового задания не используйте; отзовите его.

## 7. Настроить `.env`

В корне проекта скопируйте `.env.example` в файл `.env` (Windows: `copy .env.example .env`; macOS/Linux: `cp .env.example .env`). Откройте `.env` обычным текстовым редактором и заполните:

| Переменная | Что вставить / где взять |
|---|---|
| `BOT_TOKEN` | Токен, выданный @BotFather |
| `DISPATCHER_CHAT_ID` | Числовой ID группы из getUpdates |
| `DISPATCHER_IDS` | Telegram user ID диспетчеров через запятую |
| `SUPABASE_URL` | Project URL: Supabase → Project Settings → API |
| `SUPABASE_SERVICE_ROLE_KEY` | service_role secret из того же раздела |
| `SUPABASE_BUCKET` | Имя bucket, по умолчанию `breakdown-photos` |
| `OPENAI_API_KEY` | Ваш новый ключ OpenAI |
| `OPENAI_MODEL` | Доступная модель, по умолчанию `gpt-4o-mini` |
| `REDIS_URL` | Для этого Docker-развёртывания: `redis://127.0.0.1:6379/0` |
| `TELEGRAM_PROXY` | SOCKS5-прокси на сервере, например `socks5://127.0.0.1:10808` |
| `LOG_LEVEL` | `INFO` или `DEBUG` |
| `MAX_PHOTOS` | Максимум фото, 1–5; обычно 5 |
| `MIN_PHOTOS` | Минимум фото, обычно 1 |

Вымышленный пример (нерабочие значения):

```dotenv
BOT_TOKEN=123456789:FAKE_EXAMPLE_TOKEN
DISPATCHER_CHAT_ID=-1001234567890
DISPATCHER_IDS=111111111,222222222
SUPABASE_URL=https://example-project.supabase.co
SUPABASE_SERVICE_ROLE_KEY=example_service_role_secret
SUPABASE_BUCKET=breakdown-photos
OPENAI_API_KEY=sk-example-not-a-real-key
OPENAI_MODEL=gpt-4o-mini
REDIS_URL=redis://127.0.0.1:6379/0
TELEGRAM_PROXY=socks5://127.0.0.1:10808
LOG_LEVEL=INFO
MAX_PHOTOS=5
MIN_PHOTOS=1
```

## 8. Запуск через Docker (проще)

1. На Linux-сервере установите Docker Engine и Docker Compose.
2. Если Telegram API недоступен напрямую, сначала запустите SOCKS5-прокси на хосте и проверьте его командой `curl --proxy socks5h://127.0.0.1:10808 https://api.telegram.org/`.
3. Создайте и заполните `.env` по инструкции выше.
4. В текущем `docker-compose.yml` сервис bot использует `network_mode: host`, поэтому `127.0.0.1:10808` внутри бота — это loopback самого сервера. Redis опубликован только на `127.0.0.1:6379` и не доступен из публичной сети. Этот режим рассчитан на Linux-хост; Docker Desktop/macOS/Windows требуют отдельной сетевой настройки.
5. Выполните `docker compose up --build -d`.
6. Проверьте запуск: `docker compose logs --tail=100 bot`. В логах должны появиться `Redis connection established`, `Connected to Telegram as @...` и `Starting Telegram polling`.
7. Остановить: `docker compose down`. Перезапустить: `docker compose restart bot`. После изменения кода: `docker compose up --build -d --force-recreate`.


### Обновление существующего сервера до версии с SOCKS5

1. Сохраните текущий `.env` отдельно и не заменяйте его архивным `.env.example`.
2. Убедитесь, что SOCKS5-прокси работает на хосте: `curl --proxy socks5h://127.0.0.1:10808 --connect-timeout 5 --max-time 15 https://api.telegram.org/`.
3. Замените файлы проекта содержимым нового архива, сохранив свой `.env` и при необходимости папку `logs`.
4. Выполните `chmod 600 .env`. В `.env` оставьте свои действующие значения `BOT_TOKEN`, `DISPATCHER_CHAT_ID`, `DISPATCHER_IDS`, `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `OPENAI_API_KEY`; `SUPABASE_URL` должен быть базовым URL проекта без `/rest/v1/`.
5. Пересоберите и пересоздайте контейнеры: `docker compose up -d --build --force-recreate`.
6. Посмотрите логи: `docker compose logs --tail=100 bot`. Если прокси доступен, ожидаются строки об успешном подключении Redis и Telegram.

Важно: новая Compose-конфигурация переводит контейнер бота в host network. Это нужно, чтобы SOCKS5 на `127.0.0.1:10808` был доступен из бота. Redis-порт публикуется только на loopback сервера. Не запускайте одновременно другой Redis, уже занимающий порт `127.0.0.1:6379`.

## 9. Локальный запуск без Docker

1. Установите Redis и запустите его на `localhost:6379`.
2. Создайте виртуальное окружение: `python -m venv .venv`.
3. Активируйте: Windows PowerShell `.venv\Scripts\Activate.ps1`; macOS/Linux `source .venv/bin/activate`.
4. Установите зависимости: `pip install -r requirements.txt`.
5. В `.env` задайте `REDIS_URL=redis://localhost:6379/0`.
6. Запустите `python main.py`.

## 10. Проверка и логи

Откройте личный чат бота, нажмите Start, пройдите регистрацию, отправьте описание поломки, ответьте на уточнения, приложите фото и нажмите «Готово», затем «Отправить». Проверьте карточку в группе. Нажмите статус аккаунтом, чей ID указан в `DISPATCHER_IDS`, и убедитесь, что водитель получил уведомление. Неавторизованный пользователь не должен менять статус.

Логи: `logs/app.log` — события; `logs/errors.log` — ошибки; `logs/requests.log` — создание и смена статусов. Docker: `docker compose logs -f bot`. Ротация — 5 файлов по 5 МБ. В логи не записываются ключи, токены, телефоны и имена; фиксируются технические Telegram ID и идентификаторы заявок. Проверяйте логи перед передачей третьим лицам.

## 11. Тесты

```bash
python -m pip install -r requirements.txt
pytest -q
```

Тесты используют mock для OpenAI и Supabase и не требуют настоящих ключей. Интеграционные сценарии Telegram/Supabase/Storage/OpenAI требуют действительных учётных данных и отдельного тестового окружения.

## 12. GitHub

Из папки проекта выполните:

```bash
git init
git add .
git status                 # убедитесь, что .env НЕ отображается
git commit -m "Initial Telegram breakdown bot"
git branch -M main
git remote add origin https://github.com/ВАШ_АККАУНТ/telegram-breakdown-bot.git
git push -u origin main
```

Создайте пустой репозиторий на https://github.com/new, не добавляя README/.gitignore (они уже есть). Никогда не выполняйте `git add .env`; если секрет попал в Git, немедленно отзовите его и очистите историю.

## 13. Ограничения текущей версии

Бот сохраняет состояние диалога в Redis, но восстановление уже загруженных фото после перезапуска зависит от того, что Telegram file_id остаётся действительным. Повторное создание заявки защищено уникальным `telegram_update_id` в PostgreSQL. Обратите внимание: при отправке альбома в группу Telegram отправляет медиа отдельно от сообщения с кнопками управления — кнопки находятся в отдельном сообщении под альбомом. Для production рекомендуется настроить мониторинг Redis/Supabase, резервное копирование БД и отдельную очередь повторной доставки карточек диспетчера при недоступности Telegram.

**Срок действия ссылок на фото:** bucket закрытый; в `request_photos.public_url` сохраняется подписанная ссылка на 7 дней. Файлы остаются в закрытом Storage bucket по `storage_path`; для получения новой ссылки приложение/оператор может создать новую signed URL через Supabase Storage.

Сводка фактически выполненных локальных проверок и ограничений среды сборки находится в `CHECK_REPORT.md`.

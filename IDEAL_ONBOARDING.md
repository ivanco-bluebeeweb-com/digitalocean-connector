# DigitalOcean Connector — идеальный первый запуск

Источник: `Docs/session-notes/ONBOARDING_FIRST_LAUNCH_STANDARD.md`.
Целевой пользователь: инди-разработчик, small-team DevOps или
стартап-основатель, использующий DigitalOcean как основного или
вторичного (дешёвого) облачного провайдера для Droplets/App Platform/
Managed Databases.

## 1. Credential type

BYOK, средний риск: один Personal Access Token (Bearer), опционально
+ отдельная пара Spaces Access Key/Secret Key для Object Storage.
Самый простой из всех пяти гиперскейлеров — нет подписи запросов, нет
RSA-ключей, нет token exchange.

## 2. Идеальный флоу

1. **Первое открытие** — `Empty` с прямой ссылкой "DigitalOcean Control
   Panel > API > Tokens > Generate New Token" + явная рекомендация
   ПЕРЕД созданием токена: "выберите Read-only scope для первого
   подключения — этого достаточно, чтобы увидеть все свои ресурсы
   безопасно; Read/Write понадобится только если вы попросите меня
   запустить/остановить Droplet".
2. **Форма** — Personal Access Token (password-type) + опциональная
   секция "Spaces (Object Storage)" с Access Key + Secret Key,
   явно помеченная необязательной (сворачиваемая/collapsed по
   умолчанию, т.к. не у каждого DO-аккаунта используются Spaces).
3. **Диагностика при подключении** — лёгкий read-only вызов
   (`GET /v2/account`) сразу после сохранения токена, чтобы
   подтвердить что он реально работает и показать email/статус
   аккаунта. Частая ошибка на этом шаге — токен вставлен с лишним
   пробелом в начале/конце (баг копирования из Control Panel) —
   конкретная человеческая формулировка, не глухая 401.
4. **После успеха** — сводка "облачного здоровья": количество активных/
   остановленных Droplets, Spaces buckets, Managed Database кластеров,
   Kubernetes кластеров, текущий баланс счёта — сразу actionable, тот
   же принцип что у AWS/Azure/GCP/OCI Connector's Cloud Overview.
5. **Ошибка "Unable to authenticate you"** — конкретное объяснение:
   "токен недействителен, истёк, или скопирован не полностью —
   сгенерируйте новый в Control Panel > API > Tokens" — не глухая 401.
6. **Read-only токен пытается сделать write-действие** (start/stop
   Droplet) — DO вернёт 403 — конкретное объяснение: "у вашего токена
   только права на чтение — создайте новый токен с Read/Write scope
   в Control Panel, если хотите управлять Droplets отсюда", а не
   глухая "Forbidden".

## 3. Что НЕ делать

Не хранить Spaces Access Key/Secret вместе с Personal Access Token в
одном плоском поле — это две разные системы авторизации DigitalOcean
(Bearer token для v2 API, S3-style HMAC для Spaces) и должны быть
явно разделены в форме и в secrets-хранилище, чтобы пользователь
понимал, что это два независимых credential.

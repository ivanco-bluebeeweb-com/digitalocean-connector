# DigitalOcean Connector — Connector Discovery

**Дата discovery:** 2026-08-24
**Vikunja task:** будет создан по образцу #2419/#2149/#2143 в BBW Imperal Apps.
**Статус:** Ярусы 1-3 определены по прецеденту AWS/Azure/GCP/OCI Connector.
Пользователь явно заявил "приступай к разработке всех приложений
Гипермасштабные облака (IaaS/PaaS) категории" — заранее заявленное
решение объёма ("максимум"), освобождает от повторного вопроса в §7.

---

## 1. Целевой сервис и источники

DigitalOcean — единый REST API v2 (`api.digitalocean.com/v2`), гораздо
проще AWS/Azure/GCP/OCI: один хост, одна авторизация, плоская модель
ресурсов (Droplets, Volumes, Spaces/Object Storage через отдельный S3-
совместимый API, Managed Databases, Kubernetes, Load Balancers,
Monitoring alerts, Billing).

Источники (прочитаны 2026-08-24):
- `docs.digitalocean.com/reference/api/api-reference/` — полный REST
  API reference (OpenAPI-based)
- `docs.digitalocean.com/reference/api/digitalocean/` — top-level API
  docs, включая Droplets/Volumes/Databases/Kubernetes/LB
- `docs.digitalocean.com/reference/api/spaces-api/` — Spaces (Object
  Storage) — отдельный S3-совместимый API, отдельная auth (Spaces
  keys, не Personal Access Token)
- `docs.digitalocean.com/reference/api/api-reference/#tag/Billing` —
  Billing/Balance API

## 2. Auth-модель — Personal Access Token (Bearer), НАМНОГО ПРОЩЕ AWS/Azure/GCP/OCI

**Самый простой auth из всех пяти гиперскейлеров.** DigitalOcean
использует один статический Personal Access Token (Bearer scheme),
без подписи запросов, без token exchange, без RSA-ключей:

```
Authorization: Bearer <personal_access_token>
```

Токен создаётся в DigitalOcean Control Panel > API > Tokens, с
выбором Read-only или Read/Write scope прямо при создании — что
критически удобно: пользователь может создать read-only токен для
безопасного первого подключения, а не полагаться на политику IAM
как в AWS/Azure/GCP/OCI.

**Отдельная auth-пара для Spaces (Object Storage)**: Spaces использует
S3-совместимые Access Key + Secret Key (НЕ тот же Personal Access
Token) — при подключении нужно либо запросить оба набора credentials
отдельно, либо явно сделать Spaces optional/secondary в форме
подключения (Ярус 1 — Droplets/Volumes/Databases/K8s/LB на токене;
Spaces — опциональные дополнительные поля).

## 3. Домен покрытия (Ярус 1 — по прецеденту AWS/Azure/GCP/OCI)

| Домен | Ресурс DO | Действия |
|---|---|---|
| Compute | Droplets | list, get, start (power_on), stop (power_off), reboot |
| Object Storage | Spaces (S3-совместимый, отдельный auth) | list buckets, list objects |
| Managed Database | Databases (Postgres/MySQL/Redis/MongoDB clusters) | list, get |
| Kubernetes | DOKS clusters | list, get |
| Networking | Load Balancers | list, get |
| Monitoring | Alert policies | list |
| Billing | Balance / Billing history | get balance, get invoices summary |
| Value-add (Tier 3) | Cloud Overview | Droplets running/stopped count, Volumes count, DB clusters count, current month balance |

Vertex-scale scope note: App Platform (PaaS) и Functions намеренно
**включены** в Ярус 1 в отличие от AWS/Azure/GCP/OCI's serverless
scoping decision, потому что DigitalOcean явно позиционирует App
Platform как core PaaS-предложение (не нишевую фичу) — единственное
разумное решение для категории "IaaS/PaaS".

## 4. Известные подводные камни (изучено по прецеденту AWS/Azure/GCP/OCI)

- **Rate limiting**: 5000 req/hour per token (или per-account),
  возвращает `RateLimit-Remaining`/`RateLimit-Reset` headers —
  учитываем в error handling (429 → явное сообщение "слишком много
  запросов, подождите N секунд", не глухая ошибка).
- **Pagination**: DO API использует `links.pages.next` в теле ответа
  (не `Link` header, как GitHub) — курсорная пагинация через query
  param `page`.
- **Droplet action lifecycle**: power_on/power_off/reboot — асинхронные
  actions (возвращают `action.id`, не мгновенный результат) — тот же
  паттерн, что EC2 StartInstance/StopInstance (мгновенно принимается,
  не мгновенно завершается) — не блокируем интерфейс ожиданием.

## 5. Итог по объёму

Ярус 1 (это приложение, сейчас): Droplets (CRUD read + power actions),
Spaces (list read-only), Managed Databases (read), Kubernetes (read),
Load Balancers (read), Monitoring alerts (read), Billing (read),
Cloud Overview (value-add). Полностью зеркалит структуру AWS/Azure/
GCP/OCI Connector для консистентности между всеми пятью
гиперскейлерами в этой категории.

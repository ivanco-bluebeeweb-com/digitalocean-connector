# DigitalOcean Connector — UI component plan

Источники: `Docs/session-notes/UI_COMPONENT_VOCABULARY.md`, `UI_INTERFACE_STANDARD.md`,
`concepts/panels.md`. Основано на `IDEAL_ONBOARDING.md` и `CONNECTOR_DISCOVERY.md` этого приложения.

## 0. Разница с реализацией сейчас

Приложение ещё не реализовано (Фаза 1 discovery/preparation только что
завершена) — этот план описывает целевой интерфейс, который строится
сразу вместе с кодом Яруса 1, а не добавляется после (по прямому
указанию пользователя).

## 1. Компоненты

| Экран | Примитивы | Почему именно эти |
|---|---|---|
| Sidebar (left) | `ui.Stack`(direction="v", align="stretch") + `ui.Text`(account label) + navigation через `ui.Button`(вариант="secondary") на Droplets/Spaces/Databases/Kubernetes/Load Balancers/Monitoring/Billing + `ui.Divider` + `ui.Form`(connect) + `ui.Button`("App settings") | Без карточек по стандарту (валидатор SDK явно проверяет: `ui.Stack` не принимает full_width/full_height/label — только `align`,`children`,`className`,`direction`,`gap`,`justify`,`sticky`,`wrap`). Один Personal Access Token = одно подключение, самая простая auth-модель из пяти гиперскейлеров — одна текстовая форма, не 5-6 полей как у OCI/Azure. |
| Connect form | `ui.Form`(action="connect_digitalocean") с полями через `ui.Text`(variant="caption", label) + `ui.Input`(param_name, placeholder, input_type="password" для токена) — Spaces Access/Secret Key в отдельном свёрнутом блоке, помеченном "необязательно" | `ui.Input` не принимает `label` (только `param_name`/`placeholder`/`value`/`input_type`/`multiline`) — лейбл всегда отдельный `ui.Text(variant="caption")` над полем, контекстно-специфичный placeholder ("dop_v1_..." для токена). |
| Cloud Overview (center, `center_overlay=True`) | `ui.Stack` с рядом `ui.Text`(stat value + label) карточек-цифр (Droplets running/stopped, Spaces buckets, Managed DB clusters, K8s clusters, текущий баланс) | Первый экран после подключения — сразу actionable сводка "облачного здоровья" (IDEAL_ONBOARDING §2.4), зеркалит AWS/Azure/GCP/OCI Cloud Overview для консистентности между пятью IaaS/PaaS-коннекторами. |
| Droplets | `ui.Select`(region_filter, status_filter: active/off) + `ui.Table`/список через `ui.Stack` строк (name, size_slug, status Badge, region, created_at; кликабельно) | Табличный список ресурсов — тот же паттерн, что EC2/VM/Compute Instance у AWS/Azure/GCP/OCI Connector. |
| Droplet Detail | Back-button + `ui.Stack`(key-value: image, vcpus, memory, disk, IP) + `ui.Button`("Power off"/"Power on"/"Reboot" — за confirm-модалкой) | Деструктивные операции — отдельная кнопка с подтверждением, не auto-execute (PREPARATION §5, стандартный паттерн этой волны коннекторов). |
| Spaces (Object Storage) | Список бакетов (name, region, created_at); детальный экран — список объектов (key, size, last_modified) | Тот же паттерн, что Object Storage buckets у AWS/Azure/GCP/OCI Connector. |
| Managed Databases | Список кластеров (name, engine, version, status Badge, region, num_nodes) | Тот же паттерн, что Autonomous DB у OCI Connector / RDS у AWS. |
| Kubernetes | Список кластеров (name, version, status Badge, region, node_pool summary) — DO-специфичный ресурс, отсутствует у AWS/Azure/GCP/OCI connectors в этом виде (там EKS/AKS/GKE/OKE вне скоупа) | DigitalOcean's managed Kubernetes (DOKS) — read-only список, т.к. управление кластерами вне скоупа v1 (как и GKE/EKS/AKS/OKE у остальных четырёх). |
| Load Balancers | Список (name, status, ip, forwarding_rules count) | Value-add, специфичный для DO (Load Balancers — отдельный top-level ресурс в DO API, не подресурс Droplets). |
| Monitoring | Список алертов (type, threshold, status) | Тот же паттерн, что CloudWatch alarms у AWS / Monitor alerts у Azure/GCP/OCI. |
| Billing | `ui.Stack` с текущим балансом, month_to_date_usage, month_to_date_balance | Value-add сводка счёта — уникальная для DO (проще, чем Cost Explorer/Cost Management у AWS/Azure, но тот же принцип). |
| App settings (center, `center_overlay=True`) | Список подключений с `ui.Button`("Disconnect", variant="danger") на каждую запись | Единственное место, откуда можно отключить аккаунт — не дублируется в sidebar (per Vlad's rule about no duplicated instructions between sidebar and settings/modal). |
| "How do I set this up?" (center, `center_overlay=True`) | Пошаговая `ui.Text`-инструкция с прямой ссылкой на Control Panel > API > Tokens | Не дублируется в sidebar — единственное место с подробной инструкцией по получению токена. |

## 2. Компонентные ограничения, учтённые из практики OCI Connector (deploy-reject)

- `ui.Stack` НЕ принимает `full_width`/`full_height`/`label` — только
  `align`, `children`, `className`, `direction`, `gap`, `justify`,
  `sticky`, `wrap`. Ширина/растяжение сайдбара достигается через
  `align="stretch"` на каждом уровне вложенности, а не через явные
  full_width флаги.
- `ui.Input` НЕ принимает `label` — только `on_submit`, `param_name`,
  `placeholder`, `value`. Лейбл всегда отдельный `ui.Text(variant=
  "caption")`, размещённый строкой выше поля (см. Vlad's правило о
  контекстных лейблах, применённое буквально через раздельные ноды).
- `full_width=True` остаётся валидным ТОЛЬКО на `ui.Button`.

## 3. User flow (высокоуровнево)

1. Empty state → connect form (sidebar) → verify token (`GET /v2/account`) → success → Cloud Overview (center).
2. Cloud Overview → клик на любую метрику → соответствующий список ресурсов (Droplets/Spaces/Databases/K8s/LB).
3. Список ресурсов → клик на строку → Detail screen → (опционально) деструктивное действие за confirm-модалкой.
4. Sidebar → "App settings" (последняя кнопка, всегда внизу) → список подключений → Disconnect.
5. Sidebar → "Как подключить?" (одна ссылка/кнопка) → center overlay модалка с инструкцией — не дублируется нигде ещё.

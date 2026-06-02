# Yandex.Direct MCP

![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![MCP](https://img.shields.io/badge/MCP-server-purple)

**MCP-сервер для Yandex.Direct API v5 (+ Wordstat).** 48 инструментов для управления контекстной рекламой прямо из Claude, Cursor и любого клиента с поддержкой [Model Context Protocol](https://modelcontextprotocol.io).

Создавай и правь кампании, группы, объявления, ключевые слова, ставки, расширения и минус-слова, собирай отчёты и частотность Wordstat — на естественном языке, без ручного клика по интерфейсу Директа.

---

## Возможности

- **Кампании, группы, объявления** — полный CRUD + статусы (запуск/пауза/архив/модерация)
- **Ключевые слова и ставки** — добавление пачками, обновление, ставки, автотаргетинг
- **Минус-слова** — наборы минус-фраз на уровне кампаний
- **Расширения** — быстрые ссылки (sitelinks) и уточнения (callouts)
- **Отчёты** — статистика кампаний, отчёт по поисковым запросам, произвольные отчёты
- **Wordstat** — частотность ключевых фраз (через API v4)
- **Справочники** — регионы и словари Директа
- **Несколько аккаунтов** — переключение между аккаунтами в рантайме
- **Песочница и боевой режим** — один флаг переключает окружение

Полная справка по API и форматам — в [`docs/yandex-direct-api.md`](docs/yandex-direct-api.md).

---

## Требования

- **Python 3.10+**
- **Доступ к Yandex.Direct API** и OAuth-токен (как получить — ниже)

---

## Установка

```bash
git clone https://github.com/demokrat90/yandex-direct-mcp.git
cd yandex-direct-mcp

python -m venv .venv
# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# Linux / macOS:
source .venv/bin/activate

pip install -r requirements.txt
```

---

## Получение OAuth-токена

API Яндекс.Директа работает по OAuth-токену. Получить его — пара минут:

1. **Создай OAuth-приложение** на <https://oauth.yandex.ru/client/new>:
   - в правах доступа отметь **Яндекс.Директ** (управление кампаниями);
   - тип приложения — «Веб-сервисы», redirect можно оставить стандартный.
   - После создания скопируй **ClientID** и **Client secret**.
2. **Впиши их** в `.env` (см. ниже) в `YANDEX_DIRECT_CLIENT_ID` и `YANDEX_DIRECT_CLIENT_SECRET`.
3. **Запусти скрипт** — он откроет браузер, ты подтвердишь доступ, вставишь код, и токен сохранится в `.env`:

```bash
python scripts/get_yandex_token.py
```

> Для боевого API нужен одобренный доступ к Директу. Заявка и условия: <https://yandex.ru/dev/direct/>. Песочница (`YANDEX_DIRECT_SANDBOX=true`) работает сразу и не тратит баллы.

---

## Настройка

```bash
cp .env.example .env   # Windows: copy .env.example .env
```

Минимально нужно заполнить `YANDEX_DIRECT_TOKEN`. Остальные переменные — в [`.env.example`](.env.example).

Проверь подключение:

```bash
python scripts/test_yandex_connection.py            # песочница
python scripts/test_yandex_connection.py --prod     # боевой API
```

---

## Подключение к MCP-клиенту

Добавь сервер в конфиг своего клиента (шаблон — в [`.mcp.example.json`](.mcp.example.json)).

**Claude Desktop** — `claude_desktop_config.json`, **Cursor** — `.cursor/mcp.json`, **Claude Code** — `.mcp.json`:

```json
{
  "mcpServers": {
    "yandex-direct": {
      "command": "python",
      "args": ["/ABSOLUTE/PATH/TO/yandex-direct-mcp/run_server.py"],
      "env": {
        "YANDEX_DIRECT_TOKEN": "ВАШ_OAUTH_ТОКЕН",
        "YANDEX_DIRECT_SANDBOX": "false"
      }
    }
  }
}
```

> **Windows:** в `command` укажи путь к Python из виртуального окружения, например
> `C:/path/to/yandex-direct-mcp/.venv/Scripts/python.exe`, а в `args` — полный путь к `run_server.py`.

Перезапусти клиент — инструменты `yd_*` появятся в списке.

---

## Несколько аккаунтов

Один сервер обслуживает несколько аккаунтов. Задай их в `.env`:

```
YANDEX_DIRECT_ACCOUNTS=main,client2
YANDEX_DIRECT_ACCOUNT_MAIN_TOKEN=...
YANDEX_DIRECT_ACCOUNT_MAIN_DESC=Основной аккаунт
YANDEX_DIRECT_ACCOUNT_CLIENT2_TOKEN=...
YANDEX_DIRECT_ACCOUNT_CLIENT2_DESC=Клиент 2
YANDEX_DIRECT_DEFAULT_ACCOUNT=main
```

В рантайме: `yd_list_accounts` — список, `yd_switch_account` — переключение.

---

## Инструменты (48)

| Категория | Инструменты |
|---|---|
| **Аккаунты** (3) | `yd_list_accounts`, `yd_switch_account`, `yd_get_account_info` |
| **Кампании** (9) | `yd_get_campaigns`, `yd_create_campaign`, `yd_create_campaigns`, `yd_update_campaigns`, `yd_delete_campaigns`, `yd_suspend_campaigns`, `yd_resume_campaigns`, `yd_archive_campaigns`, `yd_unarchive_campaigns` |
| **Группы** (5) | `yd_get_ad_groups`, `yd_create_ad_group`, `yd_create_ad_groups`, `yd_update_ad_group`, `yd_delete_ad_groups` |
| **Объявления** (8) | `yd_get_ads`, `yd_create_text_ad`, `yd_create_text_ads`, `yd_update_ads`, `yd_delete_ads`, `yd_moderate_ads`, `yd_suspend_ads`, `yd_resume_ads` |
| **Ключевые слова** (5) | `yd_get_keywords`, `yd_add_keywords`, `yd_add_keywords_bulk`, `yd_update_keywords`, `yd_delete_keywords` |
| **Ставки** (2) | `yd_get_keyword_bids`, `yd_set_keyword_bids` |
| **Автотаргетинг** (1) | `yd_update_autotargeting` |
| **Минус-слова** (2) | `yd_get_negative_keyword_sets`, `yd_create_negative_keyword_set` |
| **Расширения** (6) | `yd_get_sitelinks`, `yd_create_sitelinks`, `yd_delete_sitelinks`, `yd_create_callouts`, `yd_get_ad_extensions`, `yd_delete_extensions` |
| **Отчёты** (3) | `yd_campaign_performance_report`, `yd_search_query_report`, `yd_custom_report` |
| **Wordstat** (1) | `yd_wordstat_report` |
| **Справочники** (2) | `yd_get_regions`, `yd_get_dictionaries` |
| **Изменения** (1) | `yd_check_changes` |

---

## Лимиты форматов объявлений

| Поле | Лимит |
|---|---|
| Заголовок 1 | 56 символов |
| Заголовок 2 | 30 символов |
| Текст | 81 символ |
| Заголовок быстрой ссылки | 30 символов |
| Уточнение (callout) | 25 символов |
| Быстрых ссылок в наборе | до 8 |

Полезные ID регионов: `225` — Россия, `213` — Москва, `2` — Санкт-Петербург, `0` — весь мир. Полный список — через `yd_get_regions`.

---

## Архитектура

```
run_server.py            # точка входа: загружает .env и стартует сервер
yandex_direct/
├── server.py            # MCP-сервер (list_tools / call_tool, мульти-аккаунт)
├── tools.py             # все 48 инструментов: определения + обработчики
├── api_client.py        # HTTP-клиент API v5 (JSON), sandbox/production
├── client.py            # фасад YandexDirectManager над сервисами
└── *_service.py         # сервисы кампаний/групп/объявлений/ключей/расширений
scripts/
├── get_yandex_token.py      # OAuth-флоу (браузер → код → токен)
└── test_yandex_connection.py # проверка коннекта
```

---

## Ограничения и поддержка

Проект отдаётся «как есть». Issues и pull-request'ы приветствуются, но регулярная поддержка и SLA не гарантируются. Если что-то не работает — заводи issue с шагами воспроизведения.

---

## Об авторе

Сделано в **Verkhozin Marketing** — настройка и автоматизация контекстной рекламы (Google Ads, Яндекс.Директ).

Нужна помощь с рекламой или автоматизацией на базе AI — пишите через [GitHub](https://github.com/demokrat90) или заводите issue в репозитории.

---

## Лицензия

[MIT](LICENSE) © 2026 Verkhozin Marketing

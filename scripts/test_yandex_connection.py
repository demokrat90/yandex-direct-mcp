"""Проверка подключения к Yandex.Direct API v5.

Использование:
    python scripts/test_yandex_connection.py              # sandbox (из .env)
    python scripts/test_yandex_connection.py --prod        # production
    python scripts/test_yandex_connection.py TOKEN          # с явным токеном
    python scripts/test_yandex_connection.py TOKEN --prod   # production с токеном
"""

import os
import sys

import requests
from dotenv import load_dotenv

load_dotenv()

SANDBOX_URL = "https://api-sandbox.direct.yandex.com/json/v5/"
PROD_URL = "https://api.direct.yandex.com/json/v5/"


def test_connection(token: str, use_sandbox: bool = True):
    base_url = SANDBOX_URL if use_sandbox else PROD_URL
    env_label = "SANDBOX" if use_sandbox else "PRODUCTION"

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Accept-Language": "ru",
    }

    # Тест 1: Получить список кампаний
    print(f"\n[{env_label}] Тест 1: Получение кампаний...")
    try:
        resp = requests.post(
            f"{base_url}campaigns",
            json={
                "method": "get",
                "params": {
                    "SelectionCriteria": {},
                    "FieldNames": ["Id", "Name", "Status", "State"],
                    "Page": {"Limit": 10},
                },
            },
            headers=headers,
            timeout=15,
        )
        data = resp.json()

        if "error" in data:
            err = data["error"]
            print(f"  ОШИБКА: [{err.get('error_code')}] {err.get('error_string')}")
            print(f"  Детали: {err.get('error_detail', '-')}")
            return False

        campaigns = data.get("result", {}).get("Campaigns", [])
        print(f"  OK! Кампаний: {len(campaigns)}")
        for c in campaigns:
            print(f"    - {c['Name']} (ID: {c['Id']}, Status: {c['Status']})")

    except requests.exceptions.ConnectionError:
        print("  ОШИБКА: Нет подключения к серверу")
        return False
    except requests.exceptions.Timeout:
        print("  ОШИБКА: Таймаут подключения")
        return False
    except Exception as e:
        print(f"  ОШИБКА: {e}")
        return False

    # Тест 2: Получить справочники (регионы)
    print(f"\n[{env_label}] Тест 2: Получение справочника регионов...")
    try:
        resp = requests.post(
            f"{base_url}dictionaries",
            json={
                "method": "get",
                "params": {
                    "DictionaryNames": ["GeoRegions"],
                },
            },
            headers=headers,
            timeout=15,
        )
        data = resp.json()

        if "error" in data:
            err = data["error"]
            print(f"  ОШИБКА: [{err.get('error_code')}] {err.get('error_string')}")
            return False

        regions = data.get("result", {}).get("GeoRegions", [])
        print(f"  OK! Регионов: {len(regions)}")
        # Показать первые 5
        for r in regions[:5]:
            print(f"    - {r.get('GeoRegionName')} (ID: {r.get('GeoRegionId')}, Type: {r.get('GeoRegionType')})")

    except Exception as e:
        print(f"  ОШИБКА: {e}")
        return False

    print(f"\n{'='*50}")
    print("Все тесты пройдены! API работает.")
    print(f"{'='*50}")
    return True


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    flags = [a for a in sys.argv[1:] if a.startswith("--")]

    use_sandbox = "--prod" not in flags

    # Токен: из аргумента или из .env
    if args:
        token = args[0]
    else:
        token = os.environ.get("YANDEX_DIRECT_TOKEN", "")

    if not token:
        print("ОШИБКА: Токен не найден.")
        print()
        print("Варианты:")
        print("  1. Пропишите YANDEX_DIRECT_TOKEN в .env")
        print("  2. Передайте токен аргументом: python scripts/test_yandex_connection.py <TOKEN>")
        print("  3. Получите токен: python scripts/get_yandex_token.py")
        sys.exit(1)

    env = "sandbox" if use_sandbox else "PRODUCTION"
    print(f"Тестирую Yandex.Direct API ({env})...")
    print(f"Токен: {token[:8]}...{token[-4:]}" if len(token) > 12 else "Токен: (короткий)")

    success = test_connection(token, use_sandbox)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()

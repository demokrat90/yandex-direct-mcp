"""Получение OAuth-токена для Yandex.Direct API.

Шаг 1: Скрипт откроет браузер для авторизации
Шаг 2: Вы скопируете код из браузера
Шаг 3: Скрипт обменяет код на токен

Использование:
    python scripts/get_yandex_token.py
"""

import os
import sys
import webbrowser

import requests
from dotenv import load_dotenv

load_dotenv()

CLIENT_ID = os.environ.get("YANDEX_DIRECT_CLIENT_ID", "")
CLIENT_SECRET = os.environ.get("YANDEX_DIRECT_CLIENT_SECRET", "")

AUTHORIZE_URL = "https://oauth.yandex.ru/authorize"
TOKEN_URL = "https://oauth.yandex.ru/token"


def main():
    if not CLIENT_ID:
        print("ОШИБКА: YANDEX_DIRECT_CLIENT_ID не найден в .env")
        sys.exit(1)

    # Шаг 1: Открыть браузер для авторизации
    auth_url = f"{AUTHORIZE_URL}?response_type=code&client_id={CLIENT_ID}"
    print("=" * 60)
    print("Шаг 1: Откроется браузер для авторизации в Яндексе.")
    print(f"URL: {auth_url}")
    print("=" * 60)
    webbrowser.open(auth_url)

    # Шаг 2: Получить код от пользователя
    print()
    code = input("Шаг 2: Вставьте код из браузера: ").strip()
    if not code:
        print("ОШИБКА: Код не введён")
        sys.exit(1)

    # Шаг 3: Обменять код на токен
    print("\nШаг 3: Обмен кода на токен...")
    response = requests.post(
        TOKEN_URL,
        data={
            "grant_type": "authorization_code",
            "code": code,
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
        },
        timeout=15,
    )

    data = response.json()

    if "access_token" in data:
        token = data["access_token"]
        print()
        print("=" * 60)
        print("ТОКЕН ПОЛУЧЕН!")
        print(f"Access Token: {token}")
        print("=" * 60)
        print()
        print("Добавьте в .env файл:")
        print(f"YANDEX_DIRECT_TOKEN={token}")
        print()

        # Предложить автоматически записать
        save = input("Записать токен в .env автоматически? (y/n): ").strip().lower()
        if save == "y":
            _save_token_to_env(token)
            print("Токен сохранён в .env!")
    else:
        print(f"ОШИБКА: {data.get('error_description', data)}")
        sys.exit(1)


def _save_token_to_env(token: str):
    """Записать токен в .env файл."""
    env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env")
    with open(env_path, "r", encoding="utf-8") as f:
        content = f.read()

    if "YANDEX_DIRECT_TOKEN=" in content:
        # Заменить существующую строку
        lines = content.split("\n")
        for i, line in enumerate(lines):
            if line.startswith("YANDEX_DIRECT_TOKEN="):
                lines[i] = f"YANDEX_DIRECT_TOKEN={token}"
                break
        content = "\n".join(lines)
    else:
        content += f"\nYANDEX_DIRECT_TOKEN={token}\n"

    with open(env_path, "w", encoding="utf-8") as f:
        f.write(content)


if __name__ == "__main__":
    main()

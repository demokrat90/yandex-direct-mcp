#!/usr/bin/env python3
"""Запуск MCP-сервера Yandex.Direct."""

import asyncio
from pathlib import Path

from dotenv import load_dotenv

# Загружаем .env рядом с этим файлом
load_dotenv(Path(__file__).parent / ".env")

from yandex_direct.server import main  # noqa: E402  (импорт после load_dotenv)

if __name__ == "__main__":
    asyncio.run(main())

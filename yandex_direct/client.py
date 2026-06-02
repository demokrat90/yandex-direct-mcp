"""Yandex.Direct API client — Facade over sub-services."""

import os
from typing import List, Optional

from yandex_direct.api_client import YandexDirectAPI
from yandex_direct.campaign_service import YandexCampaignService
from yandex_direct.ad_group_service import YandexAdGroupService
from yandex_direct.ad_service import YandexAdService
from yandex_direct.keyword_service import YandexKeywordService
from yandex_direct.extension_service import YandexExtensionService

import structlog

logger = structlog.get_logger("yandex_direct")


class YandexDirectManager:
    """Facade over Yandex.Direct API v5 sub-services."""

    def __init__(self):
        self._api: Optional[YandexDirectAPI] = None
        self.campaigns: Optional[YandexCampaignService] = None
        self.ad_groups: Optional[YandexAdGroupService] = None
        self.ads: Optional[YandexAdService] = None
        self.keywords: Optional[YandexKeywordService] = None
        self.extensions: Optional[YandexExtensionService] = None

    @property
    def platform_name(self) -> str:
        return "Yandex.Direct"

    def get_campaign_types(self) -> List[str]:
        return ["search"]

    def is_connected(self) -> bool:
        return self._api is not None

    def connect(self, token: str = None, use_sandbox: bool = True) -> bool:
        """Connect to Yandex.Direct API.

        Args:
            token: OAuth token. If None, reads from YANDEX_DIRECT_TOKEN env var.
            use_sandbox: Use sandbox API URL.
        """
        token = token or os.environ.get("YANDEX_DIRECT_TOKEN", "")
        if not token:
            logger.error("No Yandex.Direct token provided")
            return False

        try:
            self._api = YandexDirectAPI(token=token, use_sandbox=use_sandbox)
            self.campaigns = YandexCampaignService(self._api)
            self.ad_groups = YandexAdGroupService(self._api)
            self.ads = YandexAdService(self._api)
            self.keywords = YandexKeywordService(self._api)
            self.extensions = YandexExtensionService(self._api)
            logger.info(f"Connected to Yandex.Direct ({'sandbox' if use_sandbox else 'production'})")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to Yandex.Direct: {e}")
            return False

"""Yandex.Direct Campaigns API v5 service."""

from typing import Any, Dict, List, Optional

from yandex_direct.api_client import YandexDirectAPI

import structlog

logger = structlog.get_logger("yandex_direct.campaigns")


class YandexCampaignService:
    """Manages Yandex.Direct campaigns."""

    def __init__(self, api: YandexDirectAPI):
        self.api = api

    def create_search_campaign(
        self,
        name: str,
        daily_budget_amount: int,
        strategy: str = "HIGHEST_POSITION",
        negative_keywords: List[str] = None,
    ) -> Optional[int]:
        """Create a text campaign (search).

        Args:
            name: Campaign name.
            daily_budget_amount: Daily budget in micros (1 unit = 1_000_000).
            strategy: Bidding strategy name.
            negative_keywords: Campaign-level negative keywords.

        Returns:
            Campaign ID or None on failure.
        """
        campaign = {
            "Name": name,
            "StartDate": self._today(),
            "DailyBudget": {
                "Amount": daily_budget_amount,
                "Mode": "STANDARD",
            },
            "TextCampaign": {
                "BiddingStrategy": {
                    "Search": {
                        "BiddingStrategyType": strategy,
                    },
                    "Network": {
                        "BiddingStrategyType": "SERVING_OFF",
                    },
                },
            },
        }

        if negative_keywords:
            campaign["NegativeKeywords"] = {"Items": negative_keywords}

        result = self.api.call("campaigns", "add", {"Campaigns": [campaign]})
        add_results = result.get("AddResults", [])
        if add_results and "Id" in add_results[0]:
            campaign_id = add_results[0]["Id"]
            logger.info(f"Created campaign: {name} (ID: {campaign_id})")
            return campaign_id

        errors = add_results[0].get("Errors", []) if add_results else []
        logger.error(f"Failed to create campaign: {errors}")
        return None

    def get_campaigns(self) -> List[Dict[str, Any]]:
        """Get all campaigns."""
        result = self.api.call("campaigns", "get", {
            "SelectionCriteria": {},
            "FieldNames": ["Id", "Name", "Status", "State", "DailyBudget", "StartDate"],
        })
        return result.get("Campaigns", [])

    def update_campaign_status(self, campaign_id: int, action: str) -> bool:
        """Suspend, resume, or archive a campaign.

        Args:
            action: "suspend", "resume", or "archive"
        """
        method_map = {"suspend": "suspend", "resume": "resume", "archive": "archive"}
        method = method_map.get(action)
        if not method:
            return False

        self.api.call("campaigns", method, {
            "SelectionCriteria": {"Ids": [campaign_id]},
        })
        return True

    @staticmethod
    def _today() -> str:
        from datetime import date
        return date.today().isoformat()

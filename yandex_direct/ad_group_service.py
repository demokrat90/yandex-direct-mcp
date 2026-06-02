"""Yandex.Direct Ad Groups API v5 service."""

from typing import List, Optional

from yandex_direct.api_client import YandexDirectAPI

import structlog

logger = structlog.get_logger("yandex_direct.ad_groups")


class YandexAdGroupService:
    """Manages Yandex.Direct ad groups."""

    def __init__(self, api: YandexDirectAPI):
        self.api = api

    def create_ad_group(
        self,
        campaign_id: int,
        name: str,
        regions: List[int],
    ) -> Optional[int]:
        """Create an ad group in a campaign.

        Args:
            campaign_id: Parent campaign ID.
            name: Ad group name.
            regions: List of Yandex geo region IDs (e.g. [225] for Russia).

        Returns:
            Ad group ID or None on failure.
        """
        ad_group = {
            "Name": name,
            "CampaignId": campaign_id,
            "RegionIds": regions,
        }

        result = self.api.call("adgroups", "add", {"AdGroups": [ad_group]})
        add_results = result.get("AddResults", [])
        if add_results and "Id" in add_results[0]:
            ag_id = add_results[0]["Id"]
            logger.info(f"Created ad group: {name} (ID: {ag_id})")
            return ag_id

        errors = add_results[0].get("Errors", []) if add_results else []
        logger.error(f"Failed to create ad group: {errors}")
        return None

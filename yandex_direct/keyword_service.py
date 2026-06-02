"""Yandex.Direct Keywords API v5 service."""

from typing import List

from yandex_direct.api_client import YandexDirectAPI

import structlog

logger = structlog.get_logger("yandex_direct.keywords")


class YandexKeywordService:
    """Manages Yandex.Direct keywords."""

    def __init__(self, api: YandexDirectAPI):
        self.api = api

    def add_keywords(
        self,
        ad_group_id: int,
        keywords: List[str],
    ) -> List[int]:
        """Add keywords to an ad group.

        Args:
            ad_group_id: Target ad group ID.
            keywords: List of keyword phrases.

        Returns:
            List of created keyword IDs.
        """
        if not keywords:
            return []

        kw_items = [
            {"Keyword": kw, "AdGroupId": ad_group_id}
            for kw in keywords
        ]

        result = self.api.call("keywords", "add", {"Keywords": kw_items})
        add_results = result.get("AddResults", [])

        ids = []
        for r in add_results:
            if "Id" in r:
                ids.append(r["Id"])
            else:
                errors = r.get("Errors", [])
                logger.warning(f"Failed to add keyword: {errors}")

        logger.info(f"Added {len(ids)}/{len(keywords)} keywords to ad group {ad_group_id}")
        return ids

    def delete_keywords(self, keyword_ids: List[int]) -> bool:
        """Delete keywords by IDs."""
        if not keyword_ids:
            return True

        self.api.call("keywords", "delete", {
            "SelectionCriteria": {"Ids": keyword_ids},
        })
        return True

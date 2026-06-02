"""Yandex.Direct Extensions (Sitelinks, Callouts) API v5 service."""

from typing import Dict, List, Optional

from yandex_direct.api_client import YandexDirectAPI

import structlog

logger = structlog.get_logger("yandex_direct.extensions")

MAX_SITELINK_TITLE = 30
MAX_SITELINKS_PER_SET = 8
MAX_CALLOUT = 25


class YandexExtensionService:
    """Manages Yandex.Direct ad extensions (sitelinks, callouts)."""

    def __init__(self, api: YandexDirectAPI):
        self.api = api

    def create_sitelinks(
        self,
        sitelinks: List[Dict[str, str]],
    ) -> Optional[int]:
        """Create a sitelinks set.

        Args:
            sitelinks: List of dicts with "title" and "href" keys.
                       Max 8 sitelinks per set, title max 30 chars.

        Returns:
            SitelinkSet ID or None on failure.
        """
        items = []
        for sl in sitelinks[:MAX_SITELINKS_PER_SET]:
            items.append({
                "Title": sl["title"][:MAX_SITELINK_TITLE],
                "Href": sl["href"],
            })

        if not items:
            return None

        result = self.api.call("sitelinks", "add", {
            "SitelinksSets": [{"Sitelinks": items}]
        })
        add_results = result.get("AddResults", [])
        if add_results and "Id" in add_results[0]:
            sl_id = add_results[0]["Id"]
            logger.info(f"Created sitelinks set (ID: {sl_id}, count: {len(items)})")
            return sl_id

        errors = add_results[0].get("Errors", []) if add_results else []
        logger.error(f"Failed to create sitelinks: {errors}")
        return None

    def create_callouts(
        self,
        callout_texts: List[str],
    ) -> List[int]:
        """Create callout extensions.

        Args:
            callout_texts: List of callout strings (max 25 chars each).

        Returns:
            List of created callout IDs.
        """
        if not callout_texts:
            return []

        items = [
            {"CalloutText": text[:MAX_CALLOUT]}
            for text in callout_texts
        ]

        result = self.api.call("adextensions", "add", {
            "AdExtensions": [
                {"Callout": item} for item in items
            ]
        })
        add_results = result.get("AddResults", [])

        ids = []
        for r in add_results:
            if "Id" in r:
                ids.append(r["Id"])

        logger.info(f"Created {len(ids)} callout extensions")
        return ids

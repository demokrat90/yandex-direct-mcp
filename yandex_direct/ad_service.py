"""Yandex.Direct Ads API v5 service."""

from typing import Optional

from yandex_direct.api_client import YandexDirectAPI

import structlog

logger = structlog.get_logger("yandex_direct.ads")

# Yandex.Direct ad format constraints
MAX_TITLE1 = 56
MAX_TITLE2 = 30
MAX_TEXT = 81


class YandexAdService:
    """Manages Yandex.Direct ads."""

    def __init__(self, api: YandexDirectAPI):
        self.api = api

    def create_text_ad(
        self,
        ad_group_id: int,
        title1: str,
        title2: str,
        text: str,
        href: str,
        display_url_path: str = None,
        sitelinks_set_id: int = None,
        ad_extension_ids: list = None,
    ) -> Optional[int]:
        """Create a text ad in an ad group.

        Args:
            ad_group_id: Parent ad group ID.
            title1: First title (max 56 chars).
            title2: Second title (max 30 chars).
            text: Ad text (max 81 chars).
            href: Destination URL.
            display_url_path: Optional display URL path.
            sitelinks_set_id: Optional sitelinks set ID to attach.
            ad_extension_ids: Optional list of ad extension (callout) IDs (max 50).

        Returns:
            Ad ID or None on failure.
        """
        text_ad = {
            "Title": title1[:MAX_TITLE1],
            "Title2": title2[:MAX_TITLE2],
            "Text": text[:MAX_TEXT],
            "Href": href,
        }

        if display_url_path:
            text_ad["DisplayUrlPath"] = display_url_path

        if sitelinks_set_id:
            text_ad["SitelinkSetId"] = sitelinks_set_id

        if ad_extension_ids:
            text_ad["AdExtensionIds"] = ad_extension_ids

        ad = {
            "AdGroupId": ad_group_id,
            "TextAd": text_ad,
        }

        result = self.api.call("ads", "add", {"Ads": [ad]})
        add_results = result.get("AddResults", [])
        if add_results and "Id" in add_results[0]:
            ad_id = add_results[0]["Id"]
            logger.info(f"Created text ad (ID: {ad_id})")
            return ad_id

        errors = add_results[0].get("Errors", []) if add_results else []
        logger.error(f"Failed to create text ad: {errors}")
        return None

    def link_sitelinks(self, ad_group_id: int, sitelinks_set_id: int) -> bool:
        """Link a sitelinks set to ads in an ad group.

        Note: In Yandex.Direct, sitelinks are set per-ad via SitelinkSetId
        field when creating/updating ads. This is a convenience method that
        updates existing ads in the ad group.
        """
        # Get ads in the ad group
        result = self.api.call("ads", "get", {
            "SelectionCriteria": {"AdGroupIds": [ad_group_id]},
            "FieldNames": ["Id"],
        })
        ads = result.get("Ads", [])
        if not ads:
            return False

        # Update each ad with the sitelinks set
        updates = []
        for ad in ads:
            updates.append({
                "Id": ad["Id"],
                "TextAd": {"SitelinkSetId": sitelinks_set_id},
            })

        self.api.call("ads", "update", {"Ads": updates})
        return True

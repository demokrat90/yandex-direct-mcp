"""Low-level Yandex.Direct API v5 HTTP client."""

import time
import requests
from typing import Any, Dict, Optional

import structlog

logger = structlog.get_logger("yandex_direct.api")

PRODUCTION_URL = "https://api.direct.yandex.com/json/v5/"
SANDBOX_URL = "https://api-sandbox.direct.yandex.com/json/v5/"


class YandexDirectAPI:
    """Thin HTTP wrapper over Yandex.Direct API v5 (JSON)."""

    def __init__(
        self,
        token: str,
        use_sandbox: bool = True,
        client_login: Optional[str] = None,
    ):
        self.token = token
        self.use_sandbox = use_sandbox
        self.client_login = client_login
        self.base_url = SANDBOX_URL if use_sandbox else PRODUCTION_URL

    def _build_headers(self, client_login: Optional[str] = None) -> Dict[str, str]:
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
            "Accept-Language": "en",
        }
        login = client_login or self.client_login
        if login:
            headers["Client-Login"] = login
        return headers

    def call(
        self,
        service: str,
        method: str,
        params: Dict[str, Any],
        timeout: int = 30,
    ) -> Dict[str, Any]:
        """Call a Yandex.Direct API v5 service method.

        Args:
            service: e.g. "campaigns", "adgroups", "ads"
            method: e.g. "get", "add", "update", "delete"
            params: Method-specific parameters
            timeout: Request timeout in seconds

        Returns:
            The "result" dict from the API response.

        Raises:
            Exception: On API error or HTTP failure.
        """
        url = f"{self.base_url}{service}"
        body = {"method": method, "params": params}

        logger.debug(f"API call: {service}.{method}")
        response = requests.post(
            url, json=body, headers=self._build_headers(), timeout=timeout
        )
        response.raise_for_status()

        data = response.json()

        if "error" in data:
            error = data["error"]
            msg = f"Yandex.Direct API error {error.get('error_code')}: {error.get('error_string')}"
            logger.error(msg)
            raise Exception(msg)

        return data.get("result", {})

    def call_report(
        self,
        report_params: Dict[str, Any],
        timeout: int = 60,
        max_retries: int = 10,
        retry_delay: int = 5,
    ) -> str:
        """Call the Yandex.Direct Reports service (returns TSV text).

        Handles 201 (queued) and 202 (processing) with automatic retries.
        """
        url = f"{self.base_url}reports"
        body = {"params": report_params}

        headers = self._build_headers()
        headers.update({
            "processingMode": "auto",
            "returnMoneyInMicros": "false",
            "skipReportHeader": "true",
            "skipColumnHeader": "false",
            "skipReportSummary": "true",
        })

        for attempt in range(max_retries):
            logger.debug(f"Reports API call, attempt {attempt + 1}")
            response = requests.post(
                url, json=body, headers=headers, timeout=timeout
            )

            if response.status_code == 200:
                return response.text
            elif response.status_code in (201, 202):
                wait = int(response.headers.get("retryIn", retry_delay))
                logger.info(f"Report queued/processing, retry in {wait}s")
                time.sleep(wait)
                continue
            else:
                raise Exception(
                    f"Reports API error {response.status_code}: {response.text}"
                )

        raise Exception("Report not ready after max retries")

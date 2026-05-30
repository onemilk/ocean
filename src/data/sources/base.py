import logging
from abc import ABC, abstractmethod
from typing import Optional

import requests

logger = logging.getLogger(__name__)


class BaseSource(ABC):
    def __init__(self, timeout: float = 30.0, max_retries: int = 2):
        self._timeout = timeout
        self._max_retries = max_retries
        self._client = requests.Session()
        self._client.timeout = timeout

    def _request_with_retry(self, url: str) -> Optional[requests.Response]:
        last_error = None
        for attempt in range(self._max_retries + 1):
            try:
                response = self._client.get(url, timeout=self._timeout)
                if response.status_code < 500:
                    return response
                logger.warning(
                    "API returned %d on attempt %d/%d for %s",
                    response.status_code,
                    attempt + 1,
                    self._max_retries + 1,
                    url,
                )
            except requests.RequestException as e:
                logger.warning(
                    "Request error on attempt %d/%d for %s: %s",
                    attempt + 1,
                    self._max_retries + 1,
                    url,
                    e,
                )
                last_error = e
        logger.error("All %d attempts failed for %s", self._max_retries + 1, url)
        return None

    @abstractmethod
    def source_name(self) -> str:
        ...
import time
from typing import Any, Dict, Iterable, Optional

import requests

from genre_filter import Genre


class RakutenApiError(RuntimeError):
    pass


class RakutenClient:
    GENRE_ENDPOINT = "https://openapi.rakuten.co.jp/ichibagt/api/IchibaGenre/Search/20260401"
    RANKING_ENDPOINT = "https://openapi.rakuten.co.jp/ichibaranking/api/IchibaItem/Ranking/20220601"
    ITEM_SEARCH_ENDPOINT = "https://openapi.rakuten.co.jp/ichibams/api/IchibaItem/Search/20260401"

    def __init__(
        self,
        application_id: str,
        access_key: Optional[str] = None,
        request_interval_seconds: float = 1.0,
        timeout: int = 20,
        max_retries: int = 3,
    ) -> None:
        if not application_id:
            raise ValueError("RAKUTEN_APPLICATION_ID is required.")
        self.application_id = application_id
        self.access_key = access_key
        self.request_interval_seconds = request_interval_seconds
        self.timeout = timeout
        self.max_retries = max_retries
        self.session = requests.Session()

    def _base_params(self) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "applicationId": self.application_id,
            "format": "json",
            "formatVersion": 2,
        }
        if self.access_key:
            params["accessKey"] = self.access_key
        return params

    def _get(self, url: str, params: Dict[str, Any]) -> Dict[str, Any]:
        merged = self._base_params()
        merged.update(params)

        for attempt in range(self.max_retries + 1):
            if self.request_interval_seconds:
                time.sleep(self.request_interval_seconds)

            response = self.session.get(url, params=merged, timeout=self.timeout)
            if response.status_code == 429:
                wait = min(60, 2 ** attempt * 5)
                time.sleep(wait)
                continue
            if 500 <= response.status_code < 600 and attempt < self.max_retries:
                time.sleep(2 ** attempt)
                continue
            if not response.ok:
                raise RakutenApiError(f"Rakuten API error {response.status_code}: {response.text[:300]}")
            return response.json()

        raise RakutenApiError("Rakuten API retry limit exceeded.")

    def get_top_level_genres(self) -> list[Genre]:
        data = self._get(self.GENRE_ENDPOINT, {"genreId": 0})
        children = _extract_genre_list(data.get("children", []))
        return [
            Genre(
                genre_id=str(item.get("genreId", "")),
                name=item.get("jaName") or item.get("genreName") or "",
                level=int(item.get("level") or item.get("genreLevel") or 1),
                parent_id="0",
            )
            for item in children
            if item.get("genreId")
        ]

    def get_ranking_items(self, genre_id: str, limit: int = 30) -> list[Dict[str, Any]]:
        data = self._get(
            self.RANKING_ENDPOINT,
            {
                "genreId": genre_id,
                "page": 1,
                "period": "realtime",
            },
        )
        items = _extract_item_list(data.get("Items") or data.get("items") or [])
        return items[:limit]

    def search_item_by_code(self, item_code: str) -> Optional[Dict[str, Any]]:
        if not item_code:
            return None
        data = self._get(self.ITEM_SEARCH_ENDPOINT, {"itemCode": item_code})
        items = _extract_item_list(data.get("Items") or data.get("items") or [])
        return items[0] if items else None


def _extract_genre_list(raw: Iterable[Any]) -> list[Dict[str, Any]]:
    result = []
    for entry in raw:
        if isinstance(entry, dict) and "child" in entry:
            result.append(entry["child"])
        elif isinstance(entry, dict):
            result.append(entry)
    return result


def _extract_item_list(raw: Iterable[Any]) -> list[Dict[str, Any]]:
    result = []
    for entry in raw:
        if isinstance(entry, dict) and "Item" in entry:
            result.append(entry["Item"])
        elif isinstance(entry, dict) and "item" in entry:
            result.append(entry["item"])
        elif isinstance(entry, dict):
            result.append(entry)
    return result

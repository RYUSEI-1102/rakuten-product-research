import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Set

from dotenv import load_dotenv


DEFAULT_EXCLUDE_GENRE_IDS = {
    "100227",  # 食品
    "551167",  # スイーツ・お菓子
    "100316",  # 水・ソフトドリンク
    "510915",  # ビール・洋酒
    "510901",  # 日本酒・焼酎
}


def _split_ids(value: str) -> Set[str]:
    return {item.strip() for item in value.split(",") if item.strip()}


def _int_env(name: str, default: int) -> int:
    value = os.getenv(name)
    if value in (None, ""):
        return default
    return int(value)


def _float_env(name: str, default: float) -> float:
    value = os.getenv(name)
    if value in (None, ""):
        return default
    return float(value)


@dataclass(frozen=True)
class Settings:
    rakuten_application_id: str
    rakuten_access_key: Optional[str]
    google_sheet_id: Optional[str]
    google_service_account_json: Optional[str]
    openai_api_key: Optional[str]
    openai_model: str
    run_interval_minutes: int
    exclude_genre_ids: Set[str]
    ranking_items_per_genre: int
    max_parent_genres: Optional[int]
    search_enrich_limit_per_genre: int
    request_interval_seconds: float
    database_path: Path
    log_level: str


def load_settings() -> Settings:
    load_dotenv()
    exclude_ids = set(DEFAULT_EXCLUDE_GENRE_IDS)
    exclude_ids.update(_split_ids(os.getenv("EXCLUDE_GENRE_IDS", "")))

    max_parent_genres_raw = os.getenv("MAX_PARENT_GENRES")
    max_parent_genres = int(max_parent_genres_raw) if max_parent_genres_raw else None

    return Settings(
        rakuten_application_id=os.getenv("RAKUTEN_APPLICATION_ID", ""),
        rakuten_access_key=os.getenv("RAKUTEN_ACCESS_KEY") or None,
        google_sheet_id=os.getenv("GOOGLE_SHEET_ID") or None,
        google_service_account_json=os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON") or None,
        openai_api_key=os.getenv("OPENAI_API_KEY") or None,
        openai_model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
        run_interval_minutes=_int_env("RUN_INTERVAL_MINUTES", 30),
        exclude_genre_ids=exclude_ids,
        ranking_items_per_genre=_int_env("RANKING_ITEMS_PER_GENRE", 30),
        max_parent_genres=max_parent_genres,
        search_enrich_limit_per_genre=_int_env("SEARCH_ENRICH_LIMIT_PER_GENRE", 3),
        request_interval_seconds=_float_env("REQUEST_INTERVAL_SECONDS", 1.0),
        database_path=Path(os.getenv("DATABASE_PATH", "rakuten_research.sqlite3")),
        log_level=os.getenv("LOG_LEVEL", "INFO"),
    )

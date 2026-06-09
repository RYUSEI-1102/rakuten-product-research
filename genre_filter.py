from dataclasses import dataclass
from typing import Iterable, Set


FOOD_KEYWORDS = (
    "食品",
    "スイーツ",
    "お菓子",
    "惣菜",
    "米",
    "飲料",
    "ドリンク",
    "酒",
    "ビール",
    "ワイン",
    "焼酎",
    "日本酒",
    "生鮮",
    "野菜",
    "果物",
    "肉",
    "魚",
    "水産",
    "健康食品",
    "サプリ",
    "サプリメント",
)


@dataclass(frozen=True)
class Genre:
    genre_id: str
    name: str
    level: int = 1
    parent_id: str | None = None


def is_food_genre(genre: Genre, exclude_genre_ids: Set[str]) -> bool:
    if genre.genre_id in exclude_genre_ids:
        return True
    return any(keyword in genre.name for keyword in FOOD_KEYWORDS)


def filter_non_food_genres(genres: Iterable[Genre], exclude_genre_ids: Set[str]) -> list[Genre]:
    return [genre for genre in genres if not is_food_genre(genre, exclude_genre_ids)]

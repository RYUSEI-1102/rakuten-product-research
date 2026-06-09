from __future__ import annotations

import re
from typing import Any, Dict, Optional


SEASONAL_KEYWORDS = ("夏", "冬", "梅雨", "冷感", "防寒", "母の日", "父の日", "敬老", "新生活", "入学", "クリスマス")
RISK_KEYWORDS = ("医療", "治療", "美容", "健康", "ダイエット", "サプリ", "除菌", "抗菌", "育毛", "美白")
FRAGILE_KEYWORDS = ("ガラス", "陶器", "鏡", "割れ物")
COMPACT_KEYWORDS = ("小型", "軽量", "折りたたみ", "コンパクト", "薄型")


def calculate_rank_change(previous_rank: Optional[int], current_rank: int) -> Optional[int]:
    if previous_rank is None:
        return None
    return previous_rank - current_rank


def calculate_rising_score(item: Dict[str, Any], current_rank: int, previous_rank: Optional[int], genre_appearances: int = 1) -> float:
    score = 0.0
    rank_change = calculate_rank_change(previous_rank, current_rank)

    if previous_rank is None:
        score += 18
    elif previous_rank > 100 and current_rank <= 30:
        score += 35
    elif rank_change and rank_change > 0:
        score += min(30, rank_change * 0.7)

    score += max(0, 31 - current_rank) * 0.8
    score += min(12, max(0, genre_appearances - 1) * 6)

    review_count = _int(item.get("review_count"))
    review_average = _float(item.get("review_average"))
    price = _int(item.get("price"))
    text = f"{item.get('item_name', '')} {item.get('description', '')}"

    if review_count >= 30:
        score += min(12, review_count / 80)
    if review_average >= 4.2:
        score += 10
    elif review_average >= 3.8:
        score += 5
    if 1500 <= price <= 12000:
        score += 8
    if item.get("shipping_info") and ("無料" in str(item.get("shipping_info")) or str(item.get("shipping_info")) == "0"):
        score += 6
    if any(keyword in text for keyword in SEASONAL_KEYWORDS):
        score += 6

    return round(min(score, 100), 1)


def calculate_candidate_score(item: Dict[str, Any], rising_score: float) -> float:
    score = rising_score * 0.35
    review_count = _int(item.get("review_count"))
    review_average = _float(item.get("review_average"))
    price = _int(item.get("price"))
    text = f"{item.get('item_name', '')} {item.get('description', '')}"

    score += min(15, review_count / 50)
    if review_average >= 4.3:
        score += 15
    elif review_average >= 4.0:
        score += 10
    elif review_average < 3.5 and review_count > 0:
        score -= 10

    if 2000 <= price <= 10000:
        score += 15
    elif 1000 <= price <= 20000:
        score += 8
    else:
        score -= 5

    if any(keyword in text for keyword in COMPACT_KEYWORDS):
        score += 8
    if any(keyword in text for keyword in FRAGILE_KEYWORDS):
        score -= 8
    if any(keyword in text for keyword in RISK_KEYWORDS):
        score -= 12
    if _looks_like_food(text):
        score -= 30
    if item.get("shipping_info") and "無料" in str(item.get("shipping_info")):
        score += 5

    return round(max(0, min(score, 100)), 1)


def priority_from_score(candidate_score: float) -> str:
    if candidate_score >= 75:
        return "高"
    if candidate_score >= 55:
        return "中"
    return "低"


def _looks_like_food(text: str) -> bool:
    return bool(re.search(r"(食品|スイーツ|菓子|惣菜|飲料|酒|米|肉|魚|野菜|果物|サプリ)", text))


def _int(value: Any) -> int:
    try:
        return int(float(value or 0))
    except (TypeError, ValueError):
        return 0


def _float(value: Any) -> float:
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0

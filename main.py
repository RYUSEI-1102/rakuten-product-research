from __future__ import annotations

import argparse
from datetime import datetime, timezone, timedelta
from typing import Any, Dict

from ai_analyzer import AiAnalyzer
from config import load_settings
from database import RankingDatabase
from genre_filter import Genre, filter_non_food_genres
from logger import setup_logger
from rakuten_api import RakutenApiError, RakutenClient
from scoring import calculate_candidate_score, calculate_rank_change, calculate_rising_score, priority_from_score
from sheets_writer import SheetsWriter


JST = timezone(timedelta(hours=9))


def main() -> None:
    parser = argparse.ArgumentParser(description="楽天ランキングから食品以外の出品候補を抽出します。")
    parser.add_argument("--dry-run", action="store_true", help="Googleスプレッドシートへ書き込まずに実行します。")
    parser.add_argument("--max-genres", type=int, default=None, help="対象親ジャンル数を一時的に制限します。")
    args = parser.parse_args()

    settings = load_settings()
    logger = setup_logger(level=settings.log_level)
    db = RankingDatabase(settings.database_path)
    db.initialize()

    client = RakutenClient(
        application_id=settings.rakuten_application_id,
        access_key=settings.rakuten_access_key,
        request_interval_seconds=settings.request_interval_seconds,
    )
    analyzer = AiAnalyzer(settings.openai_api_key, settings.openai_model)
    sheets = SheetsWriter(settings.google_sheet_id, settings.google_service_account_json)

    fetched_at = datetime.now(JST).replace(microsecond=0).isoformat()
    rows: list[Dict[str, Any]] = []

    try:
        genres = client.get_top_level_genres()
        target_genres = filter_non_food_genres(genres, settings.exclude_genre_ids)
        max_genres = args.max_genres or settings.max_parent_genres
        if max_genres:
            target_genres = target_genres[:max_genres]
        logger.info("target parent genres: %s / total: %s", len(target_genres), len(genres))

        for genre in target_genres:
            try:
                logger.info("fetch ranking genre_id=%s genre_name=%s", genre.genre_id, genre.name)
                ranking_items = client.get_ranking_items(genre.genre_id, settings.ranking_items_per_genre)
            except RakutenApiError as exc:
                logger.warning("ranking fetch failed genre_id=%s: %s", genre.genre_id, exc)
                continue

            for index, raw_item in enumerate(ranking_items, start=1):
                item = normalize_item(raw_item)
                if index <= settings.search_enrich_limit_per_genre and item.get("item_code"):
                    try:
                        enriched = client.search_item_by_code(str(item["item_code"]))
                        if enriched:
                            item.update({k: v for k, v in normalize_item(enriched).items() if v not in (None, "")})
                    except RakutenApiError as exc:
                        logger.info("item search enrich failed item_code=%s: %s", item.get("item_code"), exc)

                previous_rank = db.get_previous_rank(str(item.get("item_code") or ""), genre.genre_id)
                rank_change = calculate_rank_change(previous_rank, index)
                genre_appearances = db.count_recent_genre_appearances(str(item.get("item_code") or ""), fetched_at)
                item_for_score = {**item, "genre_name": genre.name}
                rising_score = calculate_rising_score(item_for_score, index, previous_rank, genre_appearances)
                candidate_score = calculate_candidate_score(item_for_score, rising_score)
                ai = analyzer.analyze(item_for_score)

                rows.append(
                    {
                        "fetched_at": fetched_at,
                        "genre_id": genre.genre_id,
                        "genre_name": genre.name,
                        "rank": index,
                        "previous_rank": previous_rank,
                        "rank_change": rank_change,
                        **item,
                        "rising_score": rising_score,
                        "candidate_score": candidate_score,
                        **ai,
                        "priority": priority_from_score(candidate_score),
                        "check_status": "未確認",
                        "memo": "",
                    }
                )
    finally:
        if rows:
            db.insert_rows(rows)
            logger.info("saved rows: %s", len(rows))
        db.close()

    rows.sort(key=lambda row: (row["candidate_score"], row["rising_score"]), reverse=True)
    if not args.dry_run:
        try:
            sheets.write(rows)
            logger.info("sheet updated")
        except Exception as exc:
            logger.warning("Google Sheets write failed: %s", exc)
    else:
        logger.info("dry-run enabled; skipped Google Sheets write")


def normalize_item(item: Dict[str, Any]) -> Dict[str, Any]:
    images = item.get("mediumImageUrls") or item.get("smallImageUrls") or []
    image_url = ""
    if images:
        first = images[0]
        image_url = first.get("imageUrl", "") if isinstance(first, dict) else str(first)

    shipping = item.get("postageFlag")
    if shipping == 0:
        shipping_info = "送料無料"
    elif shipping == 1:
        shipping_info = "送料別"
    else:
        shipping_info = str(item.get("shippingInfo") or item.get("postageFlag") or "")

    return {
        "item_code": item.get("itemCode") or item.get("item_code") or "",
        "item_name": item.get("itemName") or item.get("item_name") or "",
        "item_url": item.get("itemUrl") or item.get("item_url") or "",
        "price": _to_int(item.get("itemPrice") or item.get("price")),
        "shipping_info": shipping_info,
        "review_count": _to_int(item.get("reviewCount") or item.get("review_count")),
        "review_average": _to_float(item.get("reviewAverage") or item.get("review_average")),
        "shop_name": item.get("shopName") or item.get("shop_name") or "",
        "image_url": image_url,
        "description": item.get("itemCaption") or item.get("catchcopy") or item.get("description") or "",
        "availability": str(item.get("availability") or ""),
    }


def _to_int(value: Any) -> int:
    try:
        return int(float(value or 0))
    except (TypeError, ValueError):
        return 0


def _to_float(value: Any) -> float:
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0


if __name__ == "__main__":
    main()

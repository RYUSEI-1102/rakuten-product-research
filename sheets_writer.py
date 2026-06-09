from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Iterable, List

import gspread
import pandas as pd


SHEET_COLUMNS = [
    "取得日時",
    "ジャンルID",
    "ジャンル名",
    "現在順位",
    "前回順位",
    "順位変動",
    "急上昇スコア",
    "出品候補スコア",
    "商品名",
    "価格",
    "レビュー件数",
    "レビュー平均",
    "送料情報",
    "ショップ名",
    "商品URL",
    "画像URL",
    "売れていそうな理由",
    "出品時の訴求ポイント3つ",
    "商品名改善案",
    "商品ページで勝てそうなポイント",
    "仕入れ時の注意点",
    "法規制・表現リスクメモ",
    "優先度",
    "確認ステータス",
    "メモ",
]


def rows_to_sheet_values(rows: Iterable[Dict[str, Any]]) -> List[List[Any]]:
    values = [SHEET_COLUMNS]
    for row in rows:
        values.append(
            [
                row.get("fetched_at", ""),
                row.get("genre_id", ""),
                row.get("genre_name", ""),
                row.get("rank", ""),
                row.get("previous_rank", ""),
                row.get("rank_change", ""),
                row.get("rising_score", ""),
                row.get("candidate_score", ""),
                row.get("item_name", ""),
                row.get("price", ""),
                row.get("review_count", ""),
                row.get("review_average", ""),
                row.get("shipping_info", ""),
                row.get("shop_name", ""),
                row.get("item_url", ""),
                row.get("image_url", ""),
                row.get("reason", ""),
                row.get("appeal_points", ""),
                row.get("title_suggestion", ""),
                row.get("winning_points", ""),
                row.get("sourcing_notes", ""),
                row.get("risk_notes", ""),
                row.get("priority", ""),
                row.get("check_status", "未確認"),
                row.get("memo", ""),
            ]
        )
    return values


def rows_to_dataframe(rows: Iterable[Dict[str, Any]]) -> pd.DataFrame:
    values = rows_to_sheet_values(rows)
    return pd.DataFrame(values[1:], columns=values[0])


class SheetsWriter:
    def __init__(self, sheet_id: str | None, service_account_json: str | None) -> None:
        self.sheet_id = sheet_id
        self.service_account_json = service_account_json

    def write(self, rows: Iterable[Dict[str, Any]], worksheet_name: str = "latest") -> None:
        if not self.sheet_id or not self.service_account_json:
            return
        client = self._client()
        spreadsheet = client.open_by_key(self.sheet_id)
        try:
            worksheet = spreadsheet.worksheet(worksheet_name)
        except gspread.WorksheetNotFound:
            worksheet = spreadsheet.add_worksheet(title=worksheet_name, rows=1000, cols=len(SHEET_COLUMNS))

        values = rows_to_sheet_values(rows)
        worksheet.clear()
        worksheet.update(values, value_input_option="USER_ENTERED")

    def _client(self):
        value = self.service_account_json or ""
        if value.strip().startswith("{"):
            info = json.loads(value)
            return gspread.service_account_from_dict(info)
        return gspread.service_account(filename=str(Path(value)))

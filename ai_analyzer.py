from __future__ import annotations

import json
from typing import Any, Dict

import requests


RISK_WORDS = ("医療", "治療", "美容", "健康", "ダイエット", "サプリ", "除菌", "抗菌", "育毛", "美白")
IP_WORDS = ("キャラクター", "ブランド", "ロゴ", "互換", "風", "タイプ")


class AiAnalyzer:
    def __init__(self, api_key: str | None = None, model: str = "gpt-4.1-mini", timeout: int = 30) -> None:
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    def analyze(self, item: Dict[str, Any]) -> Dict[str, str]:
        if not self.api_key:
            return heuristic_analysis(item)
        try:
            return self._openai_analysis(item)
        except Exception:
            return heuristic_analysis(item)

    def _openai_analysis(self, item: Dict[str, Any]) -> Dict[str, str]:
        prompt = {
            "商品名": item.get("item_name"),
            "価格": item.get("price"),
            "レビュー件数": item.get("review_count"),
            "レビュー平均": item.get("review_average"),
            "送料": item.get("shipping_info"),
            "説明": item.get("description"),
        }
        system = (
            "You are an EC product research assistant for sourcing decisions. "
            "Answer in Japanese JSON only. Avoid definitive claims such as 絶対売れる. "
            "Legal/IP notes must be cautious and say humans should verify."
        )
        schema_hint = {
            "reason": "なぜ売れていそうか",
            "appeal_points": "出品時の訴求ポイント3つ",
            "title_suggestion": "商品名改善案",
            "winning_points": "商品ページで勝てそうなポイント",
            "sourcing_notes": "仕入れ時の注意点",
            "risk_notes": "法規制・表現リスクメモ",
        }
        response = requests.post(
            "https://api.openai.com/v1/responses",
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            json={
                "model": self.model,
                "input": [
                    {"role": "system", "content": system},
                    {
                        "role": "user",
                        "content": f"次の商品を分析し、次のキーでJSONを返してください: {schema_hint}\n{json.dumps(prompt, ensure_ascii=False)}",
                    },
                ],
                "temperature": 0.2,
            },
            timeout=self.timeout,
        )
        response.raise_for_status()
        data = response.json()
        text = _extract_response_text(data)
        parsed = json.loads(text)
        return {key: str(parsed.get(key, "")) for key in schema_hint}


def heuristic_analysis(item: Dict[str, Any]) -> Dict[str, str]:
    name = str(item.get("item_name") or "")
    description = str(item.get("description") or "")
    text = f"{name} {description}"
    review_count = int(float(item.get("review_count") or 0))
    review_average = float(item.get("review_average") or 0)
    price = int(float(item.get("price") or 0))

    reason_parts = []
    if review_count:
        reason_parts.append(f"レビュー{review_count}件で購入実績が見えます")
    if review_average >= 4.2:
        reason_parts.append("レビュー平均が高めで満足度を訴求しやすそうです")
    if 1500 <= price <= 12000:
        reason_parts.append("比較的扱いやすい価格帯です")
    if not reason_parts:
        reason_parts.append("ランキング上位に入っており需要の兆しがあります")

    appeal = [
        "使用シーンが一目で伝わる画像訴求",
        "サイズ・素材・同梱物など不安解消情報の明記",
        "レビューで評価されていそうな利便性の強調",
    ]
    keywords = _keyword_candidates(name)
    risk = []
    if any(word in text for word in RISK_WORDS):
        risk.append("医療・美容・健康・ダイエット系表現は薬機法や景表法の確認を強めに行ってください")
    if any(word in text for word in IP_WORDS):
        risk.append("ブランド名・ロゴ・キャラクター・互換表現は商標や意匠の確認が必要です")
    if not risk:
        risk.append("法規制・権利関係は仕入れ前に人間が最終確認してください")

    return {
        "reason": "、".join(reason_parts) + "。",
        "appeal_points": "\n".join(f"{i + 1}. {point}" for i, point in enumerate(appeal)),
        "title_suggestion": " ".join(keywords[:8]) if keywords else name[:80],
        "winning_points": "1枚目画像で用途・ベネフィット・サイズ感を明確化し、競合が弱い説明不足を補える可能性があります。",
        "sourcing_notes": f"原価、MOQ、納期、JAN/型番、保証条件、配送サイズを確認してください。販売価格{price}円で利益が残るか要確認です。",
        "risk_notes": " / ".join(risk),
    }


def _extract_response_text(data: Dict[str, Any]) -> str:
    if data.get("output_text"):
        return data["output_text"]
    chunks = []
    for output in data.get("output", []):
        for content in output.get("content", []):
            if content.get("type") in ("output_text", "text"):
                chunks.append(content.get("text", ""))
    return "".join(chunks)


def _keyword_candidates(name: str) -> list[str]:
    normalized = name.replace("【", " ").replace("】", " ").replace("[", " ").replace("]", " ")
    return [part for part in normalized.split() if len(part) >= 2]

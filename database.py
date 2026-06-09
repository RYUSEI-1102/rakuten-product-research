import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, Iterable, Optional


SCHEMA = """
CREATE TABLE IF NOT EXISTS ranking_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fetched_at TEXT NOT NULL,
    genre_id TEXT NOT NULL,
    genre_name TEXT NOT NULL,
    rank INTEGER NOT NULL,
    previous_rank INTEGER,
    rank_change INTEGER,
    item_code TEXT,
    item_name TEXT NOT NULL,
    item_url TEXT,
    price INTEGER,
    shipping_info TEXT,
    review_count INTEGER,
    review_average REAL,
    shop_name TEXT,
    image_url TEXT,
    description TEXT,
    availability TEXT,
    rising_score REAL,
    candidate_score REAL,
    reason TEXT,
    appeal_points TEXT,
    title_suggestion TEXT,
    winning_points TEXT,
    sourcing_notes TEXT,
    risk_notes TEXT,
    priority TEXT,
    check_status TEXT DEFAULT '未確認',
    memo TEXT
);

CREATE INDEX IF NOT EXISTS idx_history_item_genre_time
ON ranking_history(item_code, genre_id, fetched_at);
"""


class RankingDatabase:
    def __init__(self, path: Path | str) -> None:
        self.path = Path(path)
        self.conn = sqlite3.connect(self.path)
        self.conn.row_factory = sqlite3.Row

    def initialize(self) -> None:
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def get_previous_rank(self, item_code: str, genre_id: str) -> Optional[int]:
        if not item_code:
            return None
        row = self.conn.execute(
            """
            SELECT rank FROM ranking_history
            WHERE item_code = ? AND genre_id = ?
            ORDER BY fetched_at DESC, id DESC
            LIMIT 1
            """,
            (item_code, genre_id),
        ).fetchone()
        return int(row["rank"]) if row else None

    def count_recent_genre_appearances(self, item_code: str, fetched_at: str) -> int:
        if not item_code:
            return 1
        cutoff = (datetime.fromisoformat(fetched_at) - timedelta(hours=2)).isoformat()
        row = self.conn.execute(
            """
            SELECT COUNT(DISTINCT genre_id) AS count
            FROM ranking_history
            WHERE item_code = ?
              AND fetched_at >= ?
            """,
            (item_code, cutoff),
        ).fetchone()
        return int(row["count"] or 0) + 1

    def insert_rows(self, rows: Iterable[Dict[str, Any]]) -> None:
        rows = list(rows)
        if not rows:
            return
        columns = list(rows[0].keys())
        placeholders = ",".join(["?"] * len(columns))
        sql = f"INSERT INTO ranking_history ({','.join(columns)}) VALUES ({placeholders})"
        self.conn.executemany(sql, [[row.get(col) for col in columns] for row in rows])
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()

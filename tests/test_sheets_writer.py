from sheets_writer import SHEET_COLUMNS, rows_to_sheet_values


def test_rows_to_sheet_values_has_expected_columns():
    rows = [
        {
            "fetched_at": "2026-06-09T10:00:00+09:00",
            "genre_id": "100804",
            "genre_name": "インテリア・寝具・収納",
            "rank": 1,
            "previous_rank": 5,
            "rank_change": 4,
            "rising_score": 88.0,
            "candidate_score": 76.0,
            "item_name": "小型収納",
        }
    ]
    values = rows_to_sheet_values(rows)
    assert values[0] == SHEET_COLUMNS
    assert values[1][0] == "2026-06-09T10:00:00+09:00"
    assert values[1][8] == "小型収納"
    assert len(values[1]) == 25

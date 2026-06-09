from scoring import calculate_candidate_score, calculate_rank_change, calculate_rising_score


def test_rank_change_is_previous_minus_current():
    assert calculate_rank_change(80, 20) == 60
    assert calculate_rank_change(None, 20) is None


def test_rising_score_rewards_large_rank_jump():
    item = {
        "item_name": "冷感 コンパクト タオル",
        "price": 2500,
        "review_count": 120,
        "review_average": 4.5,
        "shipping_info": "送料無料",
    }
    assert calculate_rising_score(item, current_rank=20, previous_rank=120, genre_appearances=2) >= 70


def test_candidate_score_penalizes_food_and_risk():
    food_item = {
        "item_name": "健康食品 サプリ",
        "price": 3000,
        "review_count": 100,
        "review_average": 4.5,
        "shipping_info": "送料無料",
    }
    normal_item = {
        "item_name": "小型 軽量 収納ケース",
        "price": 3000,
        "review_count": 100,
        "review_average": 4.5,
        "shipping_info": "送料無料",
    }
    assert calculate_candidate_score(normal_item, 80) > calculate_candidate_score(food_item, 80)

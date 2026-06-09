from genre_filter import Genre, filter_non_food_genres, is_food_genre


def test_food_genre_is_excluded_by_id():
    assert is_food_genre(Genre("100227", "食品"), {"100227"})


def test_food_genre_is_excluded_by_keyword():
    assert is_food_genre(Genre("999", "健康食品"), set())


def test_non_food_parent_genres_remain():
    genres = [Genre("100227", "食品"), Genre("100804", "インテリア・寝具・収納")]
    assert filter_non_food_genres(genres, {"100227"}) == [Genre("100804", "インテリア・寝具・収納")]

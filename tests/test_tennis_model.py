import pandas as pd
from ao_predictor.tennis import build_ratings, expected_score, player_rating, predict_match


def sample_matches():
    return pd.DataFrame([
        {"tourney_date": pd.Timestamp("2024-01-01"), "winner_id": 1, "loser_id": 2, "surface": "Hard"},
        {"tourney_date": pd.Timestamp("2024-01-02"), "winner_id": 1, "loser_id": 3, "surface": "Clay"},
        {"tourney_date": pd.Timestamp("2024-01-03"), "winner_id": 2, "loser_id": 3, "surface": "Grass"},
    ])


def test_expected_score_is_symmetric():
    assert expected_score(1500, 1500) == 0.5
    assert abs(expected_score(1600, 1500) + expected_score(1500, 1600) - 1) < 1e-12


def test_surface_rating_is_shrunk_toward_overall():
    ratings = build_ratings(sample_matches())
    hard_rating = player_rating(1, ratings, "hard")
    overall = ratings["overall"][1]
    assert abs(hard_rating - overall) < abs(ratings["surfaces"]["hard"][1] - overall)


def test_prediction_probabilities_sum_to_one():
    ratings = build_ratings(sample_matches())
    result = predict_match(1, 2, ratings, "clay")
    assert 0 < result["player_a_win_probability"] < 1
    assert abs(result["player_a_win_probability"] + result["player_b_win_probability"] - 1) < 1e-12


def test_same_day_matches_are_scored_before_day_updates():
    data = pd.DataFrame([
        {"tourney_date": pd.Timestamp("2024-01-01"), "winner_id": 1, "loser_id": 2, "surface": "Hard"},
        {"tourney_date": pd.Timestamp("2024-01-01"), "winner_id": 2, "loser_id": 3, "surface": "Hard"},
    ])
    ratings = build_ratings(data)
    # The Elo updates are applied after processing the full date block.
    assert ratings["overall"][1] > 1500
    assert abs(ratings["overall"][2] - 1500) < 1e-9
    assert ratings["overall"][3] < 1500

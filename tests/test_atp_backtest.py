import pandas as pd
import pytest

from ao_predictor.atp_backtest import walk_forward_atp


def test_atp_backtest_is_chronological_and_scores_matches():
    matches = pd.DataFrame([
        {"tourney_date":"2024-01-01","winner_id":1,"loser_id":2,"surface":"Hard"},
        {"tourney_date":"2024-01-01","winner_id":1,"loser_id":3,"surface":"Hard"},
        {"tourney_date":"2024-01-02","winner_id":1,"loser_id":2,"surface":"Hard"},
    ])
    result = walk_forward_atp(matches)
    p = result["predictions"]["winner_probability"]
    assert p.iloc[0] == pytest.approx(0.5)
    assert p.iloc[1] == pytest.approx(0.5)
    assert p.iloc[2] > 0.5
    assert result["metrics"]["n"] == 3
    assert result["metrics"]["brier_score"] < result["metrics"]["baseline_brier_score"]


def test_atp_backtest_rejects_missing_columns():
    with pytest.raises(ValueError, match="Missing required columns"):
        walk_forward_atp(pd.DataFrame({"winner_id":[1]}))


def test_atp_backtest_rejects_empty_data():
    empty = pd.DataFrame(columns=["tourney_date","winner_id","loser_id","surface"])
    with pytest.raises(ValueError, match="No valid matches"):
        walk_forward_atp(empty)


def test_atp_backtest_rejects_invalid_surface_weight():
    sample = pd.DataFrame([{"tourney_date":"2024-01-01","winner_id":1,"loser_id":2,"surface":"Hard"}])
    with pytest.raises(ValueError, match="surface_weight"):
        walk_forward_atp(sample, surface_weight=1.5)

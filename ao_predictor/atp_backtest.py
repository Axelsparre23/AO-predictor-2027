"""Chronological ATP Elo backtest using player IDs and surface-aware ratings."""
from __future__ import annotations

from collections import defaultdict
import pandas as pd

from .backtest import classification_metrics
from .tennis import DEFAULT_K, INITIAL_ELO, SURFACES, expected_score


def walk_forward_atp(matches: pd.DataFrame, k_factor: float = DEFAULT_K,
                     surface_weight: float = 0.45, shrinkage: float = 25.0) -> dict:
    """Predict each match using ratings from strictly earlier dates.

    All matches sharing a tournament date are predicted before any result from
    that date updates ratings. Returns winner-oriented probabilities and
    standard proper scoring metrics. This is a historical model test, not a
    market comparison.
    """
    required = {"tourney_date", "winner_id", "loser_id", "surface"}
    missing = required.difference(matches.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")
    if k_factor <= 0 or shrinkage <= 0:
        raise ValueError("k_factor and shrinkage must be positive.")
    if not 0 <= surface_weight <= 1:
        raise ValueError("surface_weight must be between 0 and 1.")

    data = matches.copy()
    data["tourney_date"] = pd.to_datetime(data["tourney_date"], errors="coerce")
    data["winner_id"] = pd.to_numeric(data["winner_id"], errors="coerce")
    data["loser_id"] = pd.to_numeric(data["loser_id"], errors="coerce")
    data = data.dropna(subset=["tourney_date", "winner_id", "loser_id"])
    data = data.sort_values("tourney_date", kind="stable")
    if data.empty:
        raise ValueError("No valid matches available for backtesting.")

    overall = defaultdict(lambda: INITIAL_ELO)
    surface_ratings = {s: defaultdict(lambda: INITIAL_ELO) for s in SURFACES}
    surface_counts = defaultdict(int)
    predictions = []

    for match_date, day in data.groupby("tourney_date", sort=True):
        overall_delta = defaultdict(float)
        surface_delta = {s: defaultdict(float) for s in SURFACES}
        count_delta = defaultdict(int)

        for row in day.itertuples(index=False):
            winner, loser = int(row.winner_id), int(row.loser_id)
            surface = str(row.surface).lower()
            def rating(player):
                base = overall[player]
                if surface not in SURFACES:
                    return base
                n = surface_counts[(player, surface)]
                weight = surface_weight * n / (n + shrinkage)
                return (1 - weight) * base + weight * surface_ratings[surface][player]

            p_winner = expected_score(rating(winner), rating(loser))
            predictions.append({
                "tourney_date": match_date,
                "winner_id": winner,
                "loser_id": loser,
                "surface": surface,
                "winner_probability": p_winner,
                "outcome": 1,
                "favorite_correct": p_winner >= 0.5,
            })

            p_overall = expected_score(overall[winner], overall[loser])
            change = k_factor * (1 - p_overall)
            overall_delta[winner] += change
            overall_delta[loser] -= change
            if surface in SURFACES:
                p_surface = expected_score(surface_ratings[surface][winner],
                                            surface_ratings[surface][loser])
                surface_change = k_factor * (1 - p_surface)
                surface_delta[surface][winner] += surface_change
                surface_delta[surface][loser] -= surface_change
                count_delta[(winner, surface)] += 1
                count_delta[(loser, surface)] += 1

        for player, delta in overall_delta.items():
            overall[player] += delta
        for surface in SURFACES:
            for player, delta in surface_delta[surface].items():
                surface_ratings[surface][player] += delta
        for key, delta in count_delta.items():
            surface_counts[key] += delta

    result = pd.DataFrame(predictions)
    metrics = classification_metrics(result["winner_probability"], result["outcome"])
    metrics.update({
        "winner_pick_accuracy": float(result["favorite_correct"].mean()),
        "date_start": result["tourney_date"].min().date().isoformat(),
        "date_end": result["tourney_date"].max().date().isoformat(),
        "baseline_brier_score": 0.25,
        "baseline_log_loss": 0.6931471805599453,
        "baseline_winner_pick_accuracy": 0.5,
    })
    return {"metrics": metrics, "predictions": result}

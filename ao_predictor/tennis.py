"""ATP singles ratings and pre-match win probabilities."""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path
import pandas as pd

INITIAL_ELO = 1500.0
DEFAULT_K = 32.0
SURFACES = {"hard", "clay", "grass", "carpet"}


def expected_score(rating_a: float, rating_b: float) -> float:
    return 1.0 / (1.0 + 10.0 ** ((rating_b - rating_a) / 400.0))


def load_atp_matches(data_dir: str | Path) -> pd.DataFrame:
    paths = sorted(Path(data_dir).glob("atp_matches_*.csv"))
    if not paths:
        raise FileNotFoundError(f"No ATP match files found in {data_dir}. Run scripts/download_data.py.")
    frames = []
    required = {"tourney_date", "winner_id", "loser_id", "winner_name", "loser_name", "surface"}
    for path in paths:
        frame = pd.read_csv(path, low_memory=False)
        missing = required.difference(frame.columns)
        if missing:
            raise ValueError(f"{path.name} missing columns: {sorted(missing)}")
        frame["tourney_date"] = pd.to_datetime(frame["tourney_date"].astype(str), format="%Y%m%d", errors="coerce")
        frames.append(frame)
    data = pd.concat(frames, ignore_index=True)
    data = data.dropna(subset=["tourney_date", "winner_id", "loser_id", "winner_name", "loser_name"])
    data["winner_id"] = pd.to_numeric(data["winner_id"], errors="coerce")
    data["loser_id"] = pd.to_numeric(data["loser_id"], errors="coerce")
    data = data.dropna(subset=["winner_id", "loser_id"])
    data["surface"] = data["surface"].fillna("Unknown").astype(str).str.lower()
    return data.sort_values(["tourney_date"], kind="stable").reset_index(drop=True)


def load_top100(data_dir: str | Path, matches: pd.DataFrame) -> pd.DataFrame:
    path = Path(data_dir) / "atp_rankings_20s.csv"
    if not path.exists():
        raise FileNotFoundError(f"Missing {path.name}. Run scripts/download_data.py --rankings.")
    rankings = pd.read_csv(path, low_memory=False)
    required = {"ranking_date", "rank", "player"}
    missing = required.difference(rankings.columns)
    if missing:
        raise ValueError(f"{path.name} missing columns: {sorted(missing)}")
    rankings["ranking_date"] = pd.to_datetime(rankings["ranking_date"].astype(str), format="%Y%m%d", errors="coerce")
    rankings["rank"] = pd.to_numeric(rankings["rank"], errors="coerce")
    rankings["player"] = pd.to_numeric(rankings["player"], errors="coerce")
    latest_date = rankings["ranking_date"].max()
    current = rankings.loc[(rankings["ranking_date"] == latest_date) & rankings["rank"].between(1, 100)].copy()
    id_names = pd.concat([
        matches[["winner_id", "winner_name"]].rename(columns={"winner_id": "player", "winner_name": "name"}),
        matches[["loser_id", "loser_name"]].rename(columns={"loser_id": "player", "loser_name": "name"}),
    ]).dropna().drop_duplicates("player", keep="last")
    current = current.merge(id_names, on="player", how="left").dropna(subset=["name"])
    return current.sort_values("rank").drop_duplicates("player").reset_index(drop=True)


def build_ratings(matches: pd.DataFrame, k_factor: float = DEFAULT_K):
    """Build overall and surface Elo. Same-day matches use pre-day ratings."""
    overall = defaultdict(lambda: INITIAL_ELO)
    surface_ratings = {s: defaultdict(lambda: INITIAL_ELO) for s in SURFACES}
    surface_counts = defaultdict(int)
    ordered = matches.sort_values("tourney_date", kind="stable")
    for _, day in ordered.groupby("tourney_date", sort=True):
        overall_delta = defaultdict(float)
        surface_delta = {s: defaultdict(float) for s in SURFACES}
        count_delta = defaultdict(int)
        for row in day.itertuples(index=False):
            winner, loser = int(row.winner_id), int(row.loser_id)
            p = expected_score(overall[winner], overall[loser])
            change = k_factor * (1.0 - p)
            overall_delta[winner] += change
            overall_delta[loser] -= change
            surface = str(row.surface).lower()
            if surface in SURFACES:
                ps = expected_score(surface_ratings[surface][winner], surface_ratings[surface][loser])
                cs = k_factor * (1.0 - ps)
                surface_delta[surface][winner] += cs
                surface_delta[surface][loser] -= cs
                count_delta[(winner, surface)] += 1
                count_delta[(loser, surface)] += 1
        for player, delta in overall_delta.items():
            overall[player] += delta
        for surface in SURFACES:
            for player, delta in surface_delta[surface].items():
                surface_ratings[surface][player] += delta
        for key, delta in count_delta.items():
            surface_counts[key] += delta
    return {"overall": overall, "surfaces": surface_ratings, "surface_counts": surface_counts}


def player_rating(player_id: int, ratings, surface: str) -> float:
    overall = ratings["overall"][int(player_id)]
    surface = str(surface).lower()
    if surface not in SURFACES:
        return overall
    n = ratings["surface_counts"][(int(player_id), surface)]
    # Surface rating is shrunk toward overall until a meaningful sample exists.
    weight = 0.45 * n / (n + 25.0)
    specific = ratings["surfaces"][surface][int(player_id)]
    return (1.0 - weight) * overall + weight * specific


def predict_match(player_a_id: int, player_b_id: int, ratings, surface: str = "hard") -> dict:
    ra = player_rating(player_a_id, ratings, surface)
    rb = player_rating(player_b_id, ratings, surface)
    pa = expected_score(ra, rb)
    return {
        "player_a_rating": round(ra, 1),
        "player_b_rating": round(rb, 1),
        "player_a_win_probability": float(pa),
        "player_b_win_probability": float(1.0 - pa),
        "surface": str(surface).title(),
    }

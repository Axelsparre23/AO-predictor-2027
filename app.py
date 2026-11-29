from pathlib import Path
import streamlit as st
import pandas as pd

from ao_predictor.tennis import load_atp_matches, load_top100, build_ratings, predict_match

st.set_page_config(page_title="ATP Top 100 Predictor", page_icon="🎾", layout="wide")
st.title("ATP Top 100 Predictor")
st.caption("Men's singles · Surface-aware Elo prototype · Pre-match probabilities only")
DATA_DIR = Path("data/raw")

try:
    matches = load_atp_matches(DATA_DIR)
    top100 = load_top100(DATA_DIR, matches)
    ratings = build_ratings(matches)
    latest_match = matches["tourney_date"].max()
    ranking_date = pd.to_datetime(top100["ranking_date"].max()).date()
    a, b, c = st.columns(3)
    a.metric("Historical ATP matches", f"{len(matches):,}")
    b.metric("Players in current top 100", f"{len(top100):,}")
    c.metric("Latest match data", latest_match.date().isoformat())
    st.caption(f"Ranking snapshot: {ranking_date}. The ranking file is updated when the data download script is rerun.")

    st.subheader("Head-to-head prediction")
    player_names = top100.sort_values("rank")["name"].tolist()
    name_to_row = top100.set_index("name")
    col1, col2 = st.columns(2)
    default_a = player_names[0] if player_names else None
    default_b = player_names[1] if len(player_names) > 1 else default_a
    player_a = col1.selectbox("Player A", player_names, index=player_names.index(default_a) if default_a else 0)
    player_b = col2.selectbox("Player B", player_names, index=player_names.index(default_b) if default_b else 0)
    surface = st.selectbox("Court surface", ["Hard", "Clay", "Grass", "Carpet"])
    best_of = st.radio("Match format", [3, 5], horizontal=True, format_func=lambda n: f"Best of {n}")
    if player_a == player_b:
        st.warning("Select two different players.")
    else:
        pa = name_to_row.loc[player_a]
        pb = name_to_row.loc[player_b]
        result = predict_match(int(pa["player"]), int(pb["player"]), ratings, surface.lower())
        left, right = st.columns(2)
        left.metric(player_a, f"{result['player_a_win_probability']:.1%}", f"Rating {result['player_a_rating']:.0f}")
        right.metric(player_b, f"{result['player_b_win_probability']:.1%}", f"Rating {result['player_b_rating']:.0f}")
        st.caption(f"Surface: {surface} · Best of {best_of}. Match format is recorded as context but is not yet a separately calibrated model input.")
        st.progress(result["player_a_win_probability"])
        st.caption("Model: overall Elo blended with surface-specific Elo. Probabilities are experimental and not calibrated.")
    st.divider()
    st.subheader("Current ATP top 100")
    display = top100[["rank", "name", "points"]].rename(columns={"rank":"Rank","name":"Player","points":"ATP points"})
    st.dataframe(display, use_container_width=True, hide_index=True)
except FileNotFoundError as exc:
    st.warning(str(exc))
    st.code("python scripts/download_data.py --years 2010 2011 2012 2013 2014 2015 2016 2017 2018 2019 2020 2021 2022 2023 2024 2025 2026 --rankings")
except Exception as exc:
    st.error(f"Could not load the ATP model data: {exc}")

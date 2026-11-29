# ATP Top 100 Predictor

A dedicated ATP men's singles prediction project. The previous football-model direction is discontinued; this repository now focuses on individual ATP players and pre-match win probabilities.

## Scope

- ATP singles only.
- Current top 100 based on the latest weekly ATP ranking snapshot in the downloaded ranking dataset.
- Head-to-head predictions between top-100 players.
- Overall Elo blended with surface-specific Elo for hard, clay, grass and carpet.
- Ranking snapshot date and historical match-data coverage displayed in the app.
- Strictly pre-match ratings: all matches on the same date are predicted from ratings available before that date.

## Model status

This is a baseline research model, not a validated forecasting product. The initial probability is based on Elo. The selected best-of-three or best-of-five format is shown as context but is not yet calibrated into the probability. Serve/return strength, recent form, workload, injury status and bookmaker closing odds are not yet integrated.

Do not interpret the outputs as betting advice. No player, ranking or match result is fabricated by the application; missing data is reported.

## Data

Historical match results and weekly ranking snapshots are downloaded from the public Jeff Sackmann ATP datasets:
- Match results: https://github.com/JeffSackmann/tennis_atp
- Ranking history: https://github.com/JeffSackmann/tennis_atp/blob/master/atp_rankings_20s.csv

Review the source repository's licence and terms before redistribution or commercial use. The data source is community-maintained and is not an official ATP API.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python scripts/download_data.py --years 2010 2011 2012 2013 2014 2015 2016 2017 2018 2019 2020 2021 2022 2023 2024 2025 2026 --rankings
streamlit run app.py
```

On Windows, activate the virtual environment with `.venv\\Scripts\\activate`.

Run tests:

```bash
pytest
```

## Next research milestones

1. Verify match and ranking data coverage, IDs and date freshness.
2. Build chronological walk-forward evaluation against no-vig closing odds on identical matches.
3. Add serve/return statistics with sample-size shrinkage.
4. Add recent-form and rest/load features only if they improve out-of-sample scores.
5. Calibrate probabilities separately by match format and surface if supported by sufficient data.
6. Add a live fixture feed only after the offline model is reliable.

Report sample size, Brier score, log loss, calibration and confidence intervals. Passing unit tests proves code behavior, not predictive performance.

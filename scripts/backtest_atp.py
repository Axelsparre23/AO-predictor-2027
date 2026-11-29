from pathlib import Path
import json
import pandas as pd

from ao_predictor.tennis import load_atp_matches
from ao_predictor.atp_backtest import walk_forward_atp

matches = load_atp_matches(Path("data/raw"))
result = walk_forward_atp(matches)
print(json.dumps(result["metrics"], indent=2))
output = Path("reports")
output.mkdir(exist_ok=True)
result["predictions"].to_csv(output / "atp_walk_forward_predictions.csv", index=False)
(output / "atp_walk_forward_metrics.json").write_text(json.dumps(result["metrics"], indent=2))
print(f"Saved predictions and metrics to {output}/")

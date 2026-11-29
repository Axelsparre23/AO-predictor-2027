"""Download Jeff Sackmann ATP match results and ranking history."""
from __future__ import annotations
import argparse
import csv
import json
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE = "https://raw.githubusercontent.com/JeffSackmann/tennis_atp/master/{}"
MATCH_REQUIRED = {"tourney_date", "winner_id", "loser_id", "winner_name", "loser_name", "surface"}
RANKING_FILE = "atp_rankings_20s.csv"


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "ATP-Top100-Predictor/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            return response.read()
    except (urllib.error.HTTPError, urllib.error.URLError) as exc:
        raise RuntimeError(f"Download failed for {url}: {exc}") from exc


def validate_csv(raw: bytes, required: set[str], filename: str) -> None:
    text = raw.decode("utf-8-sig")
    reader = csv.DictReader(text.splitlines())
    if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
        raise ValueError(f"{filename} does not contain expected columns: {sorted(required)}")
    if not any(True for _ in reader):
        raise ValueError(f"{filename} is empty; refusing to save it")


def save(raw: bytes, filename: str, output: Path, manifest: dict) -> None:
    destination = output / filename
    temporary = destination.with_suffix(destination.suffix + ".part")
    temporary.write_bytes(raw)
    temporary.replace(destination)
    manifest[filename] = {
        "source": BASE.format(filename),
        "downloaded_at_utc": datetime.now(timezone.utc).isoformat(),
        "bytes": len(raw),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--years", nargs="+", type=int, default=list(range(2010, 2027)))
    parser.add_argument("--output", type=Path, default=Path("data/raw"))
    parser.add_argument("--rankings", action="store_true", help="Download the weekly ATP ranking history (2020s).")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    manifest_path = args.output / "download_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
    failures = []
    for year in args.years:
        filename = f"atp_matches_{year}.csv"
        try:
            raw = fetch(BASE.format(filename))
            validate_csv(raw, MATCH_REQUIRED, filename)
            save(raw, filename, args.output, manifest)
            print(f"Downloaded {filename} ({len(raw):,} bytes)")
        except Exception as exc:
            failures.append((filename, str(exc)))
            print(f"FAILED {filename}: {exc}")
    if args.rankings:
        try:
            raw = fetch(BASE.format(RANKING_FILE))
            validate_csv(raw, {"ranking_date", "rank", "player"}, RANKING_FILE)
            save(raw, RANKING_FILE, args.output, manifest)
            print(f"Downloaded {RANKING_FILE} ({len(raw):,} bytes)")
        except Exception as exc:
            failures.append((RANKING_FILE, str(exc)))
            print(f"FAILED {RANKING_FILE}: {exc}")
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    if failures:
        raise SystemExit(f"{len(failures)} download(s) failed. See messages above; successful files were retained.")

if __name__ == "__main__":
    main()

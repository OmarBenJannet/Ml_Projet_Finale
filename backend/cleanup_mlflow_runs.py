"""Keep only the 4 latest page runs in MLflow experiment.

This marks extra runs as deleted (reversible in MLflow UI).

Usage:
  python cleanup_mlflow_runs.py --yes

Optional:
  python cleanup_mlflow_runs.py --tracking-uri http://127.0.0.1:5001 --experiment "ML PI" --yes
"""

from __future__ import annotations

import argparse
import sys
from typing import Iterable

import mlflow
from mlflow.tracking import MlflowClient


TARGET_RUN_NAMES = (
    "Classification_Diagnostic",
    "Clustering_Positionnement",
    "Regression_Simulation",
    "TimeSeries_Alertes",
)


def _pick_latest_run_ids(runs_df, target_names: Iterable[str]) -> dict[str, str]:
    picked: dict[str, str] = {}
    for _, row in runs_df.iterrows():
        name = row.get("tags.mlflow.runName")
        rid = row.get("run_id")
        if not name or not rid:
            continue
        if name in target_names and name not in picked:
            picked[str(name)] = str(rid)
            if len(picked) == len(tuple(target_names)):
                break
    return picked


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tracking-uri", default="http://127.0.0.1:5001")
    ap.add_argument("--experiment", default="ML PI")
    ap.add_argument("--yes", action="store_true", help="Apply deletions (otherwise dry-run)")
    args = ap.parse_args()

    mlflow.set_tracking_uri(args.tracking_uri)

    exp = mlflow.get_experiment_by_name(args.experiment)
    if exp is None:
        print(f"Experiment not found: {args.experiment}", file=sys.stderr)
        return 2

    runs = mlflow.search_runs([exp.experiment_id], order_by=["attributes.start_time DESC"])
    if runs is None or len(runs) == 0:
        print("No runs found.")
        return 0

    picked = _pick_latest_run_ids(runs, TARGET_RUN_NAMES)
    missing = [n for n in TARGET_RUN_NAMES if n not in picked]
    if missing:
        print(
            "Refusing to delete because these run names are missing: " + ", ".join(missing),
            file=sys.stderr,
        )
        print("Run-name distribution:")
        print(runs["tags.mlflow.runName"].value_counts().to_string())
        return 3

    keep_ids = set(picked.values())
    to_delete = [str(rid) for rid in runs["run_id"].tolist() if str(rid) not in keep_ids]

    print(f"Experiment: {args.experiment} ({exp.experiment_id})")
    print("Keeping (latest per page):")
    for name in TARGET_RUN_NAMES:
        print(f"  {name}: {picked[name]}")
    print(f"Runs total: {len(runs)}")
    print(f"Would delete: {len(to_delete)}")

    if not args.yes:
        print("Dry-run only. Re-run with --yes to apply.")
        return 0

    client = MlflowClient()
    deleted = 0
    for rid in to_delete:
        client.delete_run(rid)
        deleted += 1

    print(f"Deleted (marked): {deleted}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

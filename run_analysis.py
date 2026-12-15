#!/usr/bin/env python3
"""
Run the complete NovaCart analytics workflow.

Usage:
    python run_analysis.py
    python run_analysis.py --include-sql

The workflow executes:
1. Raw-data quality audit
2. Data cleaning and validation
3. Exploratory analysis and CSV report exports
4. Optional SQLite database rebuild
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent

WORKFLOW = [
    ("01 — Data quality audit", PROJECT_ROOT / "scripts" / "01_data_quality.py"),
    ("02 — Data cleaning and validation", PROJECT_ROOT / "scripts" / "02_data_cleaning.py"),
    ("03 — Exploratory analysis and report exports", PROJECT_ROOT / "scripts" / "03_exploratory_analysis.py"),
]


def run_step(label: str, script_path: Path) -> None:
    """Run one workflow script and stop immediately if it fails."""
    if not script_path.is_file():
        raise FileNotFoundError(f"Required workflow script was not found: {script_path}")

    print("\n" + "=" * 78, flush=True)
    print(label, flush=True)
    print("=" * 78, flush=True)

    subprocess.run(
        [sys.executable, str(script_path)],
        cwd=PROJECT_ROOT,
        check=True,
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run the NovaCart E-Commerce Analytics Python workflow."
    )
    parser.add_argument(
        "--include-sql",
        action="store_true",
        help="Also rebuild sql/novacart.db after the Python analysis completes.",
    )
    args = parser.parse_args()

    try:
        for label, script_path in WORKFLOW:
            run_step(label, script_path)

        if args.include_sql:
            run_step(
                "04 — Rebuild SQLite database",
                PROJECT_ROOT / "sql" / "create_database.py",
            )

    except FileNotFoundError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    except subprocess.CalledProcessError as exc:
        print(
            f"ERROR: Workflow stopped because {Path(exc.cmd[-1]).name} "
            f"exited with status {exc.returncode}.",
            file=sys.stderr,
        )
        return exc.returncode or 1

    print("\nNovaCart workflow completed successfully.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

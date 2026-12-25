"""Run from the project root with Python 3.12."""

import argparse
from pathlib import Path
from src.build import DB, DATA, ZIP, build, duckdb
from src.analysis import economics, experiment, forecast
from src.verify import check
from src.report import render

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--zip", type=Path, default=DATA / ZIP)
    args = parser.parse_args()
    build(args.zip)
    print("Built DuckDB and reconciled the source ledger")
    with duckdb.connect(str(DB), read_only=True) as db:
        economics(db)
        experiment(db)
        forecast(db)
        check(db, args.zip)
    print("All 12 SQL results match independent pandas calculations")
    render()
    print("Reports generated")

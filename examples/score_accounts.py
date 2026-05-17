"""
Example: score accounts from a CSV file and print the risk report.

Usage:
  python examples/score_accounts.py
  python examples/score_accounts.py --csv output.csv
  python examples/score_accounts.py --json output.json
  python examples/score_accounts.py --breakdown
"""

import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from health_os import score_accounts
from health_os.report import print_report, to_csv, to_json


def load_csv(path: str) -> list:
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        accounts = []
        for row in reader:
            # Coerce numeric fields
            for field in ["meeting_quality_avg_30d"]:
                if row.get(field):
                    row[field] = float(row[field])
            for field in ["low_value_streak", "key_contacts_count",
                          "oldest_open_item_days", "total_open_items"]:
                if row.get(field):
                    row[field] = int(row[field])
            accounts.append(row)
    return accounts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Score customer churn risk from a CSV file.")
    parser.add_argument("--input", default="data/sample_accounts.csv", help="Path to input CSV")
    parser.add_argument("--csv",   default=None, help="Export results to CSV")
    parser.add_argument("--json",  default=None, help="Export results to JSON")
    parser.add_argument("--breakdown", action="store_true", help="Show per-signal breakdown")
    args = parser.parse_args()

    accounts = load_csv(args.input)
    scored   = score_accounts(accounts)

    print_report(scored, show_breakdown=args.breakdown)

    if args.csv:
        to_csv(scored, args.csv)
    if args.json:
        to_json(scored, args.json)

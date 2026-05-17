"""
Output formatting: console report, CSV export, and JSON export.
"""

import csv
import json
import sys
from typing import List

from .scorer import ScoredAccount
from .tiers import TIERS

TIER_COLORS = {
    "Low":      "\033[92m",   # green
    "Watch":    "\033[93m",   # yellow
    "Elevated": "\033[33m",   # orange-ish
    "High":     "\033[91m",   # red
    "Critical": "\033[95m",   # magenta/purple
}
RESET = "\033[0m"
BOLD  = "\033[1m"


def print_report(scored: List[ScoredAccount], show_breakdown: bool = False) -> None:
    """Print a formatted churn risk report to stdout."""
    total = len(scored)
    critical = sum(1 for s in scored if s.tier.name == "Critical")
    high     = sum(1 for s in scored if s.tier.name == "High")

    print(f"\n{BOLD}{'='*60}{RESET}")
    print(f"{BOLD}  CHURN RISK SCAN — {scored[0].scored_at if scored else 'N/A'}{RESET}")
    print(f"{'='*60}")
    print(f"  {total} accounts scored   |   {BOLD}{critical} Critical{RESET}   |   {high} High")
    print(f"{'='*60}\n")

    for s in scored:
        color = TIER_COLORS.get(s.tier.name, "")
        bar_filled = int(s.composite_score / 2)
        bar = "█" * bar_filled + "░" * (50 - bar_filled)
        print(f"  {BOLD}{s.account_name:<30}{RESET} "
              f"{color}{s.tier.name:<10}{RESET} "
              f"{BOLD}{s.composite_score:>3}/100{RESET}")
        print(f"  [{bar}]")
        if s.top_drivers:
            drivers = ", ".join(s.top_drivers)
            print(f"  Top drivers: {drivers}")
        if s.recommended_action:
            print(f"  Action: {s.recommended_action}")
        if show_breakdown:
            for signal, pts in s.signal_breakdown.items():
                if pts > 0:
                    print(f"    {signal:<28} {pts:>2} pts")
        print()

    print(f"{'='*60}\n")


def to_csv(scored: List[ScoredAccount], path: str) -> None:
    """Export scored accounts to a CSV file."""
    if not scored:
        return
    rows = [s.as_dict() for s in scored]
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"Exported {len(rows)} accounts to {path}")


def to_json(scored: List[ScoredAccount], path: str) -> None:
    """Export scored accounts to a JSON file."""
    rows = [s.as_dict() for s in scored]
    with open(path, "w") as f:
        json.dump(rows, f, indent=2, default=str)
    print(f"Exported {len(rows)} accounts to {path}")

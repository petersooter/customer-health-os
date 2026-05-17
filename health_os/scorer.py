"""
Core scoring engine. Accepts a dict or row of account data,
computes each signal independently, and returns a ScoredAccount.
"""

from dataclasses import dataclass, field
from datetime import date
from typing import Dict, Optional

from .signals import (
    SIGNALS,
    score_renewal_proximity,
    score_k_trajectory,
    score_meeting_quality,
    score_interaction_staleness,
    score_champion_risk,
    score_action_item_health,
    score_health_signal,
)
from .tiers import Tier, classify


@dataclass
class ScoredAccount:
    account_name: str
    composite_score: int
    tier: Tier
    signal_breakdown: Dict[str, int]
    top_drivers: list
    recommended_action: Optional[str]
    scored_at: date = field(default_factory=date.today)

    def as_dict(self) -> dict:
        return {
            "account_name":    self.account_name,
            "composite_score": self.composite_score,
            "tier":            self.tier.name,
            "auto_action":     self.tier.auto_action,
            **{f"signal_{k}": v for k, v in self.signal_breakdown.items()},
            "top_drivers":     ", ".join(self.top_drivers),
            "scored_at":       str(self.scored_at),
        }


def score_account(account: dict, today: Optional[date] = None) -> ScoredAccount:
    """
    Score a single account.

    Expected keys in `account` dict:
      account_name            str
      contract_expires        str (ISO date, e.g. "2026-09-30")
      k_trajectory            str ("accelerating" | "stalling" | "neutral" | "implemented")
      meeting_quality_trend   str ("up" | "down" | "stable")
      meeting_quality_avg_30d float
      low_value_streak        int
      last_interaction        str (ISO date)
      champion_engagement     str ("active" | "passive" | "lost" | "none")
      key_contacts_count      int
      oldest_open_item_days   int
      total_open_items        int
      health                  str ("green" | "yellow" | "red" | "black")
    """
    today = today or date.today()

    breakdown = {
        "renewal_proximity":   score_renewal_proximity(account.get("contract_expires"), today),
        "k_trajectory":        score_k_trajectory(account.get("k_trajectory")),
        "meeting_quality":     score_meeting_quality(
                                   account.get("meeting_quality_trend"),
                                   account.get("meeting_quality_avg_30d"),
                                   account.get("low_value_streak"),
                               ),
        "interaction_staleness": score_interaction_staleness(account.get("last_interaction"), today),
        "champion_risk":       score_champion_risk(
                                   account.get("champion_engagement"),
                                   account.get("key_contacts_count"),
                               ),
        "action_item_health":  score_action_item_health(
                                   account.get("oldest_open_item_days"),
                                   account.get("total_open_items"),
                               ),
        "health_signal":       score_health_signal(account.get("health")),
    }

    composite = sum(breakdown.values())

    # Top 3 contributing signals
    top_drivers = sorted(breakdown, key=lambda k: breakdown[k], reverse=True)[:3]
    top_drivers = [d for d in top_drivers if breakdown[d] > 0]

    tier = classify(composite)

    return ScoredAccount(
        account_name=account.get("account_name", "Unknown"),
        composite_score=composite,
        tier=tier,
        signal_breakdown=breakdown,
        top_drivers=top_drivers,
        recommended_action=tier.auto_action,
        scored_at=today,
    )


def score_accounts(accounts: list, today: Optional[date] = None) -> list:
    """Score a list of account dicts. Returns ScoredAccount list sorted by risk (highest first)."""
    scored = [score_account(a, today) for a in accounts]
    return sorted(scored, key=lambda s: s.composite_score, reverse=True)

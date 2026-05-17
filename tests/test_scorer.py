"""Tests for the customer-health-os scoring engine."""

import sys
from pathlib import Path
from datetime import date

sys.path.insert(0, str(Path(__file__).parent.parent))

from health_os import score_account, score_accounts
from health_os.signals import (
    score_renewal_proximity,
    score_k_trajectory,
    score_meeting_quality,
    score_interaction_staleness,
    score_champion_risk,
    score_action_item_health,
    score_health_signal,
)
from health_os.tiers import classify


TODAY = date(2026, 5, 17)

# ── Signal tests ─────────────────────────────────────────────────────────────

def test_renewal_proximity_critical():
    assert score_renewal_proximity("2026-05-25", TODAY) == 25

def test_renewal_proximity_safe():
    assert score_renewal_proximity("2027-05-17", TODAY) == 0

def test_renewal_proximity_expired():
    assert score_renewal_proximity("2025-01-01", TODAY) == 25

def test_renewal_proximity_missing():
    assert score_renewal_proximity(None, TODAY) == 0

def test_k_trajectory_stalling():
    assert score_k_trajectory("stalling") == 20

def test_k_trajectory_accelerating():
    assert score_k_trajectory("accelerating") == 0

def test_k_trajectory_implemented():
    assert score_k_trajectory("implemented") == 0

def test_meeting_quality_bad():
    score = score_meeting_quality("down", 3.5, 3)
    assert score == 15  # maxed out

def test_meeting_quality_good():
    score = score_meeting_quality("up", 8.0, 0)
    assert score == 0

def test_interaction_staleness_over_30():
    assert score_interaction_staleness("2026-04-01", TODAY) == 15

def test_interaction_staleness_recent():
    assert score_interaction_staleness("2026-05-15", TODAY) == 0

def test_champion_risk_lost():
    assert score_champion_risk("lost", 1) == 10  # capped

def test_champion_risk_active_many_contacts():
    assert score_champion_risk("active", 5) == 0

def test_action_item_health_old():
    assert score_action_item_health(45, 12) == 10  # capped

def test_action_item_health_clean():
    assert score_action_item_health(2, 1) == 0

def test_health_signal_red():
    assert score_health_signal("red") == 5

def test_health_signal_green():
    assert score_health_signal("green") == 0

# ── Composite tests ───────────────────────────────────────────────────────────

def test_high_risk_account():
    account = {
        "account_name": "At-Risk Co",
        "contract_expires": "2026-06-01",
        "k_trajectory": "stalling",
        "meeting_quality_trend": "down",
        "meeting_quality_avg_30d": 3.0,
        "low_value_streak": 3,
        "last_interaction": "2026-04-10",
        "champion_engagement": "lost",
        "key_contacts_count": 1,
        "oldest_open_item_days": 40,
        "total_open_items": 12,
        "health": "red",
    }
    result = score_account(account, TODAY)
    assert result.composite_score > 60
    assert result.tier.name in ("High", "Critical")

def test_healthy_account():
    account = {
        "account_name": "Healthy Co",
        "contract_expires": "2027-05-01",
        "k_trajectory": "accelerating",
        "meeting_quality_trend": "up",
        "meeting_quality_avg_30d": 8.5,
        "low_value_streak": 0,
        "last_interaction": "2026-05-16",
        "champion_engagement": "active",
        "key_contacts_count": 4,
        "oldest_open_item_days": 2,
        "total_open_items": 1,
        "health": "green",
    }
    result = score_account(account, TODAY)
    assert result.composite_score <= 25
    assert result.tier.name == "Low"

def test_sort_order():
    accounts = [
        {"account_name": "A", "health": "green", "contract_expires": "2027-01-01",
         "k_trajectory": "accelerating", "champion_engagement": "active",
         "last_interaction": "2026-05-16"},
        {"account_name": "B", "health": "red", "contract_expires": "2026-05-20",
         "k_trajectory": "stalling", "champion_engagement": "lost",
         "last_interaction": "2026-04-01"},
    ]
    scored = score_accounts(accounts, TODAY)
    assert scored[0].account_name == "B"  # highest risk first

def test_tier_classification():
    assert classify(10).name == "Low"
    assert classify(35).name == "Watch"
    assert classify(55).name == "Elevated"
    assert classify(70).name == "High"
    assert classify(90).name == "Critical"


if __name__ == "__main__":
    tests = [v for k, v in globals().items() if k.startswith("test_")]
    passed = failed = 0
    for t in tests:
        try:
            t()
            print(f"  PASS  {t.__name__}")
            passed += 1
        except AssertionError as e:
            print(f"  FAIL  {t.__name__}  {e}")
            failed += 1
    print(f"\n{passed} passed, {failed} failed")

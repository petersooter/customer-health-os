"""
Signal definitions, weights, and computation logic for the 7-signal churn scoring model.
Each signal returns a score between 0 and its max_points value.
"""

from datetime import date, timedelta
from typing import Optional


MAX_SCORE = 100

SIGNALS = {
    "renewal_proximity": {"max_points": 25, "description": "How close is the contract renewal date"},
    "k_trajectory":      {"max_points": 20, "description": "Implementation trajectory (accelerating vs stalling)"},
    "meeting_quality":   {"max_points": 15, "description": "Trend in customer meeting quality scores"},
    "interaction_staleness": {"max_points": 15, "description": "Days since last meaningful customer interaction"},
    "champion_risk":     {"max_points": 10, "description": "Champion engagement level and stakeholder depth"},
    "action_item_health":{"max_points": 10, "description": "Age and volume of open action items"},
    "health_signal":     {"max_points":  5, "description": "Current health field from account record"},
}


def score_renewal_proximity(contract_expires: Optional[str], today: Optional[date] = None) -> int:
    """
    Score based on days until contract expiry.

    Points:
      <= 30 days  -> 25 (critical)
      <= 60 days  -> 20
      <= 90 days  -> 14
      <= 120 days -> 8
      <= 180 days -> 3
      > 180 days  -> 0
    """
    if not contract_expires:
        return 0
    today = today or date.today()
    try:
        expiry = date.fromisoformat(str(contract_expires))
    except ValueError:
        return 0
    days_out = (expiry - today).days
    if days_out < 0:
        return 25  # Already expired
    if days_out <= 30:
        return 25
    if days_out <= 60:
        return 20
    if days_out <= 90:
        return 14
    if days_out <= 120:
        return 8
    if days_out <= 180:
        return 3
    return 0


def score_k_trajectory(k_trajectory: Optional[str]) -> int:
    """
    Score based on implementation trajectory classification.

    Points:
      stalling     -> 20
      neutral      -> 8
      accelerating -> 0
      implemented  -> 0
      unknown      -> 5
    """
    mapping = {
        "stalling":     20,
        "neutral":       8,
        "accelerating":  0,
        "implemented":   0,
    }
    return mapping.get(str(k_trajectory).lower(), 5) if k_trajectory else 5


def score_meeting_quality(
    trend: Optional[str],
    avg_30d: Optional[float],
    low_value_streak: Optional[int],
) -> int:
    """
    Score based on meeting quality trend, rolling average, and consecutive low-value streak.

    Points:
      trend=down + avg<5          -> up to 15
      trend=down                  -> 8
      low_value_streak >= 3       -> +5
      low_value_streak == 2       -> +3
      avg < 4                     -> 10
      avg 4-5                     -> 5
      trend=up / avg >= 7         -> 0
    """
    score = 0
    avg = float(avg_30d) if avg_30d is not None else None
    streak = int(low_value_streak) if low_value_streak is not None else 0
    t = str(trend).lower() if trend else "stable"

    if t == "down":
        score += 8
    if avg is not None and avg < 5:
        score += 5
    elif avg is not None and avg < 4:
        score += 10

    if streak >= 3:
        score += 5
    elif streak >= 2:
        score += 3

    return min(score, 15)


def score_interaction_staleness(last_interaction: Optional[str], today: Optional[date] = None) -> int:
    """
    Score based on days since last recorded customer interaction.

    Points:
      > 30 days  -> 15
      > 21 days  -> 11
      > 14 days  -> 7
      > 7 days   -> 3
      <= 7 days  -> 0
    """
    if not last_interaction:
        return 10  # Unknown is risky
    today = today or date.today()
    try:
        last = date.fromisoformat(str(last_interaction))
    except ValueError:
        return 10
    days_ago = (today - last).days
    if days_ago > 30:
        return 15
    if days_ago > 21:
        return 11
    if days_ago > 14:
        return 7
    if days_ago > 7:
        return 3
    return 0


def score_champion_risk(
    champion_engagement: Optional[str],
    key_contacts_count: Optional[int],
) -> int:
    """
    Score based on champion engagement status and stakeholder breadth.

    Points (engagement):
      lost    -> 10
      none    -> 8
      passive -> 4
      active  -> 0

    Points (contacts):
      0-1 contacts -> +3
      2   contacts -> +1
      3+  contacts -> 0
    """
    engagement_score = {
        "lost":    10,
        "none":     8,
        "passive":  4,
        "active":   0,
    }
    eng = str(champion_engagement).lower() if champion_engagement else "none"
    score = engagement_score.get(eng, 5)

    contacts = int(key_contacts_count) if key_contacts_count is not None else 0
    if contacts <= 1:
        score += 3
    elif contacts == 2:
        score += 1

    return min(score, 10)


def score_action_item_health(
    oldest_open_item_days: Optional[int],
    total_open_items: Optional[int],
) -> int:
    """
    Score based on age of oldest open action item and total open count.

    Points (oldest item):
      > 30 days -> 7
      > 14 days -> 4
      > 7 days  -> 2
      <= 7 days -> 0

    Points (total open):
      > 10 -> +3
      > 5  -> +2
      > 2  -> +1
    """
    oldest = int(oldest_open_item_days) if oldest_open_item_days is not None else 0
    total = int(total_open_items) if total_open_items is not None else 0

    if oldest > 30:
        score = 7
    elif oldest > 14:
        score = 4
    elif oldest > 7:
        score = 2
    else:
        score = 0

    if total > 10:
        score += 3
    elif total > 5:
        score += 2
    elif total > 2:
        score += 1

    return min(score, 10)


def score_health_signal(health: Optional[str]) -> int:
    """
    Score based on the explicit health field on the account record.

    Points:
      black   -> 5  (churned)
      red     -> 5
      yellow  -> 2
      green   -> 0
      unknown -> 2
    """
    mapping = {
        "black":   5,
        "red":     5,
        "yellow":  2,
        "green":   0,
        "unknown": 2,
    }
    return mapping.get(str(health).lower(), 2) if health else 2

"""
Tier classification and recommended actions based on composite churn score.
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class Tier:
    name: str
    score_min: int
    score_max: int
    color: str
    auto_action: Optional[str]
    description: str


TIERS = [
    Tier("Low",      0,  25, "green",  None,
         "No immediate risk signals."),
    Tier("Watch",   26,  45, "yellow", "Listed in weekly summary.",
         "Mild signals — monitor but no escalation needed."),
    Tier("Elevated",46,  60, "orange", "Concern callout in weekly review.",
         "Multiple risk signals present. Proactive outreach recommended."),
    Tier("High",    61,  80, "red",    "Recovery brief auto-generated.",
         "Significant risk. Intervention playbook should be activated."),
    Tier("Critical",81, 100, "black",  "Recovery brief + immediate Slack flag.",
         "Account is at serious risk of churn. Escalate immediately."),
]


def classify(score: int) -> Tier:
    """Return the Tier that corresponds to the given composite score."""
    for tier in TIERS:
        if tier.score_min <= score <= tier.score_max:
            return tier
    return TIERS[-1]

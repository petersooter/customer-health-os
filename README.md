# customer-health-os

Python implementation of the 7-signal composite churn scoring model powering [leaf-brain](https://github.com/petersooter/leaf-brain).

Accepts a CSV of account signals, outputs a ranked risk report with composite scores, tier classification, top risk drivers, and recommended actions. No external dependencies for core scoring. Zero configuration required to run the demo.

---

## Quickstart

```bash
git clone https://github.com/petersooter/customer-health-os.git
cd customer-health-os
python examples/score_accounts.py
```

Output:

```
============================================================
  CHURN RISK SCAN — 2026-05-17
============================================================
  10 accounts scored   |   1 Critical   |   2 High
============================================================

  Delta Logistics                Critical    82/100
  [█████████████████████████████████████████░░░░░░░░░]
  Top drivers: renewal_proximity, k_trajectory, action_item_health
  Action: Recovery brief + immediate Slack flag

  Iris Solutions                 High        74/100
  [████████████████████████████████████████░░░░░░░░░░]
  Top drivers: k_trajectory, champion_risk, interaction_staleness
  Action: Recovery brief auto-generated
  ...
```

---

## The 7-Signal Model

Composite risk score from 0 to 100 synthesizing leading indicators. Calibrated against post-mortem analysis of churned accounts.

| Signal | Max Points | What It Measures |
|--------|-----------|-----------------|
| Renewal proximity | 25 | Days until contract expiry — closer means higher risk |
| K-trajectory | 20 | Implementation path: stalling accounts score maximum |
| Meeting quality trend | 15 | Declining MQ scores, low rolling average, consecutive low-value streaks |
| Interaction staleness | 15 | Days since last recorded customer touchpoint |
| Champion risk | 10 | Engagement level of internal champion, stakeholder breadth |
| Action item health | 10 | Age of oldest open item and total open count |
| Health signal | 5 | Explicit health field on the account record |

### Risk Tiers

| Score | Tier | Auto-Action |
|-------|------|-------------|
| 0-25 | Low | None |
| 26-45 | Watch | Listed in weekly summary |
| 46-60 | Elevated | Concern callout in review |
| 61-80 | High | Recovery brief generated |
| 81-100 | Critical | Recovery brief + immediate escalation flag |

---

## Input Format

A CSV file with one row per account. All fields are optional — missing fields default to neutral scores.

```csv
account_name,contract_expires,k_trajectory,meeting_quality_trend,meeting_quality_avg_30d,
low_value_streak,last_interaction,champion_engagement,key_contacts_count,
oldest_open_item_days,total_open_items,health
Acme Corp,2026-06-15,stalling,down,3.8,3,2026-04-28,passive,1,35,8,yellow
```

| Field | Type | Values |
|-------|------|--------|
| `contract_expires` | ISO date | `2026-09-30` |
| `k_trajectory` | str | `accelerating` `stalling` `neutral` `implemented` |
| `meeting_quality_trend` | str | `up` `down` `stable` |
| `meeting_quality_avg_30d` | float | `0.0` to `10.0` |
| `low_value_streak` | int | consecutive meetings scored below 5 |
| `last_interaction` | ISO date | `2026-05-01` |
| `champion_engagement` | str | `active` `passive` `lost` `none` |
| `key_contacts_count` | int | number of known contacts at the account |
| `oldest_open_item_days` | int | age of oldest unresolved action item |
| `total_open_items` | int | total open action items |
| `health` | str | `green` `yellow` `red` `black` |

---

## Usage

### Basic run

```python
from health_os import score_accounts

accounts = [
    {
        "account_name": "Acme Corp",
        "contract_expires": "2026-06-15",
        "k_trajectory": "stalling",
        "meeting_quality_trend": "down",
        "meeting_quality_avg_30d": 3.8,
        "low_value_streak": 3,
        "last_interaction": "2026-04-28",
        "champion_engagement": "passive",
        "key_contacts_count": 1,
        "oldest_open_item_days": 35,
        "total_open_items": 8,
        "health": "yellow",
    }
]

scored = score_accounts(accounts)
for s in scored:
    print(s.account_name, s.composite_score, s.tier.name)
    print("Top drivers:", s.top_drivers)
```

### CLI with CSV

```bash
# Print report
python examples/score_accounts.py --input my_accounts.csv

# Show per-signal breakdown
python examples/score_accounts.py --input my_accounts.csv --breakdown

# Export to CSV or JSON
python examples/score_accounts.py --input my_accounts.csv --csv output.csv
python examples/score_accounts.py --input my_accounts.csv --json output.json
```

### Run tests

```bash
python tests/test_scorer.py
# 21 passed, 0 failed
```

---

## Design Notes

**Why a composite score instead of a single metric?**
Single metrics (NPS, health flag, renewal date) miss the early signals. By the time a health score turns red, the account is often already lost. Composite scoring surfaces risk 60 to 90 days earlier by combining leading indicators that individually look manageable.

**Why these 7 signals?**
Weights were calibrated against post-mortem analysis of churned accounts. Renewal proximity and K-trajectory carry the most weight because they were the two signals most consistently present in churned accounts — often 90 days before the conversation happened.

**Why no ML model?**
Sample sizes in enterprise CS are small. A rules-based model with tunable weights is more transparent, easier to calibrate, and more explainable to stakeholders than a black-box classifier on a 30-account portfolio.

---

## Part of leaf-brain

This scoring model runs weekly inside [leaf-brain](https://github.com/petersooter/leaf-brain) via the `/churn-scan` skill. Results feed into the morning briefing, weekly review, and board forecast.

---

## License

MIT

---
name: retention-playbook-skill
description: Generates tiered customer retention playbooks and executive revenue-at-risk summaries from BigQuery ML churn predictions or local fallback scores.
---

# Retention Playbook Skill

## Purpose
This standalone Agent Skill equips an ADK or MCP-compatible agent to translate structured customer churn signals into prioritized retention actions and quantified revenue-at-risk summaries.

## Inputs
A JSON object or list of customer records containing:
- `customer_id` (string): Unique customer identifier.
- `plan_tier` (string): Subscription tier (`enterprise`, `pro`, `starter`).
- `monthly_revenue` (float): Monthly recurring revenue (MRR) in USD.
- `churn_probability` (float, optional): Predicted churn probability `[0.0, 1.0]` from BigQuery ML (`ML.PREDICT`). If omitted, the local fallback engine computes a deterministic score.
- `tenure_months` (int): Months since signup.
- `support_tickets_30d` (int): Number of support tickets opened in the last 30 days.
- `usage_drop_pct` (float): Percentage drop in product usage over the last 30 days.

## Outputs
1. **Customer Retention Playbook** (per customer):
   - `risk_tier`: `CRITICAL` (>= 0.75), `HIGH` (>= 0.50), `MEDIUM` (>= 0.25), or `LOW` (< 0.25)
   - `revenue_at_risk_monthly`: `monthly_revenue * churn_probability`
   - `recommended_actions`: Ordered list of concrete, owner-assigned retention steps.
2. **Executive Revenue Risk Summary** (portfolio level):
   - Total MRR analyzed
   - Total expected monthly revenue at risk
   - Count of accounts by `risk_tier`
   - Top priority accounts sorted by `revenue_at_risk_monthly`

## Execution Steps
1. **Validate & Normalize Inputs:** Ensure `monthly_revenue >= 0` and `tenure_months >= 0`.
2. **Score Churn Risk:**
   - In **Google Cloud Mode**, read `churn_probability` directly from BigQuery ML `ML.PREDICT` output.
   - In **Local/Offline Mode**, invoke `RetentionAgent.score_customer()` to compute a deterministic probability from `usage_drop_pct`, `support_tickets_30d`, and `tenure_months`.
3. **Compute Revenue at Risk:** Multiply `monthly_revenue` by `churn_probability`.
4. **Select Retention Playbook:**
   - `CRITICAL` + `enterprise`/`pro`: Assign Executive Sponsor outreach within 24h, schedule technical health review, and offer targeted SLA/credit relief.
   - `HIGH`: Trigger Customer Success Manager (CSM) check-in, resolve open support tickets, and share tailored onboarding/adoption guide.
   - `MEDIUM`: Enroll in automated in-app engagement campaign and monitor 14-day usage recovery.
   - `LOW`: Maintain standard lifecycle touchpoints; flag for expansion/upsell if usage is growing.
5. **Emit Structured Report:** Return both machine-readable JSON and a concise Markdown executive summary.

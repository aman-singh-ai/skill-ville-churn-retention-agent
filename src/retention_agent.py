"""Modular Churn & Revenue Retention Agent for Code Vipassana Season 17.

Supports:
1. Deterministic local/offline fallback engine (zero cloud credentials).
2. Google Cloud BigQuery ML (`ML.PREDICT`) & ADK integration hooks.
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass
class CustomerRecord:
    customer_id: str
    plan_tier: str
    monthly_revenue: float
    tenure_months: int
    support_tickets_30d: int = 0
    usage_drop_pct: float = 0.0
    churn_probability: Optional[float] = None


@dataclass
class RetentionPlaybook:
    customer_id: str
    plan_tier: str
    monthly_revenue: float
    churn_probability: float
    risk_tier: str
    revenue_at_risk_monthly: float
    recommended_actions: List[str] = field(default_factory=list)


class RetentionAgent:
    """Scores churn risk and generates retention playbooks."""

    def __init__(self, mode: Optional[str] = None) -> None:
        self.mode = (mode or os.getenv("RETENTION_AGENT_MODE", "local")).lower()

    @staticmethod
    def score_customer(record: CustomerRecord) -> float:
        """Deterministic offline churn scoring in [0.05, 0.98]."""
        if record.churn_probability is not None:
            return round(max(0.0, min(1.0, float(record.churn_probability))), 4)

        usage_factor = max(0.0, min(record.usage_drop_pct, 100.0)) / 100.0 * 0.50
        ticket_factor = min(max(record.support_tickets_30d, 0), 10) / 10.0 * 0.30
        tenure_discount = min(max(record.tenure_months, 0), 36) / 36.0 * 0.15
        tier_adjustment = 0.05 if record.plan_tier.lower() == "starter" else 0.0

        raw_score = 0.15 + usage_factor + ticket_factor + tier_adjustment - tenure_discount
        return round(max(0.05, min(0.98, raw_score)), 4)

    @staticmethod
    def classify_risk(churn_probability: float) -> str:
        if churn_probability >= 0.75:
            return "CRITICAL"
        if churn_probability >= 0.50:
            return "HIGH"
        if churn_probability >= 0.25:
            return "MEDIUM"
        return "LOW"

    def build_playbook(self, record: CustomerRecord) -> RetentionPlaybook:
        prob = self.score_customer(record)
        risk_tier = self.classify_risk(prob)
        rev_at_risk = round(max(0.0, record.monthly_revenue) * prob, 2)
        tier = record.plan_tier.lower()

        if risk_tier == "CRITICAL":
            if tier in {"enterprise", "pro"}:
                actions = [
                    "Assign Executive Sponsor outreach within 24 hours.",
                    "Schedule urgent technical health & architecture review.",
                    "Offer targeted SLA or billing credit relief if blocker is unresolved.",
                ]
            else:
                actions = [
                    "Trigger high-priority CSM outreach within 24 hours.",
                    "Escalate open support tickets to Tier-2 engineering.",
                ]
        elif risk_tier == "HIGH":
            actions = [
                "Schedule Customer Success Manager (CSM) check-in within 48 hours.",
                "Audit and resolve open support tickets.",
                "Share tailored adoption & workflow optimization guide.",
            ]
        elif risk_tier == "MEDIUM":
            actions = [
                "Enroll in automated 14-day in-app re-engagement sequence.",
                "Monitor weekly active usage recovery.",
            ]
        else:
            actions = [
                "Maintain standard lifecycle touchpoints.",
                "Evaluate for expansion or tier upgrade if usage is growing.",
            ]

        return RetentionPlaybook(
            customer_id=record.customer_id,
            plan_tier=record.plan_tier,
            monthly_revenue=round(max(0.0, record.monthly_revenue), 2),
            churn_probability=prob,
            risk_tier=risk_tier,
            revenue_at_risk_monthly=rev_at_risk,
            recommended_actions=actions,
        )

    def summarize_portfolio(self, records: List[CustomerRecord]) -> Dict[str, Any]:
        playbooks = [self.build_playbook(r) for r in records]
        playbooks.sort(key=lambda p: p.revenue_at_risk_monthly, reverse=True)

        tier_counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
        total_mrr = 0.0
        total_risk = 0.0
        for pb in playbooks:
            tier_counts[pb.risk_tier] += 1
            total_mrr += pb.monthly_revenue
            total_risk += pb.revenue_at_risk_monthly

        return {
            "mode": self.mode,
            "total_customers": len(playbooks),
            "total_mrr": round(total_mrr, 2),
            "total_revenue_at_risk_monthly": round(total_risk, 2),
            "risk_tier_counts": tier_counts,
            "playbooks": [asdict(pb) for pb in playbooks],
        }

    def fetch_bigquery_ml_predictions(
        self,
        project_id: str,
        model_name: str,
        source_table: str,
        limit: int = 50,
    ) -> List[CustomerRecord]:
        """Google Cloud hook: queries BigQuery ML `ML.PREDICT` for churn signals."""
        try:
            from google.cloud import bigquery  # type: ignore
        except ImportError as exc:
            raise RuntimeError(
                "google-cloud-bigquery is required for Google Cloud mode. "
                "Install it or run with RETENTION_AGENT_MODE=local."
            ) from exc

        client = bigquery.Client(project=project_id)
        query = f"""
            SELECT
                customer_id,
                plan_tier,
                monthly_revenue,
                tenure_months,
                support_tickets_30d,
                usage_drop_pct,
                predicted_churn_probs[OFFSET(0)].prob AS churn_probability
            FROM ML.PREDICT(
                MODEL `{project_id}.{model_name}`,
                (SELECT * FROM `{project_id}.{source_table}` LIMIT {int(limit)})
            )
        """
        rows = client.query(query).result()
        return [
            CustomerRecord(
                customer_id=str(row.customer_id),
                plan_tier=str(row.plan_tier),
                monthly_revenue=float(row.monthly_revenue),
                tenure_months=int(row.tenure_months),
                support_tickets_30d=int(row.support_tickets_30d),
                usage_drop_pct=float(row.usage_drop_pct),
                churn_probability=float(row.churn_probability),
            )
            for row in rows
        ]

    def as_adk_tool(self) -> Dict[str, Any]:
        """Returns an ADK/MCP-compatible tool descriptor wrapping portfolio analysis."""

        def run_retention_analysis(customers: List[Dict[str, Any]]) -> Dict[str, Any]:
            records = [CustomerRecord(**c) for c in customers]
            return self.summarize_portfolio(records)

        return {
            "name": "retention_playbook_tool",
            "skill_path": ".agents/skills/retention-playbook-skill/SKILL.md",
            "description": "Scores churn & revenue risk and generates retention playbooks.",
            "callable": run_retention_analysis,
        }


if __name__ == "__main__":
    sample_customers = [
        CustomerRecord("CUST-101", "enterprise", 4500.0, tenure_months=4, support_tickets_30d=7, usage_drop_pct=75.0),
        CustomerRecord("CUST-102", "pro", 1200.0, tenure_months=12, support_tickets_30d=3, usage_drop_pct=45.0),
        CustomerRecord("CUST-103", "starter", 199.0, tenure_months=28, support_tickets_30d=0, usage_drop_pct=5.0),
    ]
    agent = RetentionAgent(mode="local")
    report = agent.summarize_portfolio(sample_customers)
    print(json.dumps(report, indent=2))

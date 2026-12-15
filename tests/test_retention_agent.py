import unittest
from src.retention_agent import CustomerRecord, RetentionAgent, RetentionPlaybook


class TestRetentionAgent(unittest.TestCase):
    def setUp(self):
        self.agent = RetentionAgent(mode="local")
        self.high_risk_customer = CustomerRecord(
            customer_id="CUST-101",
            plan_tier="enterprise",
            monthly_revenue=4500.0,
            tenure_months=4,
            support_tickets_30d=6,
            usage_drop_pct=55.0,
        )
        self.low_risk_customer = CustomerRecord(
            customer_id="CUST-103",
            plan_tier="starter",
            monthly_revenue=199.0,
            tenure_months=28,
            support_tickets_30d=0,
            usage_drop_pct=0.0,
        )

    def test_score_customer_bounds_and_explicit_override(self):
        score = self.agent.score_customer(self.high_risk_customer)
        self.assertGreaterEqual(score, 0.05)
        self.assertLessEqual(score, 0.98)

        explicit = CustomerRecord(
            customer_id="CUST-EXP",
            plan_tier="pro",
            monthly_revenue=500.0,
            tenure_months=10,
            churn_probability=0.82,
        )
        self.assertEqual(self.agent.score_customer(explicit), 0.82)

    def test_classify_risk_tiers(self):
        self.assertEqual(self.agent.classify_risk(0.80), "CRITICAL")
        self.assertEqual(self.agent.classify_risk(0.60), "HIGH")
        self.assertEqual(self.agent.classify_risk(0.30), "MEDIUM")
        self.assertEqual(self.agent.classify_risk(0.10), "LOW")

    def test_build_playbook_and_revenue_at_risk(self):
        playbook = self.agent.build_playbook(self.high_risk_customer)
        self.assertIsInstance(playbook, RetentionPlaybook)
        self.assertEqual(playbook.customer_id, "CUST-101")
        expected_rev = round(
            self.high_risk_customer.monthly_revenue * playbook.churn_probability, 2
        )
        self.assertEqual(playbook.revenue_at_risk_monthly, expected_rev)
        self.assertTrue(len(playbook.recommended_actions) > 0)

    def test_as_adk_tool(self):
        tool = self.agent.as_adk_tool()
        self.assertEqual(tool["name"], "retention_playbook_tool")
        self.assertIn("SKILL.md", tool["skill_path"])
        result = tool["callable"]([
            {
                "customer_id": "CUST-200",
                "plan_tier": "pro",
                "monthly_revenue": 1000.0,
                "tenure_months": 6,
                "support_tickets_30d": 3,
                "usage_drop_pct": 30.0,
            }
        ])
        self.assertIsInstance(result, dict)


if __name__ == "__main__":
    unittest.main()

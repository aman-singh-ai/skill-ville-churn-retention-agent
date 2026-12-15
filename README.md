# Skill Ville: Churn & Revenue Retention Agent

A modular **Code Vipassana Season 17 (Agentic Data Science on Google Cloud)** Project Pioneer / Skill Ville submission. This repository demonstrates how to pair **BigQuery ML** churn & revenue risk signals with a standalone **ADK / MCP Agent Skill** and a **deterministic offline fallback engine** so the system can be developed, tested, and demonstrated with zero cloud credentials while remaining ready for Google Cloud deployment.

---

## Architecture

```
+-------------------------------------------------------------------+
|                     ADK / MCP Agent Orchestrator                  |
|   Loads .agents/skills/retention-playbook-skill/SKILL.md          |
+---------------------------------+---------------------------------+
                                  |
                                  v
+-------------------------------------------------------------------+
|                 src/retention_agent.py (Core Engine)              |
|                                                                   |
|  Mode 1: Local / Offline Fallback (Default, Zero Credentials)     |
|   - Deterministic churn & revenue-at-risk scoring                 |
|   - Tiered retention playbook generation                          |
|                                                                   |
|  Mode 2: Google Cloud Mode (BigQuery ML + ADK Integration)        |
|   - Queries BigQuery ML `ML.PREDICT` churn & LTV models           |
|   - Streams predictions into the ADK retention skill pipeline     |
+-------------------------------------------------------------------+
```

### Extending the Season 17 Agentic Data Science Stack
1. **BigQuery ML (Churn & Revenue Layer):** Uses `ML.PREDICT` outputs (`churn_probability`, `predicted_monthly_revenue`, `tenure_months`, `support_tickets_30d`) as structured signals.
2. **ADK / MCP Skill Layer (`.agents/skills/retention-playbook-skill/SKILL.md`):** Packages domain logic into a portable, self-describing Agent Skill that any ADK or MCP-compatible agent can invoke to produce executive revenue-risk summaries and actionable retention playbooks.
3. **Deterministic Local Fallback:** Mirrors the BigQuery ML + ADK contract locally using reproducible scoring rules, enabling fast CI, unit testing, and offline demos.

---

## Repository Structure

```text
.
├── .agents/
│   └── skills/
│       └── retention-playbook-skill/
│           └── SKILL.md          # Standalone ADK/MCP Agent Skill definition
├── src/
│   └── retention_agent.py        # Retention agent with offline fallback & GCP hooks
├── tests/
│   └── test_retention_agent.py   # Unit & smoke tests
└── README.md
```

---

## Local/Offline Mode vs. Google Cloud Mode

| Feature | Local / Offline Mode | Google Cloud Mode |
| :--- | :--- | :--- |
| **Credentials Required** | None | `GOOGLE_CLOUD_PROJECT` + ADC / Service Account |
| **Scoring Source** | Deterministic heuristic engine | BigQuery ML (`ML.PREDICT`) |
| **Playbook Generation** | Built-in rule-based playbook builder | ADK / Gemini + `retention-playbook-skill` |
| **Use Case** | Unit tests, CI, offline evaluation | Production customer retention pipelines |

---

## Setup & Usage

### Prerequisites
- Python 3.10+
- (Optional for Cloud Mode) `google-cloud-bigquery`, `google-adk`, and authenticated `gcloud` CLI

### Run Locally (Offline Mode)
```bash
python src/retention_agent.py
```

### Enable Google Cloud Mode
```bash
export GOOGLE_CLOUD_PROJECT="your-gcp-project-id"
export BQ_CHURN_MODEL="analytics.customer_churn_bqml"
export RETENTION_AGENT_MODE="gcp"
python src/retention_agent.py
```

### Run Tests
```bash
python -m unittest discover -s tests -v
```

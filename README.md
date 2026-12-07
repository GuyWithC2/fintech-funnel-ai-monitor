# fintech-funnel-ai-monitor

> A production-grade project bridging fintech growth analytics, risk detection, and AI enablement — designed to demonstrate fintech hiring manager-ready skills.

## 📊 What This Project Demonstrates

### 1. Growth & Product Analytics (SQL + Pandas)
Tracks user progression from **Signup → KYC Verified → First Deposit → Active Transactor**, segmented by acquisition channel, calculating **CAC Payback** and **30-Day Retention**.

### 2. Fintech Risk & Anomaly Detection (Statistical Rules)
Uses **rolling Z-scores** to catch sudden drops in KYC approval rates or spikes in high-value transfers/chargebacks — before calling an LLM.

### 3. AI Enablement (Local Ollama / LLM Briefing)
Feeds only the flagged anomalies into a local LLM (**llama3.2** via Ollama) to generate a structured **Slack/Executive Incident Triage Report** with root-cause hypotheses and recommended actions.

---

## 🚀 Quick Start

```bash
mkdir fintech-funnel-ai-monitor && cd fintech-funnel-ai-monitor
python -m venv venv
# Activate venv (Windows: venv\Scripts\activate | Mac/Linux: source venv/bin/activate)
pip install -r requirements.txt
python src/generate_data.py
streamlit run dashboard.py
```

---

## 📁 Project Structure

```
fintech-funnel-ai-monitor/
├── data/
│   ├── users_funnel.csv         # 15K user signups with KYC & funnel progression
│   └── transactions.csv         # 45K PaySim-style transactions with fraud flags
├── sql/
│   └── funnel_and_cac_metrics.sql  # DuckDB/Postgres analytical queries
├── src/
│   ├── generate_data.py         # Creates realistic fintech + PaySim-style dataset
│   ├── analyze_funnel.py        # SQL/Pandas funnel, CAC & Z-score anomaly detector
│   └── ai_triage.py            # Sends anomalies to local Ollama for executive summary
├── dashboard.py                 # Interactive Streamlit dashboard
├── requirements.txt
└── README.md
```

---

## 🛠️ Components Explained

### `src/generate_data.py`
Generates a realistic 30-day European fintech dataset in ~2 seconds:
- 15,000 users across 4 acquisition channels with varying CAC
- KYC verification with injected vendor outage on Day 28 (rate drops from 78% → 34%)
- First deposit simulation (65% conversion among KYC passed)
- PaySim-style transactions (CARD_PAYMENT, SEPA_TRANSFER, CASH_OUT) with 4.5x cash-out spike + fraud flags on Day 29

### `sql/funnel_and_cac_metrics.sql`
DuckDB analytical query computing per-channel:
- Signups, KYC verification rate, activation rate
- Average CAC, effective CAC per funded user
- Average 30-day fee revenue per signup (1.2% interchange take-rate)

### `src/analyze_funnel.py`
Deterministic anomaly engine with two rule-based detectors:
- **KYC Z-score**: Flags days where KYC rate drops >2σ below baseline (e.g., vendor outage)
- **Cash-out Z-score**: Flags days where CASH_OUT volume spikes >2σ above average (e.g., money mule pattern)

### `src/ai_triage.py`
Token-efficient AI enablement layer:
- Runs deterministic stats first, only calls LLM when anomaly thresholds breached
- Sends only flagged anomalies to local Ollama (llama3.2)
- Generates concise executive triage briefing (under 200 words)
- Clean fallback if Ollama not running

### `dashboard.py`
Interactive Streamlit app with:
- KPI cards (signups, KYC rate, activation rate, active anomalies)
- Channel unit economics table (DuckDB SQL output)
- Daily KYC line chart & CASH_OUT volume bar chart
- "Generate Executive Briefing" button calling local LLM

---

## 💳 Bonus: Plugging in Kaggle's PaySim Dataset

If you want to mention a well-known public benchmark dataset in your README:

1. **Download** the PaySim CSV from Kaggle (`PS_20174392719_1491204439457_log.csv`)
2. **Add a 10-line loader** in `src/generate_data.py` mapping PaySim's `step`, `type` (CASH_OUT, TRANSFER), `amount`, and `isFraud` columns into `data/transactions.csv`
3. **Mention** in your README that the pipeline is compatible with both PaySim transaction logs and custom KYC onboarding schemas

---

## 📈 Typical Output

Running the pipeline typically detects:
- **KYC anomaly**: Day 28 KYC rate drops to ~34% (vs 78% baseline), Z-score < -2.0
- **Cash-out anomaly**: Day 29 CASH_OUT volume spikes 4.5x with fraud flags enabled, Z-score > 2.0
- **Executive briefing**: Local Llm generates root-cause hypotheses (KYC vendor API timeout, money mule pattern) and recommended actions

---

## 🤝 License

MIT - Free for personal use and portfolio demonstration.
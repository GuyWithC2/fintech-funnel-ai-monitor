import os
import streamlit as st
import pandas as pd
import plotly.express as px
from src.analyze_funnel import get_channel_unit_economics, detect_daily_anomalies
from src.ai_triage import generate_executive_briefing

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))

st.set_page_config(page_title="Fintech Funnel & AI Risk Monitor", layout="wide")
st.title("💳 Fintech Onboarding Funnel, Unit Economics & AI Anomaly Triage")

users = pd.read_csv(os.path.join(PROJECT_DIR, "data", "users_funnel.csv"))
tx = pd.read_csv(os.path.join(PROJECT_DIR, "data", "transactions.csv"))
unit_econ = get_channel_unit_economics()
anomalies = detect_daily_anomalies()

# Fraud statistics (PaySim Insight #1: fraud only in CASH_OUT/TRANSFER)
fraud_by_type = tx.groupby('tx_type')['is_flagged_fraud'].sum()
total_fraud = int(tx['is_flagged_fraud'].sum())
total_tx = len(tx)

# Top KPI Cards
col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Users", f"{len(users):,}")
col2.metric("KYC Pass Rate", f"{users['kyc_passed'].mean()*100:.1f}%")
col3.metric("Funded Activation Rate", f"{(users['first_deposit_eur'] > 0).mean()*100:.1f}%")
col4.metric("Active Anomalies", len(anomalies), delta="Action Required" if anomalies else "Normal", delta_color="inverse")

st.divider()

# Section 1: Channel Unit Economics Table
st.subheader("1. Acquisition Channel Unit Economics (SQL / DuckDB)")
st.dataframe(unit_econ, use_container_width=True, hide_index=True)

# Fraud insight #1: Fraud distribution by type
st.caption(f"Fraud Distribution: CARD_PAYMENT={fraud_by_type.get('CARD_PAYMENT',0)}, CASH_OUT={fraud_by_type.get('CASH_OUT',0)}, SEPA_TRANSFER={fraud_by_type.get('SEPA_TRANSFER',0)} (total: {total_fraud} fraud flags across {total_tx} transactions)")

# Section 2: Daily Funnel & Cash-Out Charts
st.subheader("2. Daily Metrics")

has_signup_date = "signup_date" in users.columns

c1, c2 = st.columns(2)
with c1:
    if has_signup_date:
        daily_kyc = users.groupby("signup_date")["kyc_passed"].mean().reset_index()
        fig_kyc = px.line(daily_kyc, x="signup_date", y="kyc_passed", title="Daily KYC Verification Rate (Vendor Health)")
    else:
        # PaySim mode: show overall KYC rate stat instead
        st.info(f"KYC Pass Rate: {users['kyc_passed'].mean()*100:.1f}% (overall, no daily granularity in PaySim data)")
        fig_kyc = px.bar(title="KYC Rate (PaySim: overall stat only)")
    st.plotly_chart(fig_kyc, use_container_width=True)

with c2:
    daily_cashout = tx[tx["tx_type"] == "CASH_OUT"].groupby("tx_date")["amount_eur"].sum().reset_index()
    fig_tx = px.bar(daily_cashout, x="tx_date", y="amount_eur", title="Daily CASH_OUT Volume (€) - PaySim Risk Pattern")
    st.plotly_chart(fig_tx, use_container_width=True)

st.divider()

# Section 3: AI Enablement Triage Briefing
st.subheader("3. Token-Efficient AI Incident Triage (Local LLM)")
if st.button("Generate Executive Anomaly Briefing"):
    with st.spinner("Analyzing anomalies via local Ollama..."):
        briefing = generate_executive_briefing(anomalies)
        st.markdown(briefing)
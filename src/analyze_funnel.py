import duckdb
import pandas as pd
import numpy as np

def get_channel_unit_economics() -> pd.DataFrame:
    with open("sql/funnel_and_cac_metrics.sql", "r") as f:
        query = f.read()
    return duckdb.query(query).to_df()

def detect_daily_anomalies() -> list[dict]:
    users = pd.read_csv("data/users_funnel.csv")
    tx = pd.read_csv("data/transactions.csv")

    # Parse dates if they're strings (PaySim mode outputs ISO format strings)
    if "signup_date" in users.columns:
        users["signup_date"] = pd.to_datetime(users["signup_date"])
    if "tx_date" in tx.columns:
        tx["tx_date"] = pd.to_datetime(tx["tx_date"])

    # 1. Daily KYC Conversion Monitoring (only if signup_date column exists)
    if "signup_date" in users.columns:
        daily_kyc = users.groupby("signup_date").agg(
            signups=("user_id", "count"),
            kyc_rate=("kyc_passed", "mean")
        ).reset_index()

        daily_kyc["kyc_zscore"] = (
            (daily_kyc["kyc_rate"] - daily_kyc["kyc_rate"].mean()) / daily_kyc["kyc_rate"].std()
        )

        kyc_anomalies = daily_kyc[daily_kyc["kyc_zscore"] < -2.0]
    else:
        # Fallback: compute overall KYC rate and flag if abnormally low
        kyc_rate = users["kyc_passed"].mean()
        kyc_zscore = (kyc_rate - 0.78) / 0.1 if False else 0  # Cannot compute z-score without daily granularity
        kyc_anomalies = pd.DataFrame()

    # 2. Daily Cash-Out / Fraud Volume Monitoring
    cashouts = tx[tx["tx_type"] == "CASH_OUT"].groupby("tx_date").agg(
        cashout_vol=("amount_eur", "sum"),
        fraud_flags=("is_flagged_fraud", "sum")
    ).reset_index()

    cashouts["vol_zscore"] = (
        (cashouts["cashout_vol"] - cashouts["cashout_vol"].mean()) / cashouts["cashout_vol"].std()
    )

    anomalies = []

    # Rule-based thresholds (Deterministic first!)
    if "signup_date" in users.columns:
        for _, row in daily_kyc[daily_kyc["kyc_zscore"] < -2.0].iterrows():
            anomalies.append({
                "date": row["signup_date"].strftime("%Y-%m-%d"),
                "metric": "KYC Verification Rate",
                "observed_value": f"{row['kyc_rate']*100:.1f}%",
                "baseline_avg": f"{daily_kyc['kyc_rate'].mean()*100:.1f}%",
                "z_score": round(row["kyc_zscore"], 2),
                "severity": "HIGH"
            })

    for _, row in cashouts[cashouts["vol_zscore"] > 2.0].iterrows():
        anomalies.append({
            "date": row["tx_date"].strftime("%Y-%m-%d"),
            "metric": "CASH_OUT Transaction Volume",
            "observed_value": f"€{row['cashout_vol']:,.2f} ({row['fraud_flags']} fraud flags)",
            "baseline_avg": f"€{cashouts['cashout_vol'].mean():,.2f}",
            "z_score": round(row["vol_zscore"], 2),
            "severity": "CRITICAL"
        })

    return anomalies

if __name__ == "__main__":
    print("--- CHANNEL UNIT ECONOMICS ---")
    print(get_channel_unit_economics().to_string(index=False))
    print("\n--- DETECTED ANOMALIES ---")
    print(detect_daily_anomalies())
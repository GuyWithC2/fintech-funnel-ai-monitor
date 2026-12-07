import os
import numpy as np
import pandas as pd

os.makedirs("data", exist_ok=True)
np.random.seed(42)

# Try to load PaySim dataset if available, otherwise generate synthetic data
paysim_path = "data/PS_20174392719_1491204439457_log.csv"

if os.path.exists(paysim_path):
    print(f"Loading PaySim dataset from {paysim_path}...")
    # PaySim CSV columns: step, type, amount, nameOrig, oldbalanceOrg, newbalanceOrig,
    # nameDest, oldbalanceDest, newbalanceDest, isFraud, isFlaggedFraud
    sim = pd.read_csv(paysim_path)
    
    # Rename columns to match project schema
    # Map PaySim transaction types to project types
    type_mapping = {
        "CASH_OUT": "CASH_OUT",
        "TRANSFER": "SEPA_TRANSFER", 
        "PAYMENT": "CARD_PAYMENT",
        "CASH-IN": "CARD_PAYMENT",  # CASH-IN mapped to card payment
        "DEBIT": "CARD_PAYMENT"
    }
    
    sim = sim.rename(columns={
        "step": "tx_step",
        "type": "tx_type_raw",
        "amount": "amount_eur"
    })
    
    # Map transaction types
    sim["tx_type"] = sim["tx_type_raw"].map(type_mapping)
    
    # Filter to only the 3 transaction types used in project
    sim = sim[sim["tx_type"].isin(["CARD_PAYMENT", "SEPA_TRANSFER", "CASH_OUT"])]
    
    # Map step numbers to dates (1 step = 1 hour, last 30 days = 720 steps)
    # Use the last 30 days of simulation (steps 432-744 = last 30 days)
    sim["tx_date"] = pd.to_datetime(sim["tx_step"], unit="h",
                                     origin=pd.Timestamp.today().normalize() - pd.Timedelta(days=30) + pd.Timedelta(hours=432))
    
    # Generate user_ids - assign sequential IDs per transaction row
    n_rows = len(sim)
    sim["user_id"] = [f"USR_{i % 10000 + 1:06d}" for i in range(n_rows)]
    
    # Add is_flagged_fraud column using ground-truth isFraud (not the legacy rule)
    # Insight #2: isFlaggedFraud catches only ~0.2% of fraud; isFraud is the ground truth
    sim["is_flagged_fraud"] = sim["isFraud"].astype(int)
    
    # Select and order columns to match project schema
    tx = sim[["tx_step", "user_id", "tx_date", "tx_type", "amount_eur", "is_flagged_fraud"]].copy()
    tx["tx_id"] = [f"TX_{i:07d}" for i in range(1, len(tx) + 1)]
    
    # Save processed version - keep a subset for performance
    # PaySim has 3.2M+ rows, we'll sample for the funnel analysis
    tx_sample = tx.sample(n=45000, random_state=42) if len(tx) > 45000 else tx
    tx_sample.to_csv("data/transactions.csv", index=False)
    
    # Generate complementary user data for funnel analysis
    # Use unique users from transactions
    active_users = tx_sample["user_id"].unique()
    n_users = len(active_users)
    channels = ["Paid_Social", "Organic_Search", "Referral_Program", "Partner_Affiliate"]
    channel_cac = {"Paid_Social": 28.0, "Organic_Search": 6.5, "Referral_Program": 15.0, "Partner_Affiliate": 22.0}
    
    # Create synthetic user data with same distribution characteristics
    np.random.seed(42)  # Reproducible user generation
    users = pd.DataFrame({
        "user_id": active_users,
        "channel": np.random.choice(channels, size=n_users, p=[0.40, 0.25, 0.20, 0.15]),
        "cac_eur": [channel_cac.get(c, 28.0) for c in np.random.choice(channels, size=n_users, p=[0.40, 0.25, 0.20, 0.15])],
        "kyc_passed": np.random.rand(n_users) < 0.78,
        "first_deposit_eur": np.where(
            np.random.rand(n_users) < 0.65,
            np.round(np.random.lognormal(mean=4.8, sigma=0.8, size=n_users), 2),
            0.0
        )
    })
    
    users.to_csv("data/users_funnel.csv", index=False)
    print(f"PaySim data processed: {len(tx_sample)} transactions, {len(users)} users")
    
else:
    print("PaySim dataset not found - generating synthetic fintech dataset...")
    
    # 1. Generate 15,000 User Signups over 30 days across European Fintech Channels
    n_users = 15000
    dates = pd.date_range(end=pd.Timestamp.today().normalize(), periods=30, freq="D")
    channels = ["Paid_Social", "Organic_Search", "Referral_Program", "Partner_Affiliate"]
    channel_probs = [0.40, 0.25, 0.20, 0.15]
    channel_cac = {"Paid_Social": 28.0, "Organic_Search": 6.5, "Referral_Program": 15.0, "Partner_Affiliate": 22.0}

    users = pd.DataFrame({
        "user_id": [f"USR_{i:06d}" for i in range(1, n_users + 1)],
        "signup_date": np.random.choice(dates, size=n_users),
        "channel": np.random.choice(channels, size=n_users, p=channel_probs),
        "country": np.random.choice(["ES", "DE", "FR", "PT"], size=n_users, p=[0.45, 0.25, 0.20, 0.10])
    })

    users["cac_eur"] = users["channel"].map(channel_cac)

    # Simulate KYC verification (Inject a realistic KYC vendor outage on Day 28)
    kyc_base_rate = 0.78
    users["kyc_passed"] = np.random.rand(n_users) < kyc_base_rate
    outage_mask = users["signup_date"] == dates[-3]
    users.loc[outage_mask, "kyc_passed"] = np.random.rand(outage_mask.sum()) < 0.34  # Severe drop!

    # Simulate First Deposit (only among KYC passed users)
    users["first_deposit_eur"] = np.where(
        users["kyc_passed"] & (np.random.rand(n_users) < 0.65),
        np.round(np.random.lognormal(mean=4.8, sigma=0.8, size=n_users), 2),
        0.0
    )

    # 2. Generate PaySim-style Wallet Transactions (Transfers, Payments, Cash-Outs)
    active_users = users[users["first_deposit_eur"] > 0]["user_id"].values
    n_tx = 45000

    tx = pd.DataFrame({
        "tx_id": [f"TX_{i:07d}" for i in range(1, n_tx + 1)],
        "user_id": np.random.choice(active_users, size=n_tx),
        "tx_date": np.random.choice(dates, size=n_tx),
        "tx_type": np.random.choice(["CARD_PAYMENT", "SEPA_TRANSFER", "CASH_OUT"], size=n_tx, p=[0.65, 0.25, 0.10]),
        "amount_eur": np.round(np.random.lognormal(mean=3.9, sigma=1.1, size=n_tx), 2),
        "is_flagged_fraud": 0
    })

    # Inject a PaySim-style mule/cash-out spike on Day 29
    spike_mask = (tx["tx_date"] == dates[-2]) & (tx["tx_type"] == "CASH_OUT")
    tx.loc[spike_mask, "amount_eur"] *= 4.5
    tx.loc[spike_mask & (tx["amount_eur"] > 1500), "is_flagged_fraud"] = 1

    users.to_csv("data/users_funnel.csv", index=False)
    tx.to_csv("data/transactions.csv", index=False)
    print("Generated data/users_funnel.csv and data/transactions.csv successfully.")
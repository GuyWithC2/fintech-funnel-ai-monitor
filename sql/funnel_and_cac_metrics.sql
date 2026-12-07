-- Channel Unit Economics: Onboarding Funnel, CAC & Net Revenue Contribution
WITH user_tx_summary AS (
    SELECT 
        user_id,
        COUNT(tx_id) AS total_tx_count,
        SUM(amount_eur) AS total_tpv_eur,
        -- Assume 1.2% interchange/fee take-rate on transaction volume
        ROUND(SUM(amount_eur) * 0.012, 2) AS gross_fee_revenue_eur
    FROM 'data/transactions.csv'
    WHERE is_flagged_fraud = 0
    GROUP BY user_id
)
SELECT 
    u.channel,
    COUNT(u.user_id) AS signups,
    SUM(CASE WHEN u.kyc_passed THEN 1 ELSE 0 END) AS kyc_verified,
    ROUND(100.0 * SUM(CASE WHEN u.kyc_passed THEN 1 ELSE 0 END) / COUNT(u.user_id), 1) AS kyc_rate_pct,
    SUM(CASE WHEN u.first_deposit_eur > 0 THEN 1 ELSE 0 END) AS funded_users,
    ROUND(100.0 * SUM(CASE WHEN u.first_deposit_eur > 0 THEN 1 ELSE 0 END) / COUNT(u.user_id), 1) AS activation_rate_pct,
    ROUND(AVG(u.cac_eur), 2) AS avg_cac_eur,
    ROUND(SUM(u.cac_eur) / NULLIF(SUM(CASE WHEN u.first_deposit_eur > 0 THEN 1 ELSE 0 END), 0), 2) AS effective_cac_per_funded_eur,
    ROUND(AVG(COALESCE(t.gross_fee_revenue_eur, 0)), 2) AS avg_30d_rev_per_signup_eur
FROM 'data/users_funnel.csv' u
LEFT JOIN user_tx_summary t ON u.user_id = t.user_id
GROUP BY u.channel
ORDER BY effective_cac_per_funded_eur ASC;
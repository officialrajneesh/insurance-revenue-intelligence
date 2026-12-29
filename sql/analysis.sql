-- Import data/processed/policies_clean.csv into PostgreSQL as policies_clean.
-- 1. Monthly issuance and premium trend
SELECT date_trunc('month', issue_date)::date AS issue_month,
       COUNT(*) FILTER (WHERE policy_status = 'Issued') AS issued_policies,
       ROUND(SUM(expected_premium) FILTER (WHERE policy_status = 'Issued'), 2) AS expected_premium,
       ROUND(SUM(collected_premium) FILTER (WHERE policy_status = 'Issued'), 2) AS collected_premium
FROM policies_clean
GROUP BY 1
ORDER BY 1;

-- 2. Insurer performance and collection gap
SELECT insurer,
       COUNT(*) FILTER (WHERE policy_status = 'Issued') AS issued_policies,
       ROUND(SUM(expected_premium) FILTER (WHERE policy_status = 'Issued'), 2) AS expected_premium,
       ROUND(SUM(collected_premium) FILTER (WHERE policy_status = 'Issued'), 2) AS collected_premium,
       ROUND(SUM(amount_at_risk) FILTER (WHERE policy_status = 'Issued'), 2) AS diagnostic_exposure
FROM policies_clean
GROUP BY insurer
ORDER BY diagnostic_exposure DESC;

-- 3. Exception analysis
SELECT reconciliation_status, COUNT(*) AS records,
       ROUND(SUM(amount_at_risk), 2) AS diagnostic_exposure
FROM policies_clean
WHERE policy_status = 'Issued'
GROUP BY reconciliation_status
ORDER BY records DESC;

-- 4. Top dealers by expected premium
SELECT dealer_id, city, COUNT(*) AS issued_policies,
       ROUND(SUM(expected_premium), 2) AS expected_premium
FROM policies_clean
WHERE policy_status = 'Issued'
GROUP BY dealer_id, city
ORDER BY expected_premium DESC
LIMIT 15;

-- 5. Monthly insurer ranking using a window function
WITH insurer_month AS (
    SELECT date_trunc('month', issue_date)::date AS issue_month,
           insurer, SUM(expected_premium) AS expected_premium
    FROM policies_clean
    WHERE policy_status = 'Issued'
    GROUP BY 1, 2
)
SELECT issue_month, insurer, ROUND(expected_premium, 2) AS expected_premium,
       DENSE_RANK() OVER (PARTITION BY issue_month ORDER BY expected_premium DESC) AS monthly_rank
FROM insurer_month
ORDER BY issue_month, monthly_rank;

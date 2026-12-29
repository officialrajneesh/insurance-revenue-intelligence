import pandas as pd
from src.pipeline import classify_reconciliation, build_kpis

def sample():
    return pd.DataFrame({
        "policy_id": ["P1", "P2", "P3", "P4"],
        "policy_status": ["Issued", "Issued", "Issued", "Pending"],
        "expected_premium": [1000.0, 2000.0, 1500.0, 800.0],
        "collected_premium": [1000.0, 1800.0, None, 800.0]
    })

def test_classifies_reconciled_mismatch_and_missing():
    out = classify_reconciliation(sample())
    assert out.loc[0, "reconciliation_status"] == "RECONCILED"
    assert out.loc[1, "reconciliation_status"] == "PREMIUM_MISMATCH"
    assert out.loc[2, "reconciliation_status"] == "MISSING_COLLECTION"
    assert out.loc[3, "reconciliation_status"] == "NOT_APPLICABLE"

def test_kpi_counts_and_rate():
    out = classify_reconciliation(sample())
    kpis = build_kpis(out)
    assert kpis["issued_policy_records"] == 3
    assert kpis["reconciled_issued_records"] == 1
    assert kpis["reconciliation_rate_pct"] == 33.33

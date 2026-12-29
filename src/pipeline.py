"""Data preparation and reconciliation pipeline."""
from pathlib import Path
import json
import pandas as pd
from src.config import PREMIUM_TOLERANCE, RAW_PATH, CLEAN_PATH, EXCEPTIONS_PATH, KPI_PATH

REQUIRED_COLUMNS = {
    "policy_id", "issue_date", "insurer", "dealer_id", "city", "channel",
    "product", "policy_status", "gross_premium", "discount_pct",
    "expected_premium", "collected_premium"
}

def load_data(path=RAW_PATH):
    df = pd.read_csv(path)
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")
    df["issue_date"] = pd.to_datetime(df["issue_date"], errors="coerce")
    return df

def classify_reconciliation(df, tolerance=PREMIUM_TOLERANCE):
    out = df.copy()
    out["is_duplicate_policy"] = out.duplicated("policy_id", keep=False)
    out["premium_difference"] = out["collected_premium"] - out["expected_premium"]
    issued = out["policy_status"].eq("Issued")
    out["reconciliation_status"] = "NOT_APPLICABLE"
    out.loc[issued, "reconciliation_status"] = "RECONCILED"
    out.loc[issued & out["collected_premium"].isna(), "reconciliation_status"] = "MISSING_COLLECTION"
    mismatch = issued & out["collected_premium"].notna() & out["premium_difference"].abs().gt(tolerance)
    out.loc[mismatch, "reconciliation_status"] = "PREMIUM_MISMATCH"
    out.loc[issued & out["is_duplicate_policy"], "reconciliation_status"] = "DUPLICATE_POLICY_ID"
    out["amount_at_risk"] = 0.0
    risk = issued & (out["collected_premium"].isna() | out["premium_difference"].abs().gt(tolerance))
    out.loc[risk, "amount_at_risk"] = out.loc[risk, "premium_difference"].abs()
    out.loc[issued & out["collected_premium"].isna(), "amount_at_risk"] = out.loc[issued & out["collected_premium"].isna(), "expected_premium"]
    return out

def build_kpis(df):
    issued = df[df["policy_status"].eq("Issued")]
    reconciled = issued[issued["reconciliation_status"].eq("RECONCILED")]
    return {
        "policy_records": int(len(df)),
        "distinct_policy_ids": int(df["policy_id"].nunique()),
        "issued_policy_records": int(len(issued)),
        "expected_premium_issued": round(float(issued["expected_premium"].sum()), 2),
        "collected_premium_issued": round(float(issued["collected_premium"].sum()), 2),
        "reconciled_issued_records": int(len(reconciled)),
        "reconciliation_rate_pct": round(float(len(reconciled) / len(issued) * 100), 2) if len(issued) else 0.0,
        "exception_records": int(issued["reconciliation_status"].ne("RECONCILED").sum()),
        "amount_at_risk_diagnostic": round(float(issued["amount_at_risk"].sum()), 2)
    }

def run_pipeline():
    df = classify_reconciliation(load_data())
    Path("data/processed").mkdir(parents=True, exist_ok=True)
    Path("reports").mkdir(parents=True, exist_ok=True)
    df.to_csv(CLEAN_PATH, index=False)
    df[df["reconciliation_status"].ne("RECONCILED") & df["policy_status"].eq("Issued")].to_csv(EXCEPTIONS_PATH, index=False)
    kpis = build_kpis(df)
    Path(KPI_PATH).write_text(json.dumps(kpis, indent=2))
    print("Pipeline completed.")
    print(json.dumps(kpis, indent=2))
    return df, kpis

if __name__ == "__main__":
    run_pipeline()

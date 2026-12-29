from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st
from src.pipeline import run_pipeline

st.set_page_config(page_title="Insurance Revenue Intelligence", page_icon="📊", layout="wide")
st.title("Insurance Revenue Intelligence")
st.caption("Policy issuance • Premium collection • Reconciliation exceptions")

clean_path = Path("data/processed/policies_clean.csv")
if not clean_path.exists():
    with st.spinner("Preparing analytics dataset..."):
        run_pipeline()

df = pd.read_csv(clean_path, parse_dates=["issue_date"])
issued = df[df["policy_status"].eq("Issued")].copy()

with st.sidebar:
    st.header("Filters")
    insurers = st.multiselect("Insurer", sorted(issued["insurer"].dropna().unique()), default=sorted(issued["insurer"].dropna().unique()))
    products = st.multiselect("Product", sorted(issued["product"].dropna().unique()), default=sorted(issued["product"].dropna().unique()))
    cities = st.multiselect("City", sorted(issued["city"].dropna().unique()), default=sorted(issued["city"].dropna().unique()))

f = issued[issued["insurer"].isin(insurers) & issued["product"].isin(products) & issued["city"].isin(cities)]
reconciled = f[f["reconciliation_status"].eq("RECONCILED")]
rate = len(reconciled) / len(f) * 100 if len(f) else 0
risk = f["amount_at_risk"].sum()

cols = st.columns(5)
metrics = [
    ("Issued policies", f"{len(f):,}"),
    ("Expected premium", f"₹{f['expected_premium'].sum()/100000:.2f}L"),
    ("Collected premium", f"₹{f['collected_premium'].sum()/100000:.2f}L"),
    ("Reconciliation rate", f"{rate:.1f}%"),
    ("Exception exposure*", f"₹{risk/100000:.2f}L")
]
for col, (label, value) in zip(cols, metrics):
    col.metric(label, value)

st.caption("*Diagnostic amount based on missing or mismatched collections; not confirmed loss.")

left, right = st.columns(2)
monthly = f.assign(month=f["issue_date"].dt.to_period("M").astype(str)).groupby("month", as_index=False).agg(
    expected_premium=("expected_premium","sum"), collected_premium=("collected_premium","sum"))
with left:
    st.subheader("Monthly premium trend")
    long = monthly.melt("month", var_name="Premium type", value_name="Amount")
    st.plotly_chart(px.line(long, x="month", y="Amount", color="Premium type", markers=True), use_container_width=True)
with right:
    st.subheader("Reconciliation status")
    status = f["reconciliation_status"].value_counts().rename_axis("status").reset_index(name="records")
    st.plotly_chart(px.pie(status, names="status", values="records", hole=.55), use_container_width=True)

left, right = st.columns(2)
with left:
    st.subheader("Insurer performance")
    ins = f.groupby("insurer", as_index=False).agg(policies=("policy_id","count"), expected=("expected_premium","sum"), collected=("collected_premium","sum"))
    st.plotly_chart(px.bar(ins, x="insurer", y=["expected","collected"], barmode="group"), use_container_width=True)
with right:
    st.subheader("Product mix")
    prod = f.groupby("product", as_index=False).agg(policies=("policy_id","count"), premium=("expected_premium","sum"))
    st.plotly_chart(px.bar(prod, x="product", y="premium", color="product"), use_container_width=True)

st.subheader("Reconciliation exceptions")
exceptions = f[f["reconciliation_status"].ne("RECONCILED")]
show_cols = ["policy_id","issue_date","insurer","dealer_id","city","product","expected_premium","collected_premium","premium_difference","reconciliation_status","amount_at_risk"]
st.dataframe(exceptions[show_cols].sort_values("amount_at_risk", ascending=False), use_container_width=True, hide_index=True)
st.download_button("Download filtered exceptions", exceptions[show_cols].to_csv(index=False), "reconciliation_exceptions.csv", "text/csv")


import pandas as pd
import sqlite3
from clean import clean_data

RAW_FILE = "orders_raw.csv"

def clean(raw, stores):
    return clean_data(raw, stores)[0]

def check(raw, clean_df):
    raw_rows = len(raw)
    dedup = raw.drop_duplicates()
    rec = {"raw_rows": raw_rows, "duplicates_removed": raw_rows-len(dedup),
           "tests_removed": int((dedup.customer_id == "test_01").sum()),
           "clean_rows": len(clean_df),
           "cancelled": int((clean_df.status == "cancelled").sum()),
           "delivered": int((clean_df.status == "delivered").sum())}
    print(pd.DataFrame([rec]).to_string(index=False))
    return rec

def summarize(clean_df):
    d = clean_df[clean_df.status == "delivered"]
    d = d.copy()
    d["on_time"] = d.delivery_minutes <= 10
    overall = d.on_time.mean()
    print(f"Overall compliance: {overall:.4%} ({int(d.on_time.sum())}/{len(d)})")
    print("City compliance:")
    print(d.groupby("city").on_time.agg(["sum","count","mean"]).to_string(float_format=lambda x:f"{x:.4%}"))
    con = sqlite3.connect("qc.db")
    clean_df.to_csv("orders_clean.csv", index=False)
    clean_df.to_sql("orders_clean", con, if_exists="replace", index=False)
    q = """SELECT city, cluster, COUNT(*) n,
           SUM(CASE WHEN delivery_minutes > 10 THEN 1 ELSE 0 END) late,
           AVG(CASE WHEN delivery_minutes <= 10 THEN 1.0 ELSE 0.0 END) compliance
           FROM orders_clean WHERE status='delivered'
           GROUP BY city, cluster ORDER BY late*1.0/COUNT(*) DESC"""
    worst = pd.read_sql_query(q, con).iloc[0]
    print(f"Worst cluster: {worst.city} / {worst.cluster} — {int(worst.n)} orders, {int(worst.late)} late, {worst.compliance:.4%} compliance")
    con.close()

def main():
    raw = pd.read_csv(RAW_FILE)
    stores = pd.read_csv("dark_stores.csv")
    clean_df = clean(raw, stores)
    check(raw, clean_df)
    summarize(clean_df)
if __name__ == "__main__":
    main()

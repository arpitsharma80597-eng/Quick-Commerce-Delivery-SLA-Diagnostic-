
import pandas as pd

def clean_data(raw, stores):
    raw_rows = len(raw)
    dedup = raw.drop_duplicates().copy()
    duplicates_removed = raw_rows - len(dedup)
    tests_removed = int((dedup["customer_id"] == "test_01").sum())
    dedup = dedup.loc[dedup["customer_id"] != "test_01"].copy()
    dedup = dedup.drop(columns=["city"]).merge(stores[["store_id", "city", "cluster"]], on="store_id", how="left", validate="many_to_one")
    if dedup["city"].isna().any() or dedup["cluster"].isna().any():
        raise ValueError("Every order must match a dark store.")
    dedup["order_ts"] = pd.to_datetime(dedup["order_ts"])
    dedup["delivery_minutes"] = pd.to_numeric(dedup["delivery_minutes"], errors="coerce")
    return dedup, {"raw_rows": raw_rows, "duplicates_removed": duplicates_removed,
                   "tests_removed": tests_removed, "clean_rows": len(dedup),
                   "cancelled": int((dedup.status == "cancelled").sum()),
                   "delivered": int((dedup.status == "delivered").sum())}

def main():
    raw = pd.read_csv("orders_raw.csv")
    stores = pd.read_csv("dark_stores.csv")
    clean, rec = clean_data(raw, stores)
    clean.to_csv("orders_clean.csv", index=False)
    print(pd.DataFrame([rec]).to_string(index=False))
if __name__ == "__main__":
    main()

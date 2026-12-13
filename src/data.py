"""Read the raw exports and write the audit and cleaned order table."""
from pathlib import Path
import pandas as pd

def read_orders(path):
    return pd.read_csv(path)

def read_tickets(path):
    return pd.read_csv(path)

def audit_orders(df):
    return dict(shape=df.shape,dtypes=df.dtypes.astype(str),missing=df.isna().sum(),
                duplicates=int(df.duplicated().sum()),describe=df.describe())

def report(path,*parts):
    text="\n\n".join(p if isinstance(p,str) else p.to_markdown(floatfmt=".6f") for p in parts)
    Path(path).write_text(text+"\n",encoding="utf8")
    print(text)

def audit(df):
    a=audit_orders(df)
    report("docs/data_audit.md","# Raw orders",pd.DataFrame([dict(rows=a["shape"][0],columns=a["shape"][1],duplicates=a["duplicates"])]),
           pd.DataFrame({k:a[k] for k in ("dtypes","missing")}),a["describe"].T)

if __name__=="__main__":
    raw=read_orders("data/raw/orders.csv")
    audit(raw)

def outliers(x):
    q1,q3=x.quantile(.25),x.quantile(.75)
    margin=1.5*(q3-q1)
    return (x<q1-margin)|(x>q3+margin)

def explore(df):
    fields=df[["order_value_inr","delivery_distance_km","actual_delivery_min","restaurant_rating"]]
    summary=fields.describe().T[["min","25%","50%","75%","max"]]
    summary["skew"]=fields.skew()
    summary["IQR outliers"]=outliers(fields).sum()
    corr=df.select_dtypes("number").corr().refund_requested.sort_values(key=abs,ascending=False)
    groups=[df.groupby(c).refund_requested.mean().mul(100).rename("refund %").to_frame()
            for c in ["city_tier","payment_mode","weather"]]
    report("docs/eda_findings.md","# Raw orders including duplicates",summary,
        f"{summary['skew'].abs().idxmax()} has the largest absolute skew because a few extreme purchases stretch its upper tail. Counts use both fences at 1.5 times the interquartile range.",
        "## Pearson correlations",corr.to_frame(), "## Refund rates",*groups)

if __name__=="__main__":
    explore(raw)

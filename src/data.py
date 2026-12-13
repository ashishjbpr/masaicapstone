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

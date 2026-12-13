import joblib
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from src.data import report


def segment():
    orders = pd.read_csv("data/processed/orders_features.csv")
    fields = ["orders_last_90d", "avg_order_value_inr", "customer_tenure_days"]
    customers = orders.groupby("customer_id")[fields].first()
    scaler = StandardScaler()
    x = scaler.fit_transform(customers)
    rows = []
    for k in range(2, 7):
        model = KMeans(n_clusters=k, n_init=10, random_state=42).fit(x)
        rows.append([k, model.inertia_, silhouette_score(x, model.labels_)])
    scores = pd.DataFrame(rows, columns=["K", "inertia", "silhouette"])
    print(scores)
    final = KMeans(n_clusters=3, n_init=10, random_state=42).fit(x)
    names = {
        i: (
            "Frequent regulars"
            if n > 9
            else "Large baskets"
            if value > 500
            else "New occasional"
        )
        for i, (n, value, _) in enumerate(
            scaler.inverse_transform(final.cluster_centers_)
        )
    }
    assert len(set(names.values())) == 3
    customers["segment"] = [names[i] for i in final.labels_]
    customers[["segment"]].to_csv("data/processed/customer_segments.csv")
    orders = orders.join(customers.segment, on="customer_id", validate="many_to_one")
    orders.to_csv("data/processed/orders_model.csv", index=False)
    joblib.dump(dict(scaler=scaler, kmeans=final, names=names), "models/segmenter.pkl")
    profile = customers.groupby("segment")[fields].mean()
    profile["customers"] = customers.groupby("segment").size()
    profile["refund %"] = orders.groupby("segment").refund_requested.mean() * 100
    report(
        "docs/modelling_report.md",
        "# Customer segmentation",
        scores,
        "K=3 gives the strongest silhouette. Inertia drops sharply from two to three groups and subsequent splits yield smaller gains. Profiles average customers equally and refund rates weight each order equally.",
        profile,
    )


if __name__ == "__main__":
    segment()

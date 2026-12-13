import math
import re
from functools import lru_cache

import joblib
import numpy as np
import pandas as pd
from nltk.stem import PorterStemmer
from sklearn.feature_extraction.text import (
    ENGLISH_STOP_WORDS,
    CountVectorizer,
    TfidfVectorizer,
)

from src.data import read_tickets, report

stemmer = PorterStemmer()


def clean_text(s):
    s = re.sub(
        r"https?://\S+|www\.\S+|(?:\border\s+)?#?ord\d+\b|[@#]\w+", " ", s.lower()
    )
    return " ".join(re.findall("[a-z]+", s))


def preprocess(s):
    return " ".join(
        stemmer.stem(t) for t in clean_text(s).split() if t not in ENGLISH_STOP_WORDS
    )


def tfidf_manual(corpus, doc_index, term):
    docs = [s.split() if isinstance(s, str) else s for s in corpus]
    d = docs[doc_index]
    df = sum(term in doc for doc in docs)
    return d.count(term) / len(d) * math.log(len(docs) / df) if df and d else 0.0


def vectors(corpus):
    rows = []
    for vec in [CountVectorizer(), TfidfVectorizer()]:
        m = vec.fit_transform(corpus)
        rows.append(
            [
                type(vec).__name__,
                len(vec.vocabulary_),
                str(m.shape),
                100 * (1 - m.nnz / np.prod(m.shape)),
            ]
        )
    i = next(i for i, s in enumerate(corpus) if "refund" in s.split())
    words = corpus[i].split()
    df = sum("refund" in s.split() for s in corpus)
    top = pd.Series(
        {t: tfidf_manual(corpus, i, t) for t in sorted(set(words))}
    ).nlargest(5)
    return [
        pd.DataFrame(rows, columns=["method", "vocabulary", "shape", "zero %"]),
        f"Ticket index {i} after preprocessing — {corpus[i]}. For refund, TF = {words.count('refund')}/{len(words)}, IDF = ln({len(corpus)}/{df}) = {math.log(len(corpus) / df):.8f}. Product = {tfidf_manual(corpus, i, 'refund'):.8f}.",
        top.rename("manual weight").to_frame(),
    ]


def describe(d):
    cleaned = d.ticket_text.map(clean_text)
    assert cleaned.str.fullmatch("[a-z ]*").all()
    examples = pd.DataFrame(
        dict(
            original=d.ticket_text,
            cleaned=cleaned,
            stemmed=d.ticket_text.map(preprocess),
        )
    ).head()
    return [
        "# Ticket routing",
        examples,
        "Porter stemming groups surface forms cheaply for routing. A dictionary lemmatizer keeps the nouns delivery, quality and application intact. Porter produces "
        + ", ".join(stemmer.stem(t) for t in ["delivery", "quality", "application"])
        + ".",
        *vectors(d.ticket_text.map(preprocess).tolist()),
        d.category.value_counts().to_frame(),
    ]


from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline


def fit_sparse(train, y):
    pipe = make_pipeline(
        TfidfVectorizer(preprocessor=preprocess, ngram_range=(1, 2)),
        LogisticRegression(C=5, random_state=42),
    )
    pipe.fit(train, y)
    joblib.dump(pipe, "models/ticket_tfidf_v1.pkl")
    return pipe


def evaluate(y, p, labels):
    r = pd.DataFrame(
        classification_report(y, p, labels=labels, output_dict=True, zero_division=0)
    ).T.loc[[*labels, "macro avg"]]
    cm = pd.DataFrame(
        confusion_matrix(y, p, labels=labels), index=labels, columns=labels
    )
    return r, cm


import torch
from torch import nn

torch.set_num_threads(2)


@lru_cache
def encoder():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(
        "sentence-transformers/all-MiniLM-L6-v2",
        device="cpu",
        revision="1110a243fdf4706b3f48f1d95db1a4f5529b4d41",
    )


def embed(texts):
    vectors = encoder().encode(list(texts), show_progress_bar=False)
    assert vectors.shape[1] == 384
    return vectors


def network():
    return nn.Sequential(
        nn.Linear(384, 96), nn.ReLU(), nn.Dropout(0.25), nn.Linear(96, 6)
    )


def fit_mlp(d, train, test, labels):
    torch.manual_seed(42)
    x = torch.from_numpy(embed(d.ticket_text.map(clean_text)))
    y = torch.tensor(np.searchsorted(labels, d.category), dtype=torch.long)
    model = network()
    optimizer = torch.optim.Adam(model.parameters(), lr=0.01)
    loss_fn = nn.CrossEntropyLoss()
    losses = []
    model.train()
    for epoch in range(1, 101):
        optimizer.zero_grad()
        logits = model(x[train])
        loss = loss_fn(logits, y[train])
        loss.backward()
        optimizer.step()
        if epoch % 10 == 0:
            losses.append([epoch, loss.item()])
    model.eval()
    with torch.no_grad():
        pred = model(x).argmax(1).numpy()
    torch.save(
        dict(weights=model.state_dict(), labels=labels.tolist()),
        "models/ticket_mlp_v1.pt",
    )
    return labels[pred], pd.DataFrame(losses, columns=["epoch", "loss"])


def train():
    d = read_tickets("data/raw/tickets.csv")
    labels = np.unique(d.category)
    tr, te = train_test_split(
        d.index.to_numpy(), random_state=42, stratify=d.category, test_size=0.2
    )
    pipe = fit_sparse(d.ticket_text.iloc[tr], d.category.iloc[tr])
    neural, losses = fit_mlp(d, tr, te, labels)
    truth = d.category.to_numpy()
    predictions = {"TF-IDF": pipe.predict(d.ticket_text.iloc[te]), "MLP": neural[te]}
    parts = describe(d)
    parts += [
        "## Shared holdout",
        "The stratified split uses seed 42. Rows are true categories and columns are predicted categories. Both classifiers use only training labels.",
        "## Network",
        "Adam uses learning rate 0.01. Dropout of 0.25 discourages reliance on individual hidden units. Cross-entropy consumes raw logits and integer labels.",
        losses,
    ]
    results = {}
    for name, pred in predictions.items():
        scores, cm = evaluate(truth[te], pred, labels)
        results[name] = scores["f1-score"]
        parts += [f"## {name}", scores, cm]
    compare = pd.DataFrame(results)
    ranking = compare.loc["macro avg"].sort_values(ascending=False).index
    errors = {}
    for name in ranking:
        for idx, pred in zip(te, predictions[name]):
            s = d.ticket_text.iloc[idx]
            if truth[idx] != pred and s not in errors:
                why = (
                    "Second complaint points toward " + pred
                    if "also" in s.lower()
                    else "Overlapping cues between " + truth[idx] + " and " + pred
                )
                errors[s] = [name, s, truth[idx], pred, why]
            if len(errors) >= 5:
                break
        if len(errors) >= 5:
            break
    train_score = evaluate(truth[tr], neural[tr], labels)[0].loc[
        "macro avg", "f1-score"
    ]
    parts += [
        "## F1 comparison",
        compare,
        f"Loss falls from {losses.loss.iloc[0]:.6f} at epoch 10 to {losses.loss.iloc[-1]:.6f} at epoch 100, showing fit to the training examples. Training macro-F1 {train_score:.6f} versus test {compare.loc['macro avg', 'MLP']:.6f} suggests some overfitting to template wording.",
        pd.DataFrame(
            errors.values(),
            columns=["model", "ticket", "true", "predicted", "likely cause"],
        ),
        f"Route with {ranking[0]} because it leads on macro-F1, which weights all six queues equally. This mandated test-set decision biases the reported routing estimate upward.",
    ]
    report("docs/text_report.md", *parts)
    with open("models/router.txt", "w") as f:
        f.write(ranking[0])


if __name__ == "__main__":
    from src.text import train as run_training

    run_training()


@lru_cache
def router():
    with open("models/router.txt") as f:
        if f.read().strip() == "TF-IDF":
            return joblib.load("models/ticket_tfidf_v1.pkl"), None
    checkpoint = torch.load(
        "models/ticket_mlp_v1.pt", map_location="cpu", weights_only=True
    )
    model = network()
    model.load_state_dict(checkpoint["weights"])
    return model.eval(), checkpoint["labels"]


def classify_ticket(text):
    model, labels = router()
    if labels is None:
        p = model.predict_proba([text])[0]
        labels = model.classes_
    else:
        with torch.no_grad():
            p = model(torch.from_numpy(embed([clean_text(text)]))).softmax(1)[0].numpy()
    return str(labels[p.argmax()]), float(p.max())

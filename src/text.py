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
        "Porter stemming groups surface forms cheaply for routing. A dictionary lemmatizer keeps the nouns delivery, quality and money intact. Porter produces "
        + ", ".join(stemmer.stem(t) for t in ["delivery", "quality", "money"])
        + ".",
        *vectors(d.ticket_text.map(preprocess).tolist()),
        d.category.value_counts().to_frame(),
    ]


from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix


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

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

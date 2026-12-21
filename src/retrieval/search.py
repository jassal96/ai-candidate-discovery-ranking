"""Sparse cosine and BM25 over one ordered corpus, without an N×N matrix."""

import re

import numpy as np
from sklearn.feature_extraction.text import CountVectorizer, TfidfTransformer

TOKEN = re.compile(r"(?u)[\w]+(?:[./-][\w]+)*(?:\+\+|#)?")


def tokens(text):
    return TOKEN.findall(text.casefold())


def lexical_scores(documents, query):
    """Okapi BM25 with positive IDF and a query-specific saturation bound."""
    if not tokens(query):
        raise ValueError("Include words in the job description")
    counts = CountVectorizer(analyzer=tokens)
    matrix = counts.fit_transform(documents)
    query_counts = counts.transform([query])
    if not query_counts.nnz:
        return np.zeros(len(documents)), np.zeros(len(documents))
    transform = TfidfTransformer(sublinear_tf=True)
    weighted = transform.fit_transform(matrix)
    cosine = (weighted @ transform.transform(query_counts).T).toarray().ravel()
    lengths = np.asarray(matrix.sum(axis=1)).ravel()
    k1, b = 1.5, 0.75
    scale = k1 * (1 - b + b * lengths / lengths.mean())
    # Only materialize the observed term-document pairs for unique query terms.
    hit = matrix[:, query_counts.indices].tocoo()
    df = np.bincount(hit.col, minlength=hit.shape[1])
    idf = np.log1p((len(documents) - df + 0.5) / (df + 0.5))
    values = idf[hit.col] * hit.data / (hit.data + scale[hit.row])
    bm25 = np.bincount(hit.row, weights=values, minlength=len(documents)) / idf.sum()
    return bm25, np.clip(cosine, 0, 1)

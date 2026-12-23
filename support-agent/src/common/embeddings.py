"""Embedding backends: OpenAI, or a local TF-IDF stand-in for offline runs."""
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from . import config

class LocalEmbedder:
    def __init__(self, corpus):
        # word-level only: character n-grams gave off-topic queries misleading scores on the dev set
        self.vec = TfidfVectorizer(stop_words="english", sublinear_tf=True).fit(corpus)
        self.tokens = 0

    def __call__(self, texts):
        self.tokens += sum(len(t) // 4 for t in texts)
        m = self.vec.transform(texts).toarray()
        return m / (np.linalg.norm(m, axis=1, keepdims=True) + 1e-9)

class OpenAIEmbedder:
    def __init__(self, corpus):
        from openai import OpenAI
        self.client = OpenAI(timeout=30, max_retries=3)
        self.tokens = 0

    def __call__(self, texts):
        r = self.client.embeddings.create(model=config.EMBED_MODEL, input=texts)
        self.tokens += r.usage.total_tokens
        m = np.array([d.embedding for d in r.data])
        return m / np.linalg.norm(m, axis=1, keepdims=True)

def make_embedder(corpus):
    return (OpenAIEmbedder if config.MODE == "openai" else LocalEmbedder)(corpus)

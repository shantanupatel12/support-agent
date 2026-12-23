"""Task 1: knowledge base, chunking, embedding and the retrieve tool."""
import json, math, re
from collections import Counter
from functools import lru_cache
from src.common import config
from src.common.embeddings import make_embedder

def _words(t):
    return [w.rstrip("s") for w in re.findall(r"[a-z0-9]+", t.lower())]

class KnowledgeBase:
    def __init__(self, strategy=None):
        self.strategy = strategy or config.RETRIEVER
        self.articles = {p.stem: p.read_text() for p in sorted(config.KB_DIR.glob("*.md"))}
        self.meta = {}
        self.owners, chunks = [], []
        for aid, text in self.articles.items():
            head, body = text.split("\n", 1)
            lines = body.strip().split("\n")
            title = lines[0].lstrip("# ")
            paras = [p.strip() for p in "\n".join(lines[1:]).split("\n\n") if p.strip()]
            self.meta[aid] = {"category": head.split(":")[1].strip(), "title": title, "policy": paras[0]}
            # baseline = one vector per article; hybrid = title-prefixed paragraph chunks
            parts = [text[:2000]] if self.strategy == "baseline" else [f"{title}. {p}" for p in paras]
            chunks += parts
            self.owners += [aid] * len(parts)
        self.embed = make_embedder(chunks)
        self.matrix = self.embed(chunks)
        self.docs = {a: Counter(_words(t)) for a, t in self.articles.items()}
        self.df = Counter(w for d in self.docs.values() for w in d)

    def _bm25(self, query):
        n = len(self.docs)
        avg = sum(sum(d.values()) for d in self.docs.values()) / n
        out = {}
        for aid, d in self.docs.items():
            length, s = sum(d.values()), 0.0
            for w in set(_words(query)):
                if len(w) > 2 and d[w]:
                    idf = math.log(1 + (n - self.df[w] + .5) / (self.df[w] + .5))
                    s += idf * d[w] * 2.2 / (d[w] + 1.2 * (.25 + .75 * length / avg))
            out[aid] = s
        return out

    def search(self, query, k=3):
        """Return [{id, score, text}]. score is cosine similarity (used for confidence)."""
        sims = self.matrix @ self.embed([query])[0]
        best = {}
        for aid, s in zip(self.owners, sims):
            best[aid] = max(best.get(aid, -1.0), float(s))
        rank = dict(best)
        if self.strategy == "hybrid":
            bm = self._bm25(query)
            top = max(bm.values()) or 1.0
            rank = {a: 0.7 * best[a] + 0.3 * bm[a] / top * max(best.values()) for a in best}
        ids = sorted(rank, key=rank.get, reverse=True)[:k]
        return [{"id": a, "score": round(best[a], 3), "text": self.articles[a][:500]} for a in ids]

@lru_cache(maxsize=4)
def get_kb(strategy=None):
    return KnowledgeBase(strategy)

def retrieve(query: str, k: int = 3) -> str:
    return json.dumps(get_kb().search(query, k))

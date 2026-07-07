from rank_bm25 import BM25Okapi
from rag_core import build_index, hybrid_search

docs, embeddings = build_index("docs")
texts = [d["text"] for d in docs]
bm25 = BM25Okapi([t.lower().split() for t in texts])

query = "ConfigMap"
print("=== HYBRID (смысл + слова) ===")
for d in hybrid_search(query, docs, embeddings, bm25, k=3):
    print("-", d["text"][:110].replace("\n", " "))
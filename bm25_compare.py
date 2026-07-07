from rank_bm25 import BM25Okapi
from rag_core import build_index, retrieve

docs, embeddings = build_index("docs")        # из кеша, мгновенно
texts = [d["text"] for d in docs]

# строим BM25-индекс: каждый кусок разбит на слова
tokenized = [t.lower().split() for t in texts]
bm25 = BM25Okapi(tokenized)

query = "ConfigMap"

print("=== DENSE (по смыслу) ===")
for d in retrieve(query, docs, embeddings, k=3):
    print("-", d["text"][:110].replace("\n", " "))

print("\n=== BM25 (по словам) ===")
for chunk in bm25.get_top_n(query.lower().split(), texts, n=3):
    print("-", chunk[:110].replace("\n", " "))
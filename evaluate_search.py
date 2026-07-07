from rank_bm25 import BM25Okapi
from rag_core import build_index, retrieve, hybrid_search

docs, embeddings = build_index("docs")
texts = [d["text"] for d in docs]
bm25 = BM25Okapi([t.lower().split() for t in texts])

# вопрос + слово, которое должно быть в правильном куске
test_set = [
    {"question": "how do I store configuration data for pods?", "expected": "configmap"},
    {"question": "how are passwords and tokens stored securely?", "expected": "secret"},
    {"question": "how to automatically scale the number of pods?", "expected": "autoscal"},
    {"question": "how to isolate resources between teams?", "expected": "namespace"},
    {"question": "what happens when a container crashes?", "expected": "restart"},
]

def hit_rate(method):
    hits = 0
    for item in test_set:
        if method == "dense":
            found = retrieve(item["question"], docs, embeddings, k=3)
        else:
            found = hybrid_search(item["question"], docs, embeddings, bm25, k=3)
        ok = False
        for d in found:
            if item["expected"] in d["text"].lower():
                ok = True
        if ok:
            hits = hits + 1
    return hits

total = len(test_set)
print(f"Dense:  {hit_rate('dense')} из {total}")
print(f"Hybrid: {hit_rate('hybrid')} из {total}")
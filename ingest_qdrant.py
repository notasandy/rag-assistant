from rag_core import build_index
from qdrant_store import QdrantStore

docs, embeddings = build_index("docs")
store = QdrantStore()
store.recreate_collection()
store.add(docs, embeddings)
print("залито точек:", len(docs))

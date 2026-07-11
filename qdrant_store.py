from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
import os


class QdrantStore:
    def __init__(self, collection_name="k8s_docs", vector_size=384, host=None, port=6333):
        host = host or os.getenv("QDRANT_HOST", "localhost")
        self.client = QdrantClient(host=host, port=port, timeout=60)
        self.collection_name = collection_name
        self.vector_size = vector_size

    def recreate_collection(self):
        self.client.recreate_collection(
            collection_name=self.collection_name,
            vectors_config=VectorParams(size=self.vector_size,
                                        distance=Distance.COSINE),
        )

    def add(self, chunks, embeddings, batch_size=500):
        points = []
        for i, (chunk, vector) in enumerate(zip(chunks, embeddings)):
            points.append(
                PointStruct(
                    id=i,
                    vector=vector.tolist() if hasattr(vector, "tolist") else vector,
                    payload=chunk,
                )
            )
        # шлём пачками по batch_size, чтобы не упереться в лимит размера запроса
        for start in range(0, len(points), batch_size):
            batch = points[start:start + batch_size]
            self.client.upsert(collection_name=self.collection_name, points=batch)

    def search(self, query_vector, k=5):
        result = self.client.query_points(
            collection_name=self.collection_name,
            query=query_vector.tolist(),
            limit=k,
        )
        return [(point.id, point.payload, point.score) for point in result.points]

if __name__ == "__main__":
    from rag_core import model

    store = QdrantStore()
    q = model.encode("как работает scheduler в kubernetes")   # вектор ВОПРОСА
    hits = store.search(q, k=3)

    for doc_id, payload, score in hits:
        print(round(score, 3), "—", payload["source"])
        print(payload["text"][:150])
        print("---")
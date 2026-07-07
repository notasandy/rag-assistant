from rag_core import build_index, retrieve

docs, embeddings = build_index("docs")
print("Кусков в индексе:", len(docs))

question = "как перезапустить упавший контейнер?"
found = retrieve(question, docs, embeddings, k=3)

print("\nВопрос:", question)
for d in found:
    print("\n[источник:", d["source"], "]")
    print(d["text"][:200])
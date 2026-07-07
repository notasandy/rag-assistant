from rag_core import model, load_chunks, retrieve

chunks = load_chunks("doc.txt")
chunk_embeddings = model.encode(chunks)

# тестовый набор: вопрос + фраза, которая ДОЛЖНА быть в правильном куске
test_set = [
    {"question": "как перезапустить упавший контейнер?", "expected": "restarts containers"},
    {"question": "что такое Pod?", "expected": "smallest deployable unit"},
    {"question": "что управляет узлами кластера?", "expected": "control plane manages"},
]

hits = 0
for item in test_set:
    retrieved = retrieve(item["question"], chunks, chunk_embeddings)
    found = False
    for chunk in retrieved:
        if item["expected"] in chunk:
            found = True
    if found:
        hits = hits + 1
        print("OK  ", item["question"])
    else:
        print("MISS", item["question"])

print(f"\nТочность retrieval: {hits} из {len(test_set)}")
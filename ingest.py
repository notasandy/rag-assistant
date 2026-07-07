from rag_core import load_all_docs

docs = load_all_docs("docs")
print("Всего кусков:", len(docs))

sources = set()
for d in docs:
    sources.add(d["source"])
print("Из файлов:", len(sources))

print("\nПример куска:")
print("  источник:", docs[0]["source"])
print("  текст:   ", docs[0]["text"][:150])
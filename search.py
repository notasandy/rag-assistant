from sentence_transformers import SentenceTransformer, util

model = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")

def split_into_chunks(text, size=150):
    sentences = text.split(". ")
    chunks = []
    current = ""
    for sentence in sentences:
        if len(current) + len(sentence) < size:
            current = current + sentence + ". "
        else:
            chunks.append(current)
            current = sentence + ". "
    chunks.append(current)
    return chunks

with open("doc.txt", "r", encoding="utf-8") as f:
    text = f.read()
chunks = split_into_chunks(text)

chunk_embeddings = model.encode(chunks)

question = "как перезапустить упавший контейнер?"
question_embedding = model.encode(question)

scores = util.cos_sim(question_embedding, chunk_embeddings)[0]


best_index = scores.argmax().item()
print("Вопрос:", question)
print("\nСамый релевантный кусок:")
print(chunks[best_index])
print("\nБлизость:", scores[best_index].item())
import os
from dotenv import load_dotenv
from groq import Groq
from rag_core import model, load_chunks, retrieve

load_dotenv()
groq_client = Groq(api_key=os.environ["GROQ_API_KEY"])

# готовим индекс
chunks = load_chunks("doc.txt")
chunk_embeddings = model.encode(chunks)

# вопрос → retrieval
question = "как перезапустить упавший контейнер?"
found = retrieve(question, chunks, chunk_embeddings, k=3)

context = ""
sources = []
for chunk in found:
    context = context + chunk + "\n\n"
    sources.append(chunk)

# генерация по контексту
prompt = f"""Ответь на вопрос, опираясь ТОЛЬКО на контекст ниже.
Если в контексте нет ответа — так и скажи.

Контекст:
{context}

Вопрос: {question}"""

answer = groq_client.chat.completions.create(
    model="openai/gpt-oss-20b",
    messages=[{"role": "user", "content": prompt}],
)

print("Ответ:", answer.choices[0].message.content)
print("\n--- Источники ---")
for source in sources:
    print("•", source)
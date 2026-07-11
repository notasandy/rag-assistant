import glob
import os
import json
from groq import Groq
from rank_bm25 import BM25Okapi
import numpy as np
import re
from sentence_transformers import SentenceTransformer, util
from pypdf import PdfReader
from docx import Document
from dotenv import load_dotenv
from qdrant_store import QdrantStore
load_dotenv()

model = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")

def split_into_chunks(text, size=400, overlap=1):
    sentences = text.split(". ")
    chunks = []
    current = []
    for sentence in sentences:
        current.append(sentence)
        if len(". ".join(current)) >= size:
            chunks.append(". ".join(current))
            current = current[-overlap:]      # хвост переносим в следующий кусок
    if current:
        chunks.append(". ".join(current))
    return chunks

def read_file(path):
    if path.endswith(".pdf"):
        reader = PdfReader(path)
        text = ""
        for page in reader.pages:
            text = text + (page.extract_text() or "") + "\n"
        return text
    elif path.endswith(".docx"):
        doc = Document(path)
        text = ""
        for para in doc.paragraphs:
            text = text + para.text + "\n"
        return text
    else:  # .md, .txt
        with open(path, "r", encoding="utf-8") as f:
            return f.read()

def load_all_docs(folder):
    docs = []
    paths = glob.glob(os.path.join(folder, "**", "*"), recursive=True)
    for path in paths:
        if not path.endswith((".md", ".pdf", ".docx")):
            continue
        try:
            text = read_file(path)
        except Exception as e:
            print(f"Пропускаю {path}: {e}")
            continue
        text = clean_markdown(text)
        for chunk in split_into_chunks(text):
            if len(chunk.strip()) < 30:
                continue
            docs.append({"text": chunk, "source": path})
    return docs

def clean_markdown(text):
    text = re.sub(r"\{\{[<%].*?[%>]\}\}", "", text)       # убрать Hugo-шорткоды {{< ... >}}
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)   # ссылки [текст](url) -> текст
    return text

def build_index(folder, cache="index"):
    emb_path = cache + "_emb.npy"
    docs_path = cache + "_docs.json"
    # если кеш уже есть — грузим с диска, НЕ пересчитываем
    if os.path.exists(emb_path) and os.path.exists(docs_path):
        embeddings = np.load(emb_path)
        with open(docs_path, "r", encoding="utf-8") as f:
            docs = json.load(f)
        return docs, embeddings
    # иначе считаем эмбеддинги и сохраняем
    docs = load_all_docs(folder)
    texts = [d["text"] for d in docs]
    embeddings = model.encode(texts, show_progress_bar=True)
    np.save(emb_path, embeddings)
    with open(docs_path, "w", encoding="utf-8") as f:
        json.dump(docs, f, ensure_ascii=False)
    return docs, embeddings

def retrieve(question, chunks, chunk_embeddings, k=2):
    q_emb = model.encode(question)
    scores = util.cos_sim(q_emb, chunk_embeddings)[0]
    top = scores.topk(k)
    result = []
    for i in top.indices:
        result.append(chunks[i.item()])
    return result

def hybrid_search(query, docs, embeddings, bm25, k=3):
    # dense-баллы (по смыслу)
    q_emb = model.encode(query)
    dense = util.cos_sim(q_emb, embeddings)[0].numpy()
    # sparse-баллы (BM25, по словам)
    sparse = np.array(bm25.get_scores(query.lower().split()))
    # нормализуем оба в шкалу 0..1, чтобы они были сравнимы
    dense_n = (dense - dense.min()) / (dense.max() - dense.min() + 1e-9)
    sparse_n = (sparse - sparse.min()) / (sparse.max() - sparse.min() + 1e-9)
    # складываем и берём топ
    combined = dense_n + sparse_n
    top_idx = combined.argsort()[::-1][:k]
    result = []
    for i in top_idx:
        result.append(docs[i])
    return result

class RagAssistant:
    def __init__(self, folder="docs", cache="index"):
            self.store = QdrantStore()
            self.docs, _ = build_index(folder, cache)      # корпус из кэша: нужен для BM25 и маппинга id->кусок
            texts = [d["text"] for d in self.docs]
            self.bm25 = BM25Okapi([t.lower().split() for t in texts])
            self.groq = Groq(api_key=os.environ["GROQ_API_KEY"])

    def search(self, question, k=5, candidates=30, rrf_k=60):
        # dense: id-шники из Qdrant по убыванию смысловой похожести
        q = model.encode(question)
        dense_hits = self.store.search(q, candidates)
        dense_ids = [doc_id for doc_id, _, _ in dense_hits]
        # sparse: id-шники из BM25 по убыванию словесного совпадения
        bm25_scores = self.bm25.get_scores(question.lower().split())
        sparse_ids = [int(i) for i in np.argsort(bm25_scores)[::-1][:candidates]]
        # RRF: складываем обратные ранги из обоих списков
        scores = {}
        for rank, doc_id in enumerate(dense_ids):
            scores[doc_id] = scores.get(doc_id, 0) + 1 / (rrf_k + rank)
        for rank, doc_id in enumerate(sparse_ids):
            scores[doc_id] = scores.get(doc_id, 0) + 1 / (rrf_k + rank)
        top_ids = sorted(scores, key=scores.get, reverse=True)[:k]
        # к каждому куску прикладываем его RRF-скор
        return [{**self.docs[i], "score": round(scores[i], 4)} for i in top_ids]

    def _sources(self, found):
        # богатые источники для UI: номер, путь, скор, превью текста
        return [
            {
                "n": i + 1,
                "path": d["source"],
                "score": round(d.get("score", 0), 3),
                "preview": " ".join(d["text"].split())[:160],
            }
            for i, d in enumerate(found)
        ]

    def _prompt(self, question, found):
        context = "".join(d["text"] + "\n\n" for d in found)
        return f"""Ответь на вопрос, опираясь ТОЛЬКО на контекст ниже, обычным текстом без markdown.
Если ответа в контексте нет — коротко скажи об этом.

Контекст:
{context}

Вопрос: {question}"""

    def answer(self, question, k=5):
        found = self.search(question, k)
        prompt = self._prompt(question, found)
        response = self.groq.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[{"role": "user", "content": prompt}],
        )
        sources = []
        for d in found:
            if d["source"] not in sources:
                sources.append(d["source"])
        return response.choices[0].message.content, sources

    def answer_stream(self, question, k=5):
        found = self.search(question, k)
        sources = self._sources(found)          # знаем сразу — вернём для заголовка
        prompt = self._prompt(question, found)

        def gen():
            stream = self.groq.chat.completions.create(
                model="openai/gpt-oss-20b",
                messages=[{"role": "user", "content": prompt}],
                stream=True,
            )
            for chunk in stream:
                delta = chunk.choices[0].delta.content
                if delta:
                    yield delta

        return sources, gen()

    def reindex(self, docs, embeddings):
        # заменяем базу знаний: и в Qdrant, и в памяти (BM25), синхронно
        self.store.recreate_collection()
        self.store.add(docs, embeddings)
        self.docs = docs
        self.bm25 = BM25Okapi([d["text"].lower().split() for d in docs])

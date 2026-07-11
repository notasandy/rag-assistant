FROM python:3.13-slim

WORKDIR /app

# CPU-torch отдельно (иначе подтянется тяжёлая GPU-сборка)
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu

# зависимости (копируем первыми — для кеширования слоёв)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# заранее качаем модель эмбеддингов внутрь образа
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')"

# python-multipart нужен FastAPI для приёма загружаемых файлов (UploadFile)
RUN pip install --no-cache-dir python-multipart

# код и данные
COPY rag_core.py app.py qdrant_store.py ingest_qdrant.py ./
COPY index_emb.npy index_docs.json ./

EXPOSE 8000
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]

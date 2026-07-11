# RAG Ассистент — чат с вашими документами

Fullstack RAG-приложение: загрузи свои документы (PDF / DOCX / TXT), задавай вопросы и
получай ответы **строго по загруженному тексту** — со стримингом и ссылками на источники.
Документация Kubernetes подключена как демо-набор, чтобы попробовать сразу.

Собрано по слоям, с пониманием каждого решения — не «чат с PDF», а сервис, который можно защитить построчно.

## Возможности

- **Гибридный поиск**: dense (Qdrant, по смыслу) + sparse (BM25, по словам), объединение через **RRF**.
- **Стриминг ответа** — текст печатается по мере генерации (как в ChatGPT).
- **Источники** к каждому ответу: файл, релевантность, превью фрагмента.
- **Загрузка документов** через UI (drag-and-drop) — заменяет базу знаний на лету.
- **REST API** на FastAPI + **React-фронтенд** (Vite).
- Запуск бэкенда одной командой в **Docker Compose** (app + Qdrant).

## Архитектура

```
вопрос
  → эмбеддинг (paraphrase-multilingual-MiniLM-L12-v2, 384-dim, cosine)
  → гибридный поиск: Qdrant (dense) + BM25 (sparse), RRF-фьюжн, top-5
  → контекст + промпт «отвечай только по нему»
  → LLM (Groq, gpt-oss-20b), потоковая генерация
  → ответ + источники
```

## Стек

Python · FastAPI · Qdrant · sentence-transformers · rank-bm25 · Groq · Docker / Compose ·
React (Vite) · IBM Plex

## Запуск

Нужен Docker и Groq API-ключ ([console.groq.com](https://console.groq.com)).

**Бэкенд:**
```bash
cp .env.example .env      # вписать GROQ_API_KEY
docker compose up --build -d
docker compose run --rm app python ingest_qdrant.py   # один раз залить демо-набор
```
API поднимется на `http://localhost:8000` (интерактивная документация — `/docs`).

**Фронтенд:**
```bash
cd frontend
npm install
npm run dev
```
Откроется `http://localhost:5173`.

## API

- `POST /ask` — ответ целиком: `{answer, sources}`.
- `POST /ask/stream` — стриминг ответа (тело), источники в заголовке `X-Sources`.
- `POST /upload` — загрузка документа (`file`, опционально `name`) → переиндексация базы.

## Структура

- `rag_core.py` — ядро: чанкинг, эмбеддинги, гибридный поиск (RRF), класс `RagAssistant`.
- `qdrant_store.py` — обёртка над Qdrant (коллекция, батчевая заливка, поиск).
- `app.py` — FastAPI-слой (`/ask`, `/ask/stream`, `/upload`).
- `ingest_qdrant.py` — заливка корпуса в Qdrant.
- `frontend/` — React-интерфейс (чат, стриминг, источники, загрузка, история).
- `Dockerfile`, `docker-compose.yml` — контейнеризация app + Qdrant.

## Ограничения и что дальше

- BM25 живёт в памяти; полностью «в базе» гибрид — через нативные sparse-векторы Qdrant.
- Дальнейшие шаги: reranking, автоматическая оценка качества (RAGAS).

# 🔍 RAG Ассистент — чат с вашими документами

> Загрузи свои PDF / DOCX / TXT, задавай вопросы — получай ответы **строго по загруженному тексту**, со стримингом и ссылками на источники. Не «чат с PDF», а fullstack-сервис, собранный по слоям и понятный построчно. Документация Kubernetes подключена как демо, чтобы попробовать сразу.

![RAG Ассистент — интерфейс](assets/screenshot.png)

## Что умеет

| Возможность | Как сделано |
| --- | --- |
| 🔎 **Гибридный поиск** | dense (Qdrant, по смыслу) + sparse (BM25, по словам), объединение через **RRF** с весами |
| ⚡ **Стриминг ответа** | текст печатается по мере генерации, как в ChatGPT |
| 📎 **Загрузка документов** | drag-and-drop в UI, база знаний переиндексируется на лету |
| 🧾 **Источники** | к каждому ответу — файл, релевантность и превью фрагмента |
| 🧩 **Fullstack** | FastAPI-бэкенд + React-фронтенд (Vite), запуск в Docker Compose |

## Как работает

```
вопрос
  → эмбеддинг (paraphrase-multilingual-MiniLM-L12-v2 · 384-dim · cosine)
  → гибридный поиск: Qdrant (dense) + BM25 (sparse) → RRF-фьюжн → top-5
  → контекст + промпт «отвечай только по нему»
  → LLM (Groq · gpt-oss-20b), потоковая генерация
  → ответ + источники
```

## Стек

`Python` · `FastAPI` · `Qdrant` · `sentence-transformers` · `rank-bm25` · `Groq` · `Docker Compose` · `React (Vite)` · `IBM Plex`

## Быстрый старт

Нужен Docker и бесплатный Groq API-ключ ([console.groq.com](https://console.groq.com)).

**Бэкенд + векторная база:**
```bash
cp .env.example .env      # вписать GROQ_API_KEY
docker compose up --build -d
docker compose run --rm app python ingest_qdrant.py   # один раз залить демо-набор
```
API — `http://localhost:8000` (Swagger — `/docs`).

**Фронтенд:**
```bash
cd frontend
npm install
npm run dev               # http://localhost:5173
```

## API

| Метод | Что делает |
| --- | --- |
| `POST /ask` | ответ целиком: `{answer, sources}` |
| `POST /ask/stream` | стриминг ответа (тело), источники в заголовке `X-Sources` |
| `POST /upload` | загрузка документа (`file`, опц. `name`) → переиндексация базы |

## Структура

```
rag_core.py        ядро: чанкинг, эмбеддинги, гибридный поиск (RRF), RagAssistant
qdrant_store.py    обёртка над Qdrant (коллекция, батчевая заливка, поиск)
app.py             FastAPI (/ask, /ask/stream, /upload)
ingest_qdrant.py   заливка корпуса в Qdrant
frontend/          React-интерфейс (чат, стриминг, источники, загрузка, история)
Dockerfile · docker-compose.yml
```

## Ограничения и что дальше

- BM25 живёт в памяти; полностью «в базе» гибрид — через нативные sparse-векторы Qdrant.
- В планах: reranking и автоматическая оценка качества (RAGAS).

## Лицензия

MIT — см. [LICENSE](LICENSE).

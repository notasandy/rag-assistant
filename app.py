import os
import json
import tempfile
import logging
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from rag_core import RagAssistant, read_file, split_into_chunks, clean_markdown, model

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("rag")

assistant = RagAssistant("docs", cache="index")
logger.info("Ассистент готов")

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Sources"],
)


class Question(BaseModel):
    text: str


@app.post("/ask")
def ask(question: Question):
    logger.info(f"Вопрос: {question.text}")
    try:
        answer, sources = assistant.answer(question.text)
        return {"answer": answer, "sources": sources}
    except Exception as e:
        logger.error(f"Ошибка: {e}")
        raise HTTPException(status_code=500, detail="Не удалось обработать запрос")


@app.post("/ask/stream")
def ask_stream(question: Question):
    logger.info(f"Вопрос (стрим): {question.text}")
    sources, gen = assistant.answer_stream(question.text)
    return StreamingResponse(
        gen,
        media_type="text/plain",
        headers={"X-Sources": json.dumps(sources)},
    )


@app.post("/upload")
async def upload(file: UploadFile = File(...), name: str = Form(None)):
    label = name or file.filename          # отображаемое имя (показывается в источниках)
    logger.info(f"Загрузка файла: {file.filename} как «{label}»")
    suffix = os.path.splitext(file.filename)[1]
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(await file.read())
        tmp_path = tmp.name
    try:
        text = clean_markdown(read_file(tmp_path))
        docs = [
            {"text": c, "source": label}
            for c in split_into_chunks(text)
            if len(c.strip()) >= 30
        ]
        if not docs:
            raise HTTPException(status_code=400, detail="Не удалось извлечь текст из файла")
        embeddings = model.encode([d["text"] for d in docs])
        assistant.reindex(docs, embeddings)
        return {"filename": label, "chunks": len(docs)}
    finally:
        os.remove(tmp_path)

import os
import logging
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from rag_core import RagAssistant

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("rag")

assistant = RagAssistant("docs", cache="index")
logger.info("Ассистент готов")

app = FastAPI()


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

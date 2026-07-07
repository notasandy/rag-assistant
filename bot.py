import os
import asyncio
import logging
from dotenv import load_dotenv
from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from rag_core import RagAssistant

load_dotenv()
TOKEN = os.environ["TELEGRAM_TOKEN"]

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("bot")

assistant = RagAssistant("docs_demo", cache="demo_index")   # весь RAG — один объект
logger.info("Ассистент готов")

async def start(update, context):
    await update.message.reply_text(
        "Привет! Я отвечаю на вопросы по нашим документам. "
        "Просто напишите вопрос — я найду ответ и покажу источник."
    )

async def help_command(update, context):
    await update.message.reply_text("Задайте вопрос по документам — отвечу по ним, с источником. Нет ответа — честно скажу.")

async def handle_message(update, context):
    question = update.message.text
    logger.info(f"Вопрос: {question}")
    await update.message.chat.send_action(ChatAction.TYPING)
    try:
        answer, sources = await asyncio.to_thread(assistant.answer, question)
        text = answer + "\n\n📎 Источники:\n" + "\n".join(sources)
        await update.message.reply_text(text)
    except Exception as e:
        logger.error(f"Ошибка: {e}")
        await update.message.reply_text("Упс, что-то пошло не так. Попробуйте ещё раз чуть позже.")

def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.run_polling()

if __name__ == "__main__":
    main()
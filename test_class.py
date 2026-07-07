from rag_core import RagAssistant

assistant = RagAssistant("docs")                      # поднимаем ассистента (коннект к базе + Groq)
answer, sources = assistant.answer("как работает scheduler")

print("ОТВЕТ:", answer)
print("ИСТОЧНИКИ:", sources)
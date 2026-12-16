from langchain_ollama import ChatOllama


def get_llm():
    return ChatOllama(
        model="qwen2.5-coder:3b",
        temperature=0,
        num_ctx=3072,
        num_predict=1536,
        keep_alive=0
    )
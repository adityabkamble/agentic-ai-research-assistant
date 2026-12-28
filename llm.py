"""Groq LLM via LangChain. Key comes from the caller or GROQ_API_KEY env.

No key is ever hard-coded. On Streamlit Cloud, set GROQ_API_KEY in the
app Secrets; locally, export it or paste it in the sidebar (BYOK).
"""

import os

DEFAULT_MODEL = "openai/gpt-oss-20b"


def get_llm(api_key=None, model=None):
    key = api_key or os.getenv("GROQ_API_KEY")
    if not key:
        return None
    from langchain_groq import ChatGroq

    chat = ChatGroq(api_key=key, model=model or os.getenv("GROQ_MODEL", DEFAULT_MODEL),
                    temperature=0.2)
    return lambda prompt: chat.invoke(prompt).content

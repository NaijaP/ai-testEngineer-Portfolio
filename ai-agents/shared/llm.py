"""One place that decides which chat model the agents and the judge use."""
import os

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()  # optional: lets you keep GOOGLE_API_KEY in ai-agents/.env (ignored by git)

# Use a model name from AI Studio's list. Override per run with: $env:AGENT_MODEL = "..."
DEFAULT_MODEL = "gemini-3.5-flash-lite"
MODEL_NAME = os.getenv("AGENT_MODEL", DEFAULT_MODEL)


def get_llm(max_tokens: int | None = None):
    return ChatGoogleGenerativeAI(model=MODEL_NAME, max_tokens=max_tokens)
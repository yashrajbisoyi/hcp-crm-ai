"""
Thin wrapper around Groq-hosted LLMs via langchain-groq.

Primary model: gemma2-9b-it  (fast, cheap -> used for the main agent loop / tool routing)
Fallback/heavier reasoning model: llama-3.3-70b-versatile (used for the
`suggest_next_best_action` tool where deeper reasoning over interaction
history is useful, and as an automatic fallback if the primary model
errors out or is rate-limited).
"""
from langchain_groq import ChatGroq
from app.config import settings


def get_primary_llm(temperature: float = 0.1):
    """Fast model used to drive the LangGraph tool-calling loop."""
    return ChatGroq(
        api_key=settings.groq_api_key,
        model=settings.groq_primary_model,  # gemma2-9b-it
        temperature=temperature,
    )


def get_reasoning_llm(temperature: float = 0.3):
    """Larger model used for deeper reasoning (next-best-action, summarization)."""
    return ChatGroq(
        api_key=settings.groq_api_key,
        model=settings.groq_fallback_model,  # llama-3.3-70b-versatile
        temperature=temperature,
    )

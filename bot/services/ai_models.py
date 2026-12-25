"""Request parameters that differ between OpenAI model generations."""
from bot.config import settings


def chat_params(model: str, max_tokens: int, temperature: float, effort: str | None = None) -> dict:
    """Model-specific arguments for chat.completions.create.

    gpt-4* takes a temperature. Newer models think before answering unless told
    otherwise (slower, and thinking is billed as output), and may reject a temperature.
    """
    if model.startswith("gpt-4"):
        return {"model": model, "max_tokens": max_tokens, "temperature": temperature}
    return {
        "model": model,
        "max_completion_tokens": max_tokens,
        "reasoning_effort": effort or settings.AI_REASONING_EFFORT,
    }

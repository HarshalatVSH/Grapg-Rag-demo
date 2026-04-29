"""OpenAI SDK wrapper for GPT completions (async)."""

from openai import AsyncOpenAI
from pathlib import Path
from src.core.config import settings

_TEMPLATES = Path(__file__).parent / "prompt_templates"


class AnthropicClient:
    """Kept as AnthropicClient for import compatibility — now backed by OpenAI."""

    def __init__(self) -> None:
        self._client = AsyncOpenAI(api_key=settings.openai_api_key)

    async def generate(self, question: str, context: str) -> str:
        system = (_TEMPLATES / "denial_analysis.txt").read_text()
        response = await self._client.chat.completions.create(
            model=settings.llm_model,
            max_tokens=settings.llm_max_tokens,
            messages=[
                {"role": "system", "content": system},
                {
                    "role": "user",
                    "content": f"Context:\n{context}\n\nQuestion:\n{question}",
                },
            ],
        )
        return response.choices[0].message.content or ""

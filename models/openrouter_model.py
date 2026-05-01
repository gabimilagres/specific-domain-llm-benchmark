"""
Wrapper para modelos acessados via OpenRouter.
Usa o SDK openai com base_url customizada — suporta GPT-4o, Claude, Gemini, DeepSeek, Llama.
"""

import os
from openai import OpenAI
from models.base import BaseModel


class OpenRouterModel(BaseModel):
    """Modelo acessado via API do OpenRouter (compatível com OpenAI)."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        api_key = os.environ.get("OPENROUTER_API_KEY", "")
        self._client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=api_key,
        ) if api_key else None

    def is_available(self) -> bool:
        return self._client is not None

    def _call_api(self, prompt: str) -> dict:
        if not self._client:
            raise RuntimeError("OPENROUTER_API_KEY não configurada")

        response = self._client.chat.completions.create(
            model=self.model_id,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=self.max_tokens,
            temperature=self.temperature,
        )

        text = response.choices[0].message.content or ""
        usage = response.usage
        p_tokens = usage.prompt_tokens if usage else 0
        c_tokens = usage.completion_tokens if usage else 0

        return {
            "text": text,
            "prompt_tokens": p_tokens,
            "completion_tokens": c_tokens,
        }

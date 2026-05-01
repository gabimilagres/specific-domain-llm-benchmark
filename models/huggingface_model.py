"""
Wrapper para modelos acessados via HuggingFace Inference API.
Usa a biblioteca huggingface_hub para acessar modelos especialistas em finanças.

Tenta chat completions primeiro, depois text_generation como fallback.
"""

import os
from huggingface_hub import InferenceClient
from models.base import BaseModel


class HuggingFaceModel(BaseModel):
    """Modelo acessado via HuggingFace Serverless Inference API."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        api_key = os.environ.get("HF_TOKEN", "")
        self._client = InferenceClient(api_key=api_key, provider="hf-inference") if api_key else None

    def is_available(self) -> bool:
        return self._client is not None

    def _call_api(self, prompt: str) -> dict:
        if not self._client:
            raise RuntimeError("HF_TOKEN não configurado")

        # Tentar chat completions primeiro (modelos com chat template)
        try:
            response = self._client.chat.completions.create(
                model=self.model_id,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=self.max_tokens,
                temperature=max(self.temperature, 0.01),
            )
            text = response.choices[0].message.content or ""
            usage = response.usage
            return {
                "text": text,
                "prompt_tokens": usage.prompt_tokens if usage else 0,
                "completion_tokens": usage.completion_tokens if usage else 0,
            }
        except Exception as chat_err:
            # Fallback: text_generation para modelos sem chat template
            try:
                response = self._client.text_generation(
                    prompt=prompt,
                    model=self.model_id,
                    max_new_tokens=self.max_tokens,
                    temperature=max(self.temperature, 0.01),
                    details=True,
                )
                # text_generation retorna string ou TextGenerationOutput
                if hasattr(response, "generated_text"):
                    text = response.generated_text
                    tokens = len(text.split()) if text else 0
                else:
                    text = str(response)
                    tokens = len(text.split()) if text else 0
                return {
                    "text": text,
                    "prompt_tokens": 0,
                    "completion_tokens": tokens,
                }
            except Exception as tg_err:
                # Se ambos falharam, relançar o erro original
                raise RuntimeError(
                    f"Chat completions falhou: {chat_err}\n"
                    f"Text generation falhou: {tg_err}"
                )

"""
Classe base abstrata para todos os wrappers de modelos.
Define a interface padrão para consultas ao benchmark.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional
import time


@dataclass
class ModelResponse:
    """Resposta padronizada de um modelo."""
    model_name: str
    raw_text: str              # Texto completo da resposta
    extracted_answer: str      # Resposta extraída (após "ANSWER:")
    latency_seconds: float     # Tempo de resposta em segundos
    prompt_tokens: int = 0     # Tokens no prompt (se disponível)
    completion_tokens: int = 0 # Tokens na resposta (se disponível)
    cost_usd: float = 0.0     # Custo estimado em USD
    error: Optional[str] = None  # Mensagem de erro, se houve


class BaseModel(ABC):
    """Interface base para modelos de LLM no benchmark."""

    def __init__(self, name: str, model_id: str, max_tokens: int = 512,
                 temperature: float = 0.1, input_cost_per_m: float = 0.0,
                 output_cost_per_m: float = 0.0, gpu_tdp_watts: float = 0.0,
                 **kwargs):
        self.name = name
        self.model_id = model_id
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.input_cost_per_m = input_cost_per_m
        self.output_cost_per_m = output_cost_per_m

    @abstractmethod
    def _call_api(self, prompt: str) -> dict:
        """
        Faz a chamada à API do modelo.
        Deve retornar um dicionário com:
          - "text": str (resposta completa)
          - "prompt_tokens": int
          - "completion_tokens": int
        """
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """Verifica se a chave de API está configurada."""
        pass

    def query(self, prompt: str) -> ModelResponse:
        """Envia um prompt e retorna resposta padronizada com medição de tempo."""
        start = time.time()
        try:
            result = self._call_api(prompt)
            elapsed = time.time() - start

            raw_text = result.get("text", "")
            p_tokens = result.get("prompt_tokens", 0)
            c_tokens = result.get("completion_tokens", 0)

            # Calcular custo estimado
            cost = (p_tokens * self.input_cost_per_m / 1_000_000 +
                    c_tokens * self.output_cost_per_m / 1_000_000)

            # Extrair resposta final (procura por "ANSWER:")
            extracted = self._extract_answer(raw_text)

            return ModelResponse(
                model_name=self.name,
                raw_text=raw_text,
                extracted_answer=extracted,
                latency_seconds=round(elapsed, 3),
                prompt_tokens=p_tokens,
                completion_tokens=c_tokens,
                cost_usd=cost,
            )

        except Exception as e:
            elapsed = time.time() - start
            return ModelResponse(
                model_name=self.name,
                raw_text="",
                extracted_answer="",
                latency_seconds=round(elapsed, 3),
                error=str(e),
            )

    @staticmethod
    def _extract_answer(text: str) -> str:
        """Extrai a resposta final do texto, buscando 'ANSWER:' na última ocorrência."""
        if not text:
            return ""

        # Procura pela última ocorrência de "ANSWER:" (case-insensitive)
        lines = text.strip().split("\n")
        for line in reversed(lines):
            line_upper = line.strip().upper()
            if "ANSWER:" in line_upper:
                idx = line_upper.index("ANSWER:")
                return line.strip()[idx + 7:].strip()

        # Fallback: retorna a última linha não vazia
        for line in reversed(lines):
            if line.strip():
                return line.strip()
        return ""

    def __repr__(self):
        return f"{self.__class__.__name__}(name='{self.name}', model='{self.model_id}')"

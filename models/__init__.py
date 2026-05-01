"""
Registro central de modelos disponíveis para o benchmark.
Instancia os wrappers corretos com base na configuração.
"""

from typing import List
from config import MODELS, ModelConfig
from models.base import BaseModel
from models.openrouter_model import OpenRouterModel
from models.huggingface_model import HuggingFaceModel
from models.local_model import LocalModel


# Mapeamento de provedor para classe wrapper
PROVIDER_MAP = {
    "openrouter": OpenRouterModel,
    "huggingface": HuggingFaceModel,
    "local": LocalModel,
}


def create_model(config: ModelConfig) -> BaseModel:
    """Cria uma instância de modelo a partir da configuração."""
    cls = PROVIDER_MAP.get(config.provider)
    if cls is None:
        raise ValueError(f"Provedor desconhecido: {config.provider}")

    return cls(
        name=config.name,
        model_id=config.model_id,
        max_tokens=config.max_tokens,
        temperature=config.temperature,
        input_cost_per_m=config.input_cost_per_m,
        output_cost_per_m=config.output_cost_per_m,
        gpu_tdp_watts=config.gpu_tdp_watts,
    )


def get_all_models() -> List[BaseModel]:
    """Retorna instâncias de todos os modelos configurados."""
    return [create_model(m) for m in MODELS]


def get_available_models() -> List[BaseModel]:
    """Retorna apenas os modelos cujas chaves de API estão configuradas."""
    models = get_all_models()
    return [m for m in models if m.is_available()]

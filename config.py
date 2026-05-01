"""
Configuração central do benchmark.
Carrega chaves de API e define os modelos disponíveis para avaliação.
"""

import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional

# ---------------------------------------------------------------------------
# Tenta carregar variáveis de ambiente de um arquivo .env, se existir
# ---------------------------------------------------------------------------
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv é opcional

# ---------------------------------------------------------------------------
# Chaves de API
# ---------------------------------------------------------------------------
HF_TOKEN = os.environ.get("HF_TOKEN", "")
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "")

# ---------------------------------------------------------------------------
# Definição dos modelos
# ---------------------------------------------------------------------------

@dataclass
class ModelConfig:
    """Configuração de um modelo para benchmark."""
    name: str                   # Nome amigável para exibição
    model_id: str               # Identificador do modelo na API
    provider: str               # "openrouter" ou "huggingface"
    category: str               # "specialist" ou "generalist"
    max_tokens: int = 512       # Máximo de tokens na resposta
    temperature: float = 0.1    # Temperatura para geração (baixa = determinística)
    # Custos por 1M tokens (USD) — para estimativa
    input_cost_per_m: float = 0.0
    output_cost_per_m: float = 0.0
    # Para modelos locais: consumo da GPU em Watts (TDP)
    gpu_tdp_watts: float = 0.0


# Registro de todos os modelos disponíveis para benchmark
MODELS: List[ModelConfig] = [
    # --- Modelos Especialistas (domínio financeiro) ---
    ModelConfig(
        name="Fino1-8B (Financial Specialist)",
        model_id="TheFinAI/Fino1-8B",
        provider="local",
        category="specialist",
        max_tokens=512,
        input_cost_per_m=0.0,
        output_cost_per_m=0.0,
        gpu_tdp_watts=150.0,    # RTX 5070 TDP
    ),
    # --- Modelos Generalistas (via OpenRouter) ---
    ModelConfig(
        name="GPT-4o-mini (OpenAI)",
        model_id="openai/gpt-4o-mini",
        provider="openrouter",
        category="generalist",
        max_tokens=512,
        input_cost_per_m=0.15,
        output_cost_per_m=0.60,
    ),
    ModelConfig(
        name="Claude 3.5 Haiku (Anthropic)",
        model_id="anthropic/claude-3.5-haiku",
        provider="openrouter",
        category="generalist",
        max_tokens=512,
        input_cost_per_m=0.80,
        output_cost_per_m=4.00,
    ),
    ModelConfig(
        name="Gemini 2.0 Flash (Google)",
        model_id="google/gemini-2.0-flash-001",
        provider="openrouter",
        category="generalist",
        max_tokens=512,
        input_cost_per_m=0.10,
        output_cost_per_m=0.40,
    ),
    ModelConfig(
        name="DeepSeek V3",
        model_id="deepseek/deepseek-chat",
        provider="openrouter",
        category="generalist",
        max_tokens=512,
        input_cost_per_m=0.14,
        output_cost_per_m=0.28,
    ),
    ModelConfig(
        name="Llama 3.1 8B (Meta)",
        model_id="meta-llama/llama-3.1-8b-instruct",
        provider="openrouter",
        category="generalist",
        max_tokens=512,
        input_cost_per_m=0.06,
        output_cost_per_m=0.06,
    ),
]

# ---------------------------------------------------------------------------
# Parâmetros do benchmark
# ---------------------------------------------------------------------------
BENCHMARK_CONFIG = {
    "dataset_seed": 42,              # Seed para reprodutibilidade
    "num_companies": 15,             # Número de empresas fictícias
    "num_questions": 200,            # Número de questões no benchmark
    "target_record_lines": 3000,     # Meta de linhas de registros financeiros
    "data_dir": "data",              # Diretório de dados gerados
    "results_dir": "results",        # Diretório de resultados
    "request_timeout": 60,           # Timeout em segundos por chamada de API
    "retry_attempts": 2,             # Tentativas em caso de erro
    "retry_delay": 5,                # Delay entre tentativas (segundos)
    "electricity_cost_per_kwh_brl": 0.725,  # R$/kWh — tarifa São Paulo
}

# ---------------------------------------------------------------------------
# Prompt template padrão
# ---------------------------------------------------------------------------
PROMPT_TEMPLATE = """You are an expert financial analyst. Read the following financial data carefully and answer the question with precision.

Context:
{context}

Question: {question}

Instructions:
- Analyze the data step by step
- Show your calculations clearly
- Provide the final answer on the last line in this exact format: ANSWER: <your answer>
- For percentages, include the % symbol (e.g., ANSWER: 12.5%)
- For currency values, include the $ symbol and specify millions if applicable (e.g., ANSWER: $145.3 million)
- For ratios, provide a decimal number (e.g., ANSWER: 1.85)
"""

def get_available_models() -> List[ModelConfig]:
    """Retorna apenas os modelos cujas chaves de API estão configuradas."""
    import torch
    cuda_available = False
    try:
        cuda_available = torch.cuda.is_available()
    except Exception:
        pass

    available = []
    for model in MODELS:
        if model.provider == "openrouter" and OPENROUTER_API_KEY:
            available.append(model)
        elif model.provider == "huggingface" and HF_TOKEN:
            available.append(model)
        elif model.provider == "local" and cuda_available:
            available.append(model)
    return available

def validate_config() -> Dict[str, bool]:
    """Valida a configuração e retorna o status de cada provedor."""
    return {
        "huggingface": bool(HF_TOKEN),
        "openrouter": bool(OPENROUTER_API_KEY),
    }

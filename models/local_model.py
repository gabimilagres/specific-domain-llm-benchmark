"""
Wrapper para modelos executados localmente via transformers.
Usa GPU (CUDA) quando disponível, com fallback para CPU.

Indicado para modelos não disponíveis via API de inferência,
como TheFinAI/Fino1-8B.
"""

import time
from models.base import BaseModel

_loaded_models: dict = {}  # cache: model_id -> (tokenizer, model)


def _load(model_id: str):
    """Carrega (ou retorna do cache) tokenizer e modelo."""
    if model_id in _loaded_models:
        return _loaded_models[model_id]

    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    print(f"[LocalModel] Carregando {model_id} na GPU…")
    tokenizer = AutoTokenizer.from_pretrained(model_id)

    from transformers import BitsAndBytesConfig
    bnb_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_compute_dtype=torch.float16,
        bnb_4bit_use_double_quant=True,
        bnb_4bit_quant_type="nf4",
    )
    model = AutoModelForCausalLM.from_pretrained(
        model_id,
        quantization_config=bnb_config,
        device_map="auto",
    )
    model.eval()
    _loaded_models[model_id] = (tokenizer, model)
    print(f"[LocalModel] {model_id} carregado.")
    return tokenizer, model


class LocalModel(BaseModel):
    """Modelo executado localmente com transformers + CUDA."""

    def __init__(self, gpu_tdp_watts: float = 0.0, **kwargs):
        super().__init__(**kwargs)
        self.gpu_tdp_watts = gpu_tdp_watts

    def is_available(self) -> bool:
        try:
            import torch
            import transformers  # noqa: F401
            return torch.cuda.is_available()
        except ImportError:
            return False

    def _call_api(self, prompt: str) -> dict:
        import torch

        tokenizer, model = _load(self.model_id)

        device = next(model.parameters()).device

        has_chat_template = hasattr(tokenizer, "apply_chat_template") and bool(tokenizer.chat_template)

        if has_chat_template:
            chat_text = tokenizer.apply_chat_template(
                [{"role": "user", "content": prompt}],
                add_generation_prompt=True,
                tokenize=False,
            )
        else:
            chat_text = prompt

        input_ids = tokenizer(chat_text, return_tensors="pt").input_ids.to(device)

        prompt_len = input_ids.shape[-1]

        with torch.no_grad():
            output_ids = model.generate(
                input_ids,
                max_new_tokens=self.max_tokens,
                temperature=max(self.temperature, 0.01),
                do_sample=self.temperature > 0.0,
                pad_token_id=tokenizer.eos_token_id,
            )

        total_len = len(output_ids[0])
        new_len = total_len - prompt_len

        # Decodificar saída completa e remover o texto do prompt
        full_text = tokenizer.decode(output_ids[0], skip_special_tokens=True)
        prompt_text = tokenizer.decode(input_ids[0], skip_special_tokens=True)

        if full_text.startswith(prompt_text):
            text = full_text[len(prompt_text):].strip()
        else:
            text = tokenizer.decode(output_ids[0][prompt_len:], skip_special_tokens=True).strip()

        return {
            "text": text,
            "prompt_tokens": prompt_len,
            "completion_tokens": new_len,
        }

    def query(self, prompt: str):
        """Sobrescreve query() para incluir custo de eletricidade em R$."""
        from config import BENCHMARK_CONFIG
        response = super().query(prompt)
        if self.gpu_tdp_watts > 0 and not response.error:
            rate_brl = BENCHMARK_CONFIG.get("electricity_cost_per_kwh_brl", 0.725)
            # Watts → kW, segundos → horas, × R$/kWh = R$
            cost_brl = (self.gpu_tdp_watts / 1000) * (response.latency_seconds / 3600) * rate_brl
            response.cost_usd = round((cost_brl/4.98), 8)  # convertido para USD
        return response

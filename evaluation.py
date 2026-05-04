"""
Motor de avaliação do benchmark.
Executa cada modelo contra as questões, extrai respostas numéricas
e calcula métricas de acurácia, latência e custo.
"""

import json
import os
import re
import time
from dataclasses import dataclass, asdict
from typing import List, Dict, Optional, Tuple

from tqdm import tqdm

from config import PROMPT_TEMPLATE, BENCHMARK_CONFIG
from models import get_available_models
from models.base import BaseModel, ModelResponse


# ==========================================================================
# Extração de valores numéricos
# ==========================================================================

def extract_numeric(text: str) -> Optional[float]:
    """
    Extrai o valor numérico principal de uma string de resposta.
    """
    if not text:
        return None

    cleaned = text.strip()

    # Remover prefixos/sufixos comuns
    cleaned = cleaned.replace(",", "")
    cleaned = cleaned.replace("million", "").replace("Million", "")
    cleaned = cleaned.replace("billion", "").replace("Billion", "")

    # Tratar formato de parênteses para negativos: ($145.3) -> -145.3
    paren_match = re.search(r'\([\$]?([\d.]+)\)', cleaned)
    if paren_match:
        return -float(paren_match.group(1))

    # Extrair número com sinal, $ e %
    num_match = re.search(r'[-+]?\$?\s*(\d[\d.]*)\s*[%x]?', cleaned)
    if num_match:
        val = float(num_match.group(1))
        # Verificar sinal negativo
        if cleaned.startswith("-") or cleaned.startswith("("):
            val = -val
        elif cleaned.startswith("+"):
            pass  # positivo explícito
        return val

    return None


# ==========================================================================
# Avaliação de uma resposta
# ==========================================================================

@dataclass
class QuestionResult:
    """Resultado da avaliação de uma questão para um modelo."""
    question_id: str
    category: str
    difficulty: str
    company: str
    question: str
    ground_truth: str
    ground_truth_numeric: Optional[float]
    model_answer: str
    model_answer_numeric: Optional[float]
    is_correct: bool
    numeric_error: Optional[float]
    latency_seconds: float
    prompt_tokens: int
    completion_tokens: int
    cost_usd: float
    error: Optional[str]
    raw_response: str


def evaluate_answer(
    model_answer: str,
    ground_truth: str,
    ground_truth_numeric: Optional[float],
    tolerance: float
) -> Tuple[bool, Optional[float]]:
    """
    Avalia se a resposta do modelo está correta.
    Retorna (is_correct, numeric_error).
    """
    if ground_truth_numeric is None:
        # Comparação textual (para respostas como nome de segmento)
        gt_lower = ground_truth.lower().strip()
        ans_lower = model_answer.lower().strip()
        # Verificar se a resposta contém o elemento principal do gabarito
        is_correct = gt_lower in ans_lower or ans_lower in gt_lower
        return is_correct, None

    # Comparação numérica
    model_numeric = extract_numeric(model_answer)
    if model_numeric is None:
        return False, None

    error = abs(model_numeric - ground_truth_numeric)
    is_correct = error <= tolerance

    return is_correct, round(error, 4)


# ==========================================================================
# Execução do benchmark
# ==========================================================================

@dataclass
class ModelBenchmarkResult:
    """Resultado agregado do benchmark para um modelo."""
    model_name: str
    category: str  # "specialist" ou "generalist"
    total_questions: int
    correct_answers: int
    accuracy: float
    avg_latency: float
    total_cost: float
    total_prompt_tokens: int
    total_completion_tokens: int
    per_category: Dict[str, Dict]
    per_difficulty: Dict[str, Dict]
    question_results: List[dict]


def run_benchmark(
    questions: List[dict],
    models: Optional[List[BaseModel]] = None,
    save_intermediate: bool = True,
    debug: bool = False,
) -> List[ModelBenchmarkResult]:
    """
    Executa o benchmark completo: envia cada questão para cada modelo
    e calcula as métricas de avaliação.
    """
    if models is None:
        models = get_available_models()

    if not models:
        print("ERRO: Nenhum modelo disponível. Configure as chaves de API no .env")
        return []

    print(f"\n{'='*60}")
    print(f"  EXECUTANDO BENCHMARK")
    print(f"  Modelos: {len(models)}  |  Questões: {len(questions)}")
    print(f"{'='*60}\n")

    results_dir = BENCHMARK_CONFIG["results_dir"]
    os.makedirs(results_dir, exist_ok=True)

    all_results: List[ModelBenchmarkResult] = []

    for model in models:
        if not model.is_available():
            print(f"{model.name}: API indisponível, pulando...")
            continue

        print(f"\n{'─'*50}")
        print(f"  Modelo: {model.name}")
        print(f"  ID: {model.model_id}")
        print(f"{'─'*50}")

        model_slug = model.model_id.replace('/', '_')
        model_dir = os.path.join(results_dir, model_slug)
        questions_dir = os.path.join(model_dir, "questions")
        os.makedirs(questions_dir, exist_ok=True)

        # Separar questões já respondidas das pendentes
        question_results: List[dict] = []
        pending: List[dict] = []
        for q in questions:
            q_file = os.path.join(questions_dir, f"{q['id']}.json")
            if os.path.exists(q_file):
                with open(q_file, "r", encoding="utf-8") as f:
                    question_results.append(json.load(f))
            else:
                pending.append(q)

        skipped = len(questions) - len(pending)
        if skipped:
            print(f"  Pulando {skipped} questões já respondidas, {len(pending)} restantes.")

        for qi, q in enumerate(tqdm(pending, desc=f"  {model.name[:30]}", ncols=80)):
            prompt = PROMPT_TEMPLATE.format(
                context=q["context"],
                question=q["question"],
            )

            # Chamar modelo com retry
            response = None
            for attempt in range(BENCHMARK_CONFIG["retry_attempts"] + 1):
                response = model.query(prompt)
                if response.error is None:
                    break
                if attempt < BENCHMARK_CONFIG["retry_attempts"]:
                    time.sleep(BENCHMARK_CONFIG["retry_delay"])

            is_correct, num_error = evaluate_answer(
                response.extracted_answer,
                q["answer"],
                q["answer_numeric"],
                q["tolerance"],
            )

            if debug:
                status = "OK" if is_correct else "FAIL"
                print(f"\n  [{status}] Q{qi+1}: {q['question'][:70]}")
                print(f"      Gabarito:  {q['answer']}")
                print(f"      Extraído:  {response.extracted_answer}")
                if response.error:
                    print(f"      ERRO:      {response.error[:150]}")
                else:
                    print(f"      Raw (100c): {response.raw_text[:100]}")

            qr = dict(
                question_id=q["id"],
                category=q["category"],
                difficulty=q["difficulty"],
                company=q["company"],
                question=q["question"],
                ground_truth=q["answer"],
                ground_truth_numeric=q["answer_numeric"],
                model_answer=response.extracted_answer,
                model_answer_numeric=extract_numeric(response.extracted_answer),
                is_correct=is_correct,
                numeric_error=num_error,
                latency_seconds=response.latency_seconds,
                prompt_tokens=response.prompt_tokens,
                completion_tokens=response.completion_tokens,
                cost_usd=response.cost_usd,
                error=response.error,
                raw_response=response.raw_text[:500],
            )

            # Salvar resultado individual imediatamente
            q_file = os.path.join(questions_dir, f"{q['id']}.json")
            with open(q_file, "w", encoding="utf-8") as f:
                json.dump(qr, f, indent=2, ensure_ascii=False)

            question_results.append(qr)

        result = _aggregate(model, question_results)
        all_results.append(result)

        # Sumário do modelo
        print(f"\n  Resultado: {result.correct_answers}/{result.total_questions} corretas ({result.accuracy:.1f}%)")
        print(f"  Latência média: {result.avg_latency:.2f}s")
        print(f"  Custo total: ${result.total_cost:.6f}")
        print(f"  Tokens: {result.total_prompt_tokens:,} prompt + {result.total_completion_tokens:,} completion")

        # Salvar result.json do modelo
        model_file = os.path.join(model_dir, "result.json")
        with open(model_file, "w", encoding="utf-8") as f:
            json.dump(asdict(result), f, indent=2, ensure_ascii=False)
        print(f"  Salvo em: {model_file}")

    _save_consolidated(all_results, results_dir)
    return all_results


def _aggregate(model: "BaseModel", question_results: List[dict]) -> "ModelBenchmarkResult":
    """Calcula métricas agregadas a partir de uma lista de resultados de questões."""
    from config import MODELS as MODEL_CONFIGS

    n = len(question_results)
    correct = sum(1 for qr in question_results if qr["is_correct"])
    total_latency = sum(qr["latency_seconds"] for qr in question_results)
    total_cost = sum(qr["cost_usd"] for qr in question_results)
    total_p_tokens = sum(qr["prompt_tokens"] for qr in question_results)
    total_c_tokens = sum(qr["completion_tokens"] for qr in question_results)

    per_category: Dict[str, Dict] = {}
    for qr in question_results:
        cat = qr["category"]
        if cat not in per_category:
            per_category[cat] = {"total": 0, "correct": 0}
        per_category[cat]["total"] += 1
        if qr["is_correct"]:
            per_category[cat]["correct"] += 1
    for cat in per_category:
        t = per_category[cat]["total"]
        c = per_category[cat]["correct"]
        per_category[cat]["accuracy"] = round(c / t * 100, 1) if t > 0 else 0

    per_difficulty: Dict[str, Dict] = {}
    for qr in question_results:
        diff = qr["difficulty"]
        if diff not in per_difficulty:
            per_difficulty[diff] = {"total": 0, "correct": 0}
        per_difficulty[diff]["total"] += 1
        if qr["is_correct"]:
            per_difficulty[diff]["correct"] += 1
    for diff in per_difficulty:
        t = per_difficulty[diff]["total"]
        c = per_difficulty[diff]["correct"]
        per_difficulty[diff]["accuracy"] = round(c / t * 100, 1) if t > 0 else 0

    model_cat = "generalist"
    for mc in MODEL_CONFIGS:
        if mc.model_id == model.model_id:
            model_cat = mc.category
            break

    return ModelBenchmarkResult(
        model_name=model.name,
        category=model_cat,
        total_questions=n,
        correct_answers=correct,
        accuracy=round(correct / n * 100, 1) if n > 0 else 0,
        avg_latency=round(total_latency / n, 3) if n > 0 else 0,
        total_cost=round(total_cost, 6),
        total_prompt_tokens=total_p_tokens,
        total_completion_tokens=total_c_tokens,
        per_category=per_category,
        per_difficulty=per_difficulty,
        question_results=question_results,
    )


def _save_consolidated(results: List["ModelBenchmarkResult"], results_dir: str) -> None:
    """Atualiza benchmark_results.json preservando modelos não avaliados nesta execução."""
    summary_path = os.path.join(results_dir, "benchmark_results.json")
    existing: List[dict] = []
    if os.path.exists(summary_path):
        with open(summary_path, "r", encoding="utf-8") as f:
            try:
                existing = json.load(f)
            except json.JSONDecodeError:
                existing = []

    new_names = {r.model_name for r in results}
    merged = [e for e in existing if e.get("model_name") not in new_names]
    merged.extend([asdict(r) for r in results])
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(merged, f, indent=2, ensure_ascii=False)
    print(f"\nResultados consolidados salvos em: {summary_path}")

    print(f"\n{'='*70}")
    print(f"  RESUMO DO BENCHMARK")
    print(f"{'='*70}")
    print(f"  {'Modelo':<35} {'Acurácia':>10} {'Latência':>10} {'Custo':>12}")
    print(f"  {'─'*35} {'─'*10} {'─'*10} {'─'*12}")
    for r in sorted(merged, key=lambda x: x.get("accuracy", 0), reverse=True):
        print(f"  {r['model_name']:<35} {r['accuracy']:>9.1f}% {r['avg_latency']:>9.2f}s ${r['total_cost']:>10.6f}")
    print()


def consolidate(results_dir: Optional[str] = None) -> None:
    """
    Regenera result.json e benchmark_results.json lendo os arquivos de questões
    existentes em results/<model>/questions/*.json, sem chamar nenhum modelo.
    """
    from config import MODELS as MODEL_CONFIGS
    from models import create_model

    if results_dir is None:
        results_dir = BENCHMARK_CONFIG["results_dir"]

    print(f"\nConsolidando resultados de: {results_dir}")
    all_results: List[ModelBenchmarkResult] = []

    for mc in MODEL_CONFIGS:
        model_slug = mc.model_id.replace('/', '_')
        questions_dir = os.path.join(results_dir, model_slug, "questions")
        if not os.path.isdir(questions_dir):
            continue

        q_files = sorted(
            os.path.join(questions_dir, f)
            for f in os.listdir(questions_dir)
            if f.endswith(".json")
        )
        if not q_files:
            continue

        question_results = []
        for path in q_files:
            with open(path, "r", encoding="utf-8") as f:
                question_results.append(json.load(f))

        model = create_model(mc)
        result = _aggregate(model, question_results)
        all_results.append(result)

        model_dir = os.path.join(results_dir, model_slug)
        model_file = os.path.join(model_dir, "result.json")
        with open(model_file, "w", encoding="utf-8") as f:
            json.dump(asdict(result), f, indent=2, ensure_ascii=False)
        print(f"  {mc.name}: {result.correct_answers}/{result.total_questions} ({result.accuracy}%) → {model_file}")

    _save_consolidated(all_results, results_dir)

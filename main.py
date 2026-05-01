"""
Benchmark de LLMs Financeiros: Especialistas vs. Generalistas

Ponto de entrada principal — orquestra a geração de dados,
avaliação dos modelos e visualização dos resultados.

Uso:
    python main.py generate     # Gera o dataset de benchmark
    python main.py evaluate     # Executa os modelos contra o dataset
    python main.py consolidate  # Regenera resultados a partir dos arquivos de questões
    python main.py visualize    # Gera os gráficos a partir dos resultados
    python main.py run          # Executa tudo em sequência
    python main.py status       # Mostra configuração e modelos disponíveis
"""

import json
import os
import sys

from config import (
    BENCHMARK_CONFIG,
    validate_config,
    get_available_models as get_configured_models,
    MODELS,
)


def cmd_status():
    """Mostra o status da configuração e modelos disponíveis."""
    print("\n" + "=" * 60)
    print("  BENCHMARK DE LLMs FINANCEIROS — STATUS")
    print("=" * 60)

    status = validate_config()
    print("\n  Provedores de API:")
    for provider, ok in status.items():
        icon = "OK" if ok else "FAIL"
        print(f"    {icon} {provider}: {'configurado' if ok else 'NÃO CONFIGURADO'}")

    available = get_configured_models()
    print(f"\n  Modelos disponíveis: {len(available)}/{len(MODELS)}")
    for m in MODELS:
        is_avail = any(a.model_id == m.model_id for a in available)
        icon = "OK" if is_avail else "FAIL"
        tag = f"[{m.category}]"
        print(f"    {icon} {m.name} {tag}")

    # Verificar dados
    data_dir = BENCHMARK_CONFIG["data_dir"]
    records_exists = os.path.exists(os.path.join(data_dir, "financial_records.txt"))
    benchmark_exists = os.path.exists(os.path.join(data_dir, "benchmark.json"))
    results_exists = os.path.exists(os.path.join(BENCHMARK_CONFIG["results_dir"], "benchmark_results.json"))

    print(f"\n  Dados:")
    print(f"    {'OK' if records_exists else 'FAIL'} Registros financeiros (financial_records.txt)")
    print(f"    {'OK' if benchmark_exists else 'FAIL'} Questões de benchmark (benchmark.json)")
    print(f"    {'OK' if results_exists else 'FAIL'} Resultados (benchmark_results.json)")
    print()


def cmd_generate():
    """Gera o dataset de benchmark."""
    from generate_dataset import main as generate_main
    print("\n" + "=" * 60)
    print("  FASE 1: GERAÇÃO DO DATASET")
    print("=" * 60 + "\n")
    generate_main()


def cmd_evaluate():
    """Executa a avaliação dos modelos."""
    from evaluation import run_benchmark
    from models import get_available_models

    data_path = os.path.join(BENCHMARK_CONFIG["data_dir"], "benchmark.json")
    if not os.path.exists(data_path):
        print("ERRO: Dataset não encontrado. Execute 'python main.py generate' primeiro.")
        sys.exit(1)

    with open(data_path, "r", encoding="utf-8") as f:
        questions = json.load(f)

    # Suporte a --limit e --model para testes rápidos
    limit = None
    debug = False
    model_filter = None
    args = sys.argv[2:]
    for i, arg in enumerate(args):
        if arg == "--limit" and i + 1 < len(args):
            limit = int(args[i + 1])
        if arg == "--model" and i + 1 < len(args):
            model_filter = args[i + 1].lower()
        if arg == "--debug":
            debug = True

    if limit:
        questions = questions[:limit]
        print(f"\n  Modo trial: limitado a {limit} questões")

    models = get_available_models()

    if model_filter:
        models = [m for m in models if model_filter in m.name.lower() or model_filter in m.model_id.lower()]

    if not models:
        print("ERRO: Nenhum modelo disponível para executar.")
        if not get_available_models():
            print("  Configure as chaves de API. Copie .env.example para .env e adicione suas chaves.")
        else:
            print(f"  Nenhum modelo encontrou o filtro: '{model_filter}'")
        sys.exit(1)

    print(f"\n  Modelos a avaliar: {len(models)}")
    for m in models:
        print(f"    - {m.name} ({m.model_id})")

    run_benchmark(questions, models, debug=debug)


def cmd_consolidate():
    """Regenera resultados agregados a partir dos arquivos de questões existentes."""
    from evaluation import consolidate
    print("\n" + "=" * 60)
    print("  CONSOLIDANDO RESULTADOS")
    print("=" * 60 + "\n")
    consolidate()


def cmd_visualize():
    """Gera os gráficos de resultados."""
    from visualization import generate_all_charts

    results_path = os.path.join(BENCHMARK_CONFIG["results_dir"], "benchmark_results.json")
    if not os.path.exists(results_path):
        print("ERRO: Resultados não encontrados. Execute 'python main.py evaluate' primeiro.")
        sys.exit(1)

    print("\n" + "=" * 60)
    print("  FASE 3: VISUALIZAÇÃO DOS RESULTADOS")
    print("=" * 60)
    generate_all_charts()


def cmd_run():
    """Executa o pipeline completo: generate -> evaluate -> visualize."""
    cmd_generate()
    cmd_evaluate()
    cmd_visualize()

    print("\n" + "=" * 60)
    print("BENCHMARK COMPLETO!")
    print("=" * 60)
    print(f"  Registros: data/financial_records.txt")
    print(f"  Questões: data/benchmark.json")
    print(f"  Resultados: results/benchmark_results.json")
    print(f"  Gráficos: results/*.png")
    print()


# ==========================================================================
# Ponto de entrada CLI
# ==========================================================================

COMMANDS = {
    "generate": cmd_generate,
    "evaluate": cmd_evaluate,
    "consolidate": cmd_consolidate,
    "visualize": cmd_visualize,
    "run": cmd_run,
    "status": cmd_status,
}

def main():
    if len(sys.argv) < 2:
        print(__doc__)
        print("Comandos disponíveis:")
        for cmd in COMMANDS:
            print(f"  python main.py {cmd}")
        print()
        sys.exit(0)

    command = sys.argv[1].lower()
    if command not in COMMANDS:
        print(f"Comando desconhecido: '{command}'")
        print(f"Comandos disponíveis: {', '.join(COMMANDS)}")
        sys.exit(1)

    COMMANDS[command]()


if __name__ == "__main__":
    main()

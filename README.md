# Financial Domain LLM Benchmark

Benchmark comparativo entre LLMs especializados em finanças e modelos generalistas, avaliando a capacidade de raciocínio sobre dados financeiros.

Este projeto gera um arquivo de registros financeiros sintéticos (~3800 linhas) de 15 empresas fictícias e avalia 6 modelos de IA em 200 questões de análise financeira com respostas determinísticas.

### Modelos Avaliados

| Modelo | Tipo | Provedor |
|--------|------|----------|
| **Fino1-8B** | Especialista Financeiro | HuggingFace |
| **GPT-4o-mini** | Generalista | OpenRouter |
| **Claude 3.5 Haiku** | Generalista | OpenRouter |
| **Gemini 2.0 Flash** | Generalista | OpenRouter |
| **DeepSeek V3** | Generalista | OpenRouter |
| **Llama 3.1 8B** | Generalista | OpenRouter |

### Categorias de Questões

- Revenue Growth (crescimento de receita)
- Profitability (lucratividade e margens)
- Financial Ratios (índices financeiros)
- Balance Sheet Analysis (análise patrimonial)
- Cash Flow Analysis (fluxo de caixa)
- Multi-step Reasoning (raciocínio em múltiplas etapas)
- Comparative Analysis (análise comparativa entre segmentos)

## Setup

### 1. Instalar dependências

```bash
pip install -r requirements.txt
```

### 2. Configurar chaves de API

```bash
cp .env.example .env
# Edite .env e adicione suas chaves:
# HF_TOKEN=seu_token_huggingface
# OPENROUTER_API_KEY=sua_chave_openrouter
```

### 3. Verificar configuração

```bash
python main.py status
```

## Uso

### Executar tudo de uma vez

```bash
python main.py run
```

### Ou passo a passo

```bash
# 1. Gerar dataset de benchmark
python main.py generate

# 2. Avaliar modelos
python main.py evaluate

# 3. Gerar gráficos de resultados
python main.py visualize
```

## Resultados

Após a avaliação, 6 gráficos são gerados em `results/`:

1. **Overall Accuracy** — Acurácia geral por modelo
2. **Category Accuracy** — Acurácia por categoria de questão
3. **Difficulty Curve** — Degradação de acurácia por dificuldade
4. **Latency** — Tempo médio de resposta
5. **Radar Comparison** — Comparação multidimensional
6. **Cost vs Accuracy** — Eficiência custo-benefício

## Custo Estimado

Usando modelos de custo reduzido (mini/flash/haiku), o custo total para
avaliar 200 questões em todos os modelos fica abaixo de **$1 USD**.


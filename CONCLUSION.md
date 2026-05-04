# Conclusão: Vale a Pena Manter um Modelo Especializado em Finanças?

## Resumo dos Resultados

### Acurácia Geral

| Modelo | Tipo | Acurácia | Latência Média | Custo Total (200 questões) |
|--------|------|----------|----------------|---------------------------|
| **GPT-4o-mini** | Generalista (API) | **99.0%** | 3.72s | $0.0440 |
| Claude 3.5 Haiku | Generalista (API) | 94.5% | 3.62s | $0.2505 |
| DeepSeek V3 | Generalista (API) | 93.5% | 9.73s | $0.0246 |
| Gemini 2.0 Flash | Generalista (API) | 92.5% | 2.28s | $0.0240 |
| **Fino1-8B** | **Especialista (Local)** | **87.0%** | **28.95s** | **$0.0351** |
| Llama 3.1 8B | Generalista (API) | 82.0% | 3.99s | $0.0087 |

> No Fino1-8B, o custo considera apenas a energia elétrica consumida pela RTX 5070 de 12 GB durante a inferência local. Nos demais modelos, o custo vem da API.

---

## Gráficos

### Acurácia Geral

![Acurácia geral](results/01_overall_accuracy.png)

### Acurácia por Categoria

![Acurácia por categoria](results/02_category_accuracy.png)

### Curva por Dificuldade

![Curva por dificuldade](results/03_difficulty_curve.png)

### Latência

![Latência](results/04_latency.png)

### Comparação Radar

![Comparação radar](results/05_radar_comparison.png)

### Custo vs. Acurácia

![Custo vs acurácia](results/06_cost_vs_accuracy.png)

---

### Acurácia por Categoria

| Categoria | Fino1-8B | GPT-4o-mini | Claude Haiku | Gemini Flash | DeepSeek V3 | Llama 3.1 8B |
|-----------|----------|-------------|--------------|--------------|-------------|--------------|
| Balance Sheet | **100.0%** | **100.0%** | **100.0%** | 84.6% | **100.0%** | **100.0%** |
| Cash Flow | **30.8%**  | **100.0%** | **100.0%** | 84.6% | **100.0%** | 69.2% |
| Comparative | 70.0% | **100.0%** | **100.0%** | **100.0%** | **100.0%** | **100.0%** |
| Financial Ratios | 79.5% | 97.4% | 71.8% | 87.2% | 66.7% | 71.8% |
| Multi-step | **100.0%** | **100.0%** | **100.0%** | 90.9% | **100.0%** | 90.9% |
| Profitability | 98.2% | **100.0%** | **100.0%** | 96.4% | **100.0%** | 78.2% |
| Revenue Growth | 91.5% | 98.3% | **100.0%** | 94.9% | **100.0%** | 86.4% |

### Acurácia por Dificuldade

| Dificuldade | Fino1-8B | GPT-4o-mini | Claude Haiku | Gemini Flash | DeepSeek V3 | Llama 3.1 8B |
|-------------|----------|-------------|--------------|--------------|-------------|--------------|
| Fácil | 89.8% | 98.4% | 91.3% | 93.7% | 91.3% | 81.9% |
| Médio | 79.0% | **100.0%** | **100.0%** | 90.3% | 96.8% | 80.6% |
| Difícil | **100.0%** | **100.0%** | **100.0%** | 90.9% | **100.0%** | 90.9% |

---

## Análise: Fino1-8B vs. Llama 3.1 8B (modelo base)

O Fino1-8B foi treinado sobre o **Llama 3.1 8B** em duas etapas: SFT com dados de raciocínio financeiro ([FinCoT](https://huggingface.co/datasets/TheFinAI/FinCoT)) e RL via GRPO. A comparação com o modelo base mostra o ganho real do ajuste especializado.

### Ganhos do Fine-Tuning

| Métrica | Llama 3.1 8B | Fino1-8B | Diferença |
|---------|-------------|----------|---|
| Acurácia geral | 82.0% | 87.0% | **+5.0 pp** |
| Profitability | 78.2% | 98.2% | **+20.0 pp** |
| Revenue Growth | 86.4% | 91.5% | **+5.1 pp** |
| Multi-step | 90.9% | 100.0% | **+9.1 pp** |
| Financial Ratios | 71.8% | 79.5% | **+7.7 pp** |

### Regressões do Fine-Tuning

| Categoria | Llama 3.1 8B | Fino1-8B | Diferença |
|-----------|-------------|----------|---|
| Cash Flow | 69.2% | **30.8%** | **−38.4 pp**  |
| Comparative | 100.0% | 70.0% | **−30.0 pp**  |

A regressão em *cash flow* é o principal problema: o Fino1-8B acerta 4 de 13 questões, abaixo do Llama 3.1 8B base (9/13) e atrás de todos os generalistas avaliados. Isso sugere desequilíbrio no fine-tuning, seja por baixa cobertura desse tipo de tarefa, seja por efeito colateral do RL.

---

## Análise de Custo-Benefício

### Eficiência por Ponto Percentual de Acurácia

| Modelo | Custo | Acurácia | Custo por pp de acurácia |
|--------|-------|----------|--------------------------|
| Llama 3.1 8B | $0.0087 | 82.0% | $0.000106/pp |
| Gemini 2.0 Flash | $0.0240 | 92.5% | $0.000260/pp |
| DeepSeek V3 | $0.0246 | 93.5% | $0.000263/pp |
| **Fino1-8B** | **$0.0351** | **87.0%** | **$0.000404/pp** |
| GPT-4o-mini | $0.0440 | 99.0% | $0.000444/pp |
| Claude 3.5 Haiku | $0.2505 | 94.5% | $0.002651/pp |

O Fino1-8B tem a pior relação custo-benefício entre os modelos próximos em desempenho. Gemini 2.0 Flash e DeepSeek V3 acertam mais e custam menos.

### Latência

Rodando em uma RTX 5070 de 12 GB, o Fino1-8B leva **~29 segundos por questão**, cerca de **8x mais lento** que os modelos via API. Isso pesa bastante em uso interativo ou em lote.

---

## Contexto: Fino1 nos Benchmarks Oficiais

Nos benchmarks dos autores ([FinQA, DocMath, XBRL-Math](https://github.com/The-FinAI/Fino1)), o Fino1-8B tem desempenho competitivo e supera modelos bem maiores. Isso mostra que o fine-tuning tem valor. O ponto é que este projeto mede outra coisa: perguntas objetivas sobre dados tabulares sintéticos, onde modelos generalistas fortes já resolvem muito bem extração e cálculo direto.

---

## Conclusão

### Vale a pena manter o Fino1-8B?
Para a maioria dos cenários avaliados aqui, **não**.

O Fino1-8B melhora o Llama 3.1 8B base em **5 pontos percentuais** e avança bastante em profitability, multi-step e financial ratios. Esse ganho confirma que o ajuste especializado funciona.

O problema é que ele não chega perto dos melhores generalistas deste benchmark. Fica **12 pp atrás do GPT-4o-mini**, **6,5 pp atrás do DeepSeek V3** e **5,5 pp atrás do Gemini Flash**. Além disso, custa mais que Gemini e DeepSeek, e é muito mais lento.

O principal ponto contra manter o modelo é a queda forte em **cash flow**: **30,8%** de acerto, pior que o Llama base e pior que todos os demais modelos. Para um modelo que se propõe especialista em finanças, isso enfraquece bastante a tese de uso geral.

**Quando faz sentido manter:**

1. **Privacidade:** os dados ficam locais, sem envio para API.
2. **Independência operacional:** sem dependência de preço, disponibilidade ou política de provedor.
3. **Custo previsível:** com a GPU já disponível, o custo marginal vira energia.

### Recomendação

Para **análise financeira geral** com dados não sensíveis, **GPT-4o-mini** e **Gemini 2.0 Flash** são escolhas melhores: acertam mais, respondem mais rápido e, no caso do Gemini, custam menos.

Para cenários com **execução local e privacidade**, o Fino1-8B ainda faz sentido, mas com uma ressalva clara: antes de colocá-lo em produção, vale corrigir a regressão em *cash flow*. Se houver margem de hardware, faz mais sentido testar o **Fino1-14B** ou outro modelo local mais equilibrado.

Em resumo: **vale manter um modelo especializado apenas se a execução local for requisito**. Se esse não for o caso, os generalistas deste benchmark entregam um pacote melhor. O ganho sobre o Llama base existe, mas ainda não compensa a perda de robustez em algumas categorias nem a latência muito mais alta.

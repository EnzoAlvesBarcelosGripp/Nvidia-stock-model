# Modelo de previsão de movimento das ações da NVIDIA (NVDA)

Projeto para prever o **movimento** (sobe ou desce) das ações da NVIDIA ao longo de um período futuro. Começa apenas com a NVDA, mas a estrutura deve permitir incluir outras empresas depois.

> **Aviso:** projeto de estudo. Nada aqui é recomendação de investimento.

## Status

Fase de planejamento. Nenhum dado foi coletado e nenhum modelo foi criado ainda.

## Tipo de previsão

**Previsão direcional multi-passo** (*multi-step directional forecasting*), formulada como **classificação binária de sequência** (*sequence-to-sequence binary classification*).

- **Entrada:** tudo o que se sabe até o instante *t* (histórico da NVDA e demais variáveis disponíveis em *t*).
- **Saída:** uma sequência de *H* rótulos $(ŷ₁, …, ŷ_H)$, um por passo futuro, cada um em {sobe, desce}.
- **Rótulo de cada passo *k*:** "sobe" se o preço em *$t+k$* é maior que em *$t+k−1$*; "desce" caso contrário.

O que **não** é: regressão (valor exato do preço ou do retorno), um único sobe/desce para uma data futura, ou previsão de amplitude. A curva prevista é reconstruída só em forma, trecho a trecho.

## Etapas do projeto

| # | Etapa | Situação |
|---|-------|----------|
| 0 | Entendimento do negócio | A detalhar |
| 1 | Obtenção dos dados | A detalhar |
| 2 | Tratamento dos dados | A detalhar |
| 3 | Criação dos modelos | A detalhar |
| 4 | Análise do desempenho do modelo | A detalhar |

As etapas são aprofundadas em sequência: a etapa seguinte só é detalhada depois da anterior.

### Etapa 0: Entendimento do negócio 

### Etapa 1: Obtenção dos dados 

### Etapa 2: Tratamento dos dados

### Etapa 3: Criação dos modelos 

### Etapa 4: Análise do desempenho do modelo


## Estrutura de pastas planejada

```
.
├── README.md
├── docs/              # documentação, incluindo o entendimento do negócio
├── data/
│   ├── raw/           # dados brutos, imutáveis, nunca editados à mão
│   └── processed/     # dados tratados (etapa 2)
├── src/               # scripts de coleta, tratamento e modelagem
└── notebooks/         # exploração e análises
```

Esta estrutura ainda é uma proposta e pode mudar conforme as etapas forem detalhadas.
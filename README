# Modelo de previsão de movimento das ações da NVIDIA (NVDA)

Projeto para prever o **movimento** (sobe ou desce) das ações da NVIDIA ao longo de um período futuro. Começa apenas com a NVDA, mas a estrutura deve permitir incluir outras empresas depois.

> **Aviso:** projeto de estudo. Nada aqui é recomendação de investimento.

## Status

Fase de planejamento. Nenhum dado foi coletado e nenhum modelo foi criado ainda.

## Tipo de previsão

**Previsão direcional multi-passo** (*multi-step directional forecasting*), formulada como **classificação binária de sequência** (*sequence-to-sequence binary classification*).

- **Entrada:** tudo o que se sabe até o instante *t* (histórico da NVDA e demais variáveis disponíveis em *t*).
- **Saída:** uma sequência de *H* rótulos (ŷ₁, …, ŷ_H), um por passo futuro, cada um em {sobe, desce}.
- **Rótulo de cada passo *k*:** "sobe" se o preço em *t+k* é maior que em *t+k−1*; "desce" caso contrário.

O que **não** é: regressão (valor exato do preço ou do retorno), um único sobe/desce para uma data futura, ou previsão de amplitude. A curva prevista é reconstruída só em forma, trecho a trecho.

## Etapas do projeto

| # | Etapa | Situação |
|---|-------|----------|
| 0 | Entendimento do negócio (documentado) | Definida; documento ainda não escrito |
| 1 | Obtenção dos dados | Planejamento inicial feito (abaixo) |
| 2 | Tratamento dos dados | A detalhar |
| 3 | Criação dos modelos | A detalhar |
| 4 | Análise do desempenho do modelo | A detalhar |

As etapas são aprofundadas em sequência: a etapa seguinte só é detalhada depois da anterior.

### Etapa 1: Obtenção dos dados (planejamento inicial)

- **Frequência:** diária como ponto de partida. Dados diários permitem derivar depois qualquer horizonte a partir de 1 dia.
- **Camadas de dados:**
  - *Núcleo:* OHLCV diário da NVDA, splits e dividendos.
  - *Mercado:* S&P 500, Nasdaq-100, SOX, VIX e empresas relacionadas (AMD, TSM, AVGO, MSFT, GOOGL, AMZN, META).
  - *Macro (depois):* juros de 10 anos, dólar, inflação, taxa do Fed (FRED).
  - *Fundamentos (depois):* resultados trimestrais e datas de divulgação (SEC EDGAR).
  - *Alternativos (opcional):* sentimento de notícias, Google Trends, opções, short interest.
- **Cuidados desde a coleta:**
  - Guardar preço ajustado e bruto (a NVDA teve splits em 2021 e 2024).
  - Indexar cada dado pela data em que ficou *disponível*, para evitar vazamento de informação do futuro.
  - Alinhar tudo ao calendário de pregão da Nasdaq.
  - Tratar o ticker como parâmetro, para permitir mais empresas.
- **Critério de pronto:**
  - Sem buracos inesperados nas datas.
  - Checagens de sanidade (preços > 0, High ≥ Low, volume ≥ 0, splits nas datas certas).
  - Amostra conferida contra uma segunda fonte.
  - Fontes e decisões registradas.

## Decisões em aberto

- Horizonte *H*: quanto tempo à frente o modelo prevê.
- Tamanho do passo (o dia é o ponto de partida natural).
- Tratamento de variações mínimas: contam como sobe/desce ou viram uma terceira classe "estável".

## Premissas atuais

- Python.
- Dados diários.
- Fontes gratuitas (a confirmar limites e termos de uso de cada uma).

## Notas para etapas futuras

- **Etapas 2 a 4:** o rótulo é uma sequência (um sobe/desce por passo). A avaliação deve olhar o acerto passo a passo, já que prever mais longe tende a ser mais difícil.
- **Etapa 3:** todo modelo precisa de baselines simples, como "sempre sobe" e "repete a direção anterior".
- **Etapa 4:** a validação deve respeitar a ordem do tempo (walk-forward), sem embaralhar os dados. A acurácia sozinha pode enganar se houver mais dias de alta do que de queda.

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
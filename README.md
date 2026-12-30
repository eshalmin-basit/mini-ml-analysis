# mini-ml-analysis

**Predicting trends in AI in education for 2027.** A time-series model forecasts which research topics will rise or fall, with likely ranges and a record of past accuracy. The other tabs cover research trends, how students use AI, EdTech opportunities, teacher skills and classroom pilots to try.

**Live page:** https://eshalmin-basit.github.io/mini-ml-analysis/

## What is here

| Path | Contents |
|---|---|
| `notebooks/02_annual_outlook.ipynb` | Runs the analysis and rebuilds the page |
| `src/forecast.py` | The forecasting model, backtest and 2027 predictions |
| `src/analysis.py` | Title screening, topic and phrase trend tests, NMF themes |
| `src/build_page.py` | Page text, survey figures with sources, page builder |
| `app/template.html` | Page design, with the first model and its ML Research Lab |
| `docs/index.html` | The published page |
| `data/scorecard_2027.csv` | The saved 2027 predictions, to score after November 2027 |
| `data/raw/snapshots/` | Source extracts |
| `data/processed/` | Results, and the forecasts and backtests shown on the page |

## Run it

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src\analysis.py
.\.venv\Scripts\python.exe src\forecast.py
.\.venv\Scripts\python.exe src\build_page.py
```

## Method

The model is a state-space model on quarterly title counts since 2022. It weighs each quarter by its size and learns each topic's volatility from its own history and from the other topics.

| Backtest, 126 overlapping tests | This model | Repeat last year |
|---|---|---|
| Average miss, all topics | 1.30 points | 1.44 points |
| Average miss without ChatGPT | 1.16 points | 1.04 points |
| Direction of moves of 1 point or more | 65% right | - |
| Confident calls (70% or more) | 20 of 26 right | - |

Most of the gain over the simple baseline comes from ChatGPT, so use the direction and range more than the exact number.

The analysis uses 2,255 arXiv titles from January to November of 2023-2026 that name an education setting and are not about training AI models. Trends use a Cochran-Armitage test and single-year jumps a Fisher exact test, both with Benjamini-Hochberg correction at 5%. The ML Research Lab keeps the first model, which used a wider title screen.

After November 2027, fill in `actual_2027` in the scorecard and run `forecast.score_2027()`. The saved predictions are never overwritten.

arXiv titles show where technical research is heading. They do not measure what schools do.

## Data sources

- `arxiv.csv.gz`: [arXiv metadata, Cornell University](https://www.kaggle.com/datasets/Cornell-University/arxiv), CC0. Screened extract, December 2026.
- `signals.csv.gz`: [OpenAI Signals](https://openai.com/signals/data-download/), CC BY 4.0. Global monthly topic shares, extracted.
- `hepi.csv`: selected percentages transcribed from the [HEPI / Kortext Student Generative AI Survey 2026](https://www.hepi.ac.uk/reports/student-generative-ai-survey-2026/), Figure 4.
- Forecast records also use an aggregated [Scopus Asia sample by Moch Rizal Fuadiy](https://doi.org/10.17632/59ns8h28rr.1), CC BY 4.0.
- Pew Research Center, RAND, Education Week and UNESCO figures are linked where they appear on the page.

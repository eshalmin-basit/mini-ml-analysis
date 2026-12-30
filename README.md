# mini-ml-analysis

**AI in Education Outlook 2027**: research trends, student adoption, AI tools, EdTech opportunities and teacher skills.

**Live page:** https://eshalmin-basit.github.io/mini-ml-analysis/

## What is here

| Path | Contents |
|---|---|
| `notebooks/02_annual_outlook.ipynb` | Runs the analysis and rebuilds the page |
| `src/analysis.py` | Title screening, topic and phrase trend tests, NMF themes |
| `src/build_page.py` | Page text, survey figures with sources, page builder |
| `app/template.html` | Page design, forecast explorer and ML Research Lab |
| `docs/index.html` | The published page |
| `data/raw/snapshots/` | Source extracts |
| `data/processed/` | Results, and the forecasts and backtests shown on the page |

## Run it

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src\analysis.py
.\.venv\Scripts\python.exe src\build_page.py
```

## Method

The outlook uses 2,255 arXiv titles from January to November of 2023-2026 that name an education setting and are not about training AI models. Trends use a Cochran-Armitage test and single-year jumps a Fisher exact test, both with Benjamini-Hochberg correction at 5%. The Forecasts tab uses an earlier, wider title screen, so its shares differ.

arXiv titles show where technical research is heading. They do not measure what schools do.

## Data sources

- `arxiv.csv.gz`: [arXiv metadata, Cornell University](https://www.kaggle.com/datasets/Cornell-University/arxiv), CC0. Screened extract, December 2026.
- `signals.csv.gz`: [OpenAI Signals](https://openai.com/signals/data-download/), CC BY 4.0. Global monthly topic shares, extracted.
- `hepi.csv`: selected percentages transcribed from the [HEPI / Kortext Student Generative AI Survey 2026](https://www.hepi.ac.uk/reports/student-generative-ai-survey-2026/), Figure 4.
- Forecast records also use an aggregated [Scopus Asia sample by Moch Rizal Fuadiy](https://doi.org/10.17632/59ns8h28rr.1), CC BY 4.0.
- Pew Research Center, RAND, Education Week and UNESCO figures are linked where they appear on the page.

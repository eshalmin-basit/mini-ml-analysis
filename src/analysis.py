"""Analyses behind the 2027 annual outlook. Every number is recomputed from data/raw/snapshots."""
import json
import re
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import fisher_exact, norm
from sklearn.decomposition import NMF
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer

ROOT = Path(__file__).resolve().parents[1]
SNAP = ROOT / "data" / "raw" / "snapshots"
OUT = ROOT / "data" / "processed"
YEARS = [2023, 2024, 2025, 2026]
# Same screen as the Model 04 notebook, so the sample sizes agree with it.
SKIP = r"curriculum learning|teacher[- ]student|student[- ]teacher|knowledge distillation"

# The original screen lets in papers on training models ("Teaching LLMs to reason") and on agents outside
# education. For the outlook a title must name an education setting and must not be about model training.
EDU = (r"educat|classroom|\btutor|pedagog|\bschools?\b|universit|\bcollege|\bcampus|\bcourses?\b|\blearners?\b"
       r"|\bstudents?\b|\bteachers?\b|instructor|\bfaculty\b|undergraduate|k-?12|homework|\bessays?\b|\bgrading\b"
       r"|learning analytics|ai literacy|academic integrity|\blectures?\b|syllab|\bmoocs?\b")
MODEL = (r"teaching (?:[\w-]+ ){0,3}(?:llms?|models?|agents?|transformers?|robots?|machines?|harness)\b|distill"
         r"|last exam|on-policy|\bgrpo\b|preference optimi|teacher (?:steering|memory|steps|forcing|models?)"
         r"|teacher-free|student-aware|teachers? (?:to|for) (?:weak|small|llm)|follow the student|weak-to-strong"
         r"|noisy student|mean teacher|student networks?\b|self-evol")

TOPICS = {
    "Agents": r"\b(?:agents?|agentic)\b",
    "Tutoring": r"\btutor(?:s|ing)?\b",
    "Assessment": r"\b(?:assessments?|grading|scoring)\b",
    "Feedback": r"\bfeedback\b",
    "AI literacy": r"\bai literacy\b",
    "Teachers and educators": r"\b(?:teachers?|educators?|instructors?|faculty)\b",
    "Programming and software": r"\bprogramming\b|\bsoftware engineering\b|\bcoding\b",
    "Ethics and governance": r"\bethic|\bresponsib|\bgovernance\b|\bpolic(?:y|ies)\b|\bguidelines?\b",
    "Critical thinking": r"critical thinking|metacogni|cognitive offload|over-?reliance",
    "Academic integrity": r"\bintegrity\b|\bcheat|\bplagiari|\bmisconduct\b",
    "Privacy and safety": r"\bprivacy\b|\bsafety\b|\bsafeguard",
    "Low-resource and multilingual": r"low[- ]resource|multilingual|under-?served",
    "Learning analytics": r"\blearning analytics\b",
    "ChatGPT": r"\bchatgpt\b",
}
PRODUCTS = {
    "ChatGPT": r"\bchatgpt\b",
    "Gemini or Bard": r"\bgemini\b|\bbard\b",
    "Copilot": r"\bcopilot\b",
    "Claude": r"\bclaude\b",
    "DeepSeek": r"\bdeepseek\b",
}


def load_papers(strict=True):
    a = pd.read_csv(SNAP / "arxiv.csv.gz", dtype={"id": str})
    d = pd.to_datetime(a.first_submitted)
    a["year"] = d.dt.year
    keep = a.year.isin(YEARS) & (d.dt.month <= 11) & ~a.title.str.contains(SKIP, case=False)
    if strict:
        keep &= a.title.str.contains(EDU, case=False) & ~a.title.str.contains(MODEL, case=False)
    return a[keep].reset_index(drop=True)


def bh(p):
    """Benjamini-Hochberg adjusted p-values."""
    p = np.asarray(p, float)
    order = np.argsort(p)
    q = p[order] * len(p) / np.arange(1, len(p) + 1)
    q = np.minimum.accumulate(q[::-1])[::-1]
    out = np.empty_like(q)
    out[order] = np.minimum(q, 1)
    return out


def trend_p(c, totals):
    """Cochran-Armitage test: does the share move steadily across 2023-2026?"""
    n = np.array([totals[y] for y in YEARS], float)
    x = np.array([c[y] for y in YEARS], float)
    w = np.arange(len(YEARS), dtype=float)
    p = x.sum() / n.sum()
    t = (w * (x - n * p)).sum()
    var = p * (1 - p) * ((n * w ** 2).sum() - (n * w).sum() ** 2 / n.sum())
    z = t / np.sqrt(var)
    return z, 2 * norm.sf(abs(z))


def compare(counts, totals):
    """Two questions per topic: a steady four-year trend, and a jump from 2025 to 2026."""
    rows = []
    for name, c in counts.items():
        a, b = c[2026], c[2025]
        z, tp = trend_p(c, totals)
        p = fisher_exact([[a, totals[2026] - a], [b, totals[2025] - b]])[1]
        rows.append({"topic": name, **{f"n{y}": int(c[y]) for y in YEARS},
                     **{f"s{y}": 100 * c[y] / totals[y] for y in YEARS},
                     "change": 100 * (a / totals[2026] - b / totals[2025]), "p_year": p, "z": z, "p_trend": tp})
    t = pd.DataFrame(rows)
    t["q_year"], t["q_trend"] = bh(t.p_year), bh(t.p_trend)
    t["verdict"] = np.where(t.q_trend >= .05, "No clear trend", np.where(t.z > 0, "Rising", "Falling"))
    return t.sort_values("change", ascending=False).reset_index(drop=True)


def topics(papers, totals, patterns=TOPICS):
    return compare({k: papers[papers.title.str.contains(p, case=False)].year.value_counts()
                    .reindex(YEARS, fill_value=0) for k, p in patterns.items()}, totals)


def phrases(papers, totals):
    """Open-ended discovery: every 2-3 word phrase, tested with correction for the number tried."""
    omit = set(ENGLISH_STOP_WORDS) | set("based using study era lessons aware large scale scoping review systematic use".split())
    counts = {y: Counter() for y in YEARS}
    for title, y in zip(papers.title, papers.year):
        w = re.findall(r"[a-z0-9]+", title.lower())
        counts[y].update({" ".join(w[i:i + n]) for n in (2, 3) for i in range(len(w) - n + 1)
                          if not omit.intersection(w[i:i + n])})
    pool = {t for y in (2025, 2026) for t, c in counts[y].items() if c >= 6}
    return compare({t: {y: counts[y][t] for y in YEARS} for t in sorted(pool)}, totals)


def themes(papers):
    """Unsupervised NMF themes, with the share of each year's titles led by each theme."""
    common = """education educational learning ai llms llm chatgpt language model models large students student
    generative using based study teaching teacher teachers analysis evaluation exploring lessons framework data
    artificial intelligence approach case research survey review genai use""".split()
    v = TfidfVectorizer(stop_words=sorted(set(ENGLISH_STOP_WORDS) | set(common)), min_df=6, sublinear_tf=True)
    X = v.fit_transform(papers.title)
    m = NMF(n_components=14, init="nndsvda", random_state=7, max_iter=500)
    W = m.fit_transform(X)
    vocab = v.get_feature_names_out()
    lead = np.where(W.max(axis=1) > 0, W.argmax(axis=1), -1)
    share = pd.crosstab(lead, papers.year, normalize="columns") * 100
    return [{"keywords": ", ".join(vocab[c.argsort()[::-1][:5]]),
             **{f"s{y}": float(share.loc[k, y]) if k in share.index else 0.0 for y in YEARS}}
            for k, c in enumerate(m.components_)]


def run():
    broad = load_papers(strict=False)
    assert broad.year.value_counts().reindex(YEARS).tolist() == [325, 571, 917, 1174], "Sample differs from Model 04"
    papers = load_papers()
    totals = papers.year.value_counts().reindex(YEARS)
    topic, phrase, tools = topics(papers, totals), phrases(papers, totals), topics(papers, totals, PRODUCTS)
    hepi = pd.read_csv(SNAP / "hepi.csv")
    signals = pd.read_csv(SNAP / "signals.csv.gz")
    result = {"broad_total": len(broad), "totals": {int(k): int(v) for k, v in totals.items()},
              "topics": topic.to_dict("records"), "phrases_tested": len(phrase),
              "phrases_year_jumps": int((phrase.q_year < .05).sum()),
              "phrases": phrase[phrase.q_trend < .05].to_dict("records"),
              "phrases_top": phrase.head(12).to_dict("records"),
              "tools": tools.to_dict("records"), "themes": themes(papers),
              "hepi": hepi.to_dict("records"),
              "signals": signals.pivot(index="month", columns="topic", values="share_of_messages")
                                .mul(100).round(1).reset_index().to_dict("records")}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "outlook_analysis.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    topic.to_csv(OUT / "topic_trends.csv", index=False)
    phrase.to_csv(OUT / "phrase_tests.csv", index=False)
    return result


if __name__ == "__main__":
    r = run()
    show = ["topic", "n2023", "n2024", "n2025", "n2026", "s2025", "s2026", "change", "q_year", "q_trend", "verdict"]
    pd.set_option("display.width", 200)
    for k in ("topics", "phrases", "phrases_top", "tools"):
        print("\n" + k)
        print(pd.DataFrame(r[k])[show].round(3).to_string())
    print(r["totals"], r["phrases_year_jumps"], r["phrases_tested"], "phrases tested")
    print(pd.DataFrame(r["themes"]).round(1).to_string())

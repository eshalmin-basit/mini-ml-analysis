"""Predict each topic's share of AI in education paper titles over the next year.

A state-space model tracks each topic's underlying share (log-odds) from quarterly title counts. It weighs
each quarter by its sample size, so a small noisy quarter moves the estimate less than a large one. Each topic
gets its own volatility and trend settings, learned from its history and from what is typical across topics
(empirical Bayes). ChatGPT's 2023 spike therefore does not make every other topic look unstable.

Quarters are Jan-Mar, Apr-Jun, Jul-Sep and Oct-Nov. December is left out because the 2026 snapshot stops there.
"""
import json
from itertools import product

import numpy as np
import pandas as pd

import analysis

START, END = 2022, 2026
DRAWS = 20000
GRID = ([(q, 0, 0) for q in (0, .003, .01, .03, .1, .3)]
        + list(product([0, .01, .05], [.001, .004, .015, .05], [.8])))


def logit(p):
    return np.log(p / (1 - p))


def inv(x):
    return 1 / (1 + np.exp(-x))


def load():
    a = pd.read_csv(analysis.SNAP / "arxiv.csv.gz", dtype={"id": str})
    d, t = pd.to_datetime(a.first_submitted), a.title
    a["q"] = (d.dt.year - START) * 4 + (d.dt.month - 1) // 3
    keep = (d.dt.year.between(START, END) & (d.dt.month <= 11) & ~t.str.contains(analysis.SKIP, case=False)
            & t.str.contains(analysis.EDU, case=False) & ~t.str.contains(analysis.MODEL, case=False))
    a = a[keep]
    quarters = range((END - START + 1) * 4)
    n = a.q.value_counts().reindex(quarters, fill_value=0).to_numpy(float)
    c = np.array([a[a.title.str.contains(p, case=False)].q.value_counts().reindex(quarters, fill_value=0)
                  for p in analysis.TOPICS.values()], float)
    return list(analysis.TOPICS), c, n


def kalman(c, n, setting):
    """Filter all topics at once. Returns final state, covariance and each topic's log likelihood."""
    q_level, q_slope, phi = setting
    k = len(c)
    F, Q = np.array([[1, phi], [0, phi]]), np.diag([q_level, q_slope])
    first = (c[:, :4].sum(1) + .5) / (n[:4].sum() + 1)
    m = np.stack([logit(first), np.zeros(k)], 1)
    P = np.tile(np.diag([1.0, .02 if q_slope else 0.0]), (k, 1, 1))
    ll = np.zeros(k)
    for t in range(c.shape[1]):
        m, P = m @ F.T, F @ P @ F.T + Q
        p = np.clip(inv(m[:, 0]), .002, .6)
        # Binomial count, linearised around the current estimate.
        y = m[:, 0] + (c[:, t] / n[t] - p) / (p * (1 - p))
        r = 1 / (n[t] * p * (1 - p))
        s = P[:, 0, 0] + r
        e = y - m[:, 0]
        if t >= 4:
            ll += -.5 * (np.log(s / r) + e ** 2 / s)
        gain = P[:, :, 0] / s[:, None]
        m = m + gain * np.clip(e, -2.5, 2.5)[:, None]
        P = P - gain[:, :, None] * P[:, None, 0, :]
    return m, P, ll


def setting_weights(ll, rounds=200):
    """How plausible each setting is for each topic. The shared prior is learned from all topics (EM)."""
    prior = np.full(ll.shape[1], 1 / ll.shape[1])
    for _ in range(rounds):
        w = prior * np.exp(ll - ll.max(1, keepdims=True))
        w /= w.sum(1, keepdims=True)
        prior = (w.sum(0) + 1 / ll.shape[1]) / (len(ll) + 1)
    return w


def predict(c, n, seed=7):
    """Simulate the next four quarters. Every input ends at the forecast date."""
    fits = [kalman(c, n, g) for g in GRID]
    weights = setting_weights(np.stack([f[2] for f in fits], 1))
    rng = np.random.default_rng(seed)
    volume = n[-4:]
    out, sims = [], []
    for i in range(len(c)):
        g = rng.choice(len(GRID), DRAWS, p=weights[i])
        q_level, q_slope, phi = np.array(GRID)[g].T
        m = np.stack([f[0][i] for f in fits])[g]
        L = np.stack([np.linalg.cholesky(f[1][i] + 1e-9 * np.eye(2)) for f in fits])[g]
        x = m + (L @ rng.normal(size=(DRAWS, 2, 1)))[:, :, 0]
        hits, latent = np.zeros(DRAWS), np.zeros(DRAWS)
        for v in volume:
            level = x[:, 0] + phi * x[:, 1] + rng.normal(size=DRAWS) * np.sqrt(q_level)
            x = np.stack([level, phi * x[:, 1] + rng.normal(size=DRAWS) * np.sqrt(q_slope)], 1)
            p = inv(x[:, 0])
            hits += rng.binomial(int(v), p)
            latent += v * p
        share, latent = 100 * hits / volume.sum(), 100 * latent / volume.sum()
        sims.append(share)
        last = 100 * c[i, -4:].sum() / volume.sum()
        out.append({"last": last, "estimate": float(np.median(latent)),
                    "low": float(np.quantile(share, .1)), "high": float(np.quantile(share, .9)),
                    "p_rise": float((share > last).mean() + .5 * (share == last).mean())})
    sims = np.array(sims)
    f = pd.DataFrame(out)
    # Chance of being the largest topic, treating topics as independent.
    f["p_top"] = np.bincount(sims.argmax(0), minlength=len(c)) / DRAWS
    return f


def call(p):
    return "Likely up" if p >= .7 else "Leaning up" if p >= .6 else "Likely down" if p <= .3 else "Leaning down" if p <= .4 else "Too close to call"


def backtest(topics, c, n, first_origin=8):
    """Stand at the end of each quarter, predict the next four, then compare with what happened."""
    rows = []
    for o in range(first_origin, c.shape[1] - 3):
        past, pn = c[:, :o], n[:o]
        f = predict(past, pn)
        f.insert(0, "topic", topics)
        f["origin"] = o
        f["actual"] = 100 * c[:, o:o + 4].sum(1) / n[o:o + 4].sum()
        f["repeat"] = f["last"]
        f["two_year_mean"] = 100 * past[:, -8:].sum(1) / pn[-8:].sum()
        f["blend"] = (f["repeat"] + f.estimate) / 2
        rows.append(f)
    return pd.concat(rows, ignore_index=True)


def scores(b):
    up = (b.actual > b["last"]).astype(float)
    moved = (b.actual - b["last"]).abs() >= 1
    rows = []
    for m in ["repeat", "two_year_mean", "estimate", "blend"]:
        e = (b[m] - b.actual).abs()
        ok = (b[m] > b["last"]) == (b.actual > b["last"])
        rows.append({"model": m, "mae": e.mean(), "mae_no_chatgpt": e[b.topic != "ChatGPT"].mean(),
                     **{f"o{o}": e[b.origin == o].mean() for o in sorted(b.origin.unique())},
                     "direction": np.nan if m == "repeat" else 100 * ok[moved].mean()})
    summary = {"tests": len(b), "big_moves": int(moved.sum()), "brier": float(((b.p_rise - up) ** 2).mean()),
               "coverage80": float(100 * ((b.actual >= b.low) & (b.actual <= b.high)).mean())}
    confident = (b.p_rise - .5).abs() >= .2
    summary["confident_calls"] = int(confident.sum())
    summary["confident_right"] = int(((b.p_rise > .5) == (up == 1))[confident].sum())
    return pd.DataFrame(rows), summary


def scorecard(result):
    """Save the 2027 predictions once. An existing file is never overwritten, so they stay locked."""
    path = analysis.ROOT / "data" / "scorecard_2027.csv"
    if path.exists():
        return path
    now = pd.DataFrame(result["forecast"])[["topic", "last", "estimate", "low", "high", "call"]]
    now.insert(0, "model", "current")
    first = json.loads((analysis.OUT / "model03_records.json").read_text(encoding="utf-8"))["forecast_2027.csv"]
    first += json.loads((analysis.OUT / "student_use_and_pilots.json").read_text(encoding="utf-8"))["extra"]
    old = pd.DataFrame([{"model": "first", "topic": r["topic"], "last": float(r["repeat"]), "estimate": float(r["blend"])} for r in first])
    t = pd.concat([now, old]).rename(columns={"last": "share_2026", "estimate": "predicted_2027"})
    t["actual_2027"] = np.nan
    t.round(4).to_csv(path, index=False)
    return path


def score_2027():
    """Compare filled-in actual_2027 shares with the saved predictions and with repeating 2026.

    Each model has its own title screen, so measure actual_2027 with the matching screen.
    """
    t = pd.read_csv(analysis.ROOT / "data" / "scorecard_2027.csv")
    done = t.dropna(subset=["actual_2027"])
    print(f"{len(done)} of {len(t)} outcomes available")
    if done.empty:
        return done
    if not done.actual_2027.between(0, 100).all():
        raise ValueError("actual_2027 must be a percentage from 0 to 100")
    done = done.assign(model_miss=(done.predicted_2027 - done.actual_2027).abs(), repeat_miss=(done.share_2026 - done.actual_2027).abs())
    return done.groupby("model")[["model_miss", "repeat_miss"]].mean()


def run():
    topics, c, n = load()
    years = c.reshape(len(c), -1, 4).sum(2) / n.reshape(-1, 4).sum(1) * 100
    f = predict(c, n)
    f.insert(0, "topic", topics)
    f["call"] = f.p_rise.map(call)
    f["history"] = [[round(float(v), 3) for v in row[1:]] for row in years]
    b = backtest(topics, c, n)
    table, summary = scores(b)
    last_year = b[b.origin == b.origin.max()]
    result = {"forecast": f.to_dict("records"), "summary": summary,
              "scores": json.loads(table.to_json(orient="records")),
              "replay_2026": last_year[["topic", "last", "estimate", "low", "high", "p_rise", "actual"]].to_dict("records")}
    analysis.OUT.mkdir(parents=True, exist_ok=True)
    (analysis.OUT / "forecast_2027.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    f.drop(columns="history").to_csv(analysis.OUT / "forecast_2027.csv", index=False)
    b.to_csv(analysis.OUT / "forecast_backtest.csv", index=False)
    scorecard(result)
    return result


if __name__ == "__main__":
    pd.set_option("display.width", 230, "display.max_columns", 40)
    r = run()
    print(pd.DataFrame(r["scores"]).round(2).to_string())
    print(r["summary"])
    print(pd.DataFrame(r["forecast"]).drop(columns="history").round(2).to_string())
    print(pd.DataFrame(r["replay_2026"]).round(2).to_string())

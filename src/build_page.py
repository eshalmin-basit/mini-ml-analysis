"""Add the annual outlook to the AI Ready School page and write docs/index.html.

The page template, first-model records, student use tables and pilot ideas come from the final
notebook. They are saved once into app/ and data/processed/, then reused.
"""
import ast
import json
from html import escape as e
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = Path.home() / "Downloads" / "aireadyschool (1).ipynb"
TEMPLATE = ROOT / "app" / "template.html"
RECORDS = ROOT / "data" / "processed" / "model03_records.json"
EXTENSION = ROOT / "data" / "processed" / "student_use_and_pilots.json"
Y = [2023, 2024, 2025, 2026]

PEW25 = "https://www.pewresearch.org/internet/2025/12/09/teens-social-media-and-ai-chatbots-2025/"
PEW26 = "https://www.pewresearch.org/internet/2026/02/24/how-teens-use-and-view-ai/"
RAND_USE = "https://www.rand.org/pubs/research_reports/RRA4180-1.html"
RAND_PD = "https://www.rand.org/pubs/research_reports/RRA956-31.html"
EDWEEK = "https://edweek.org/technology/more-schools-are-providing-ai-training-for-teachers-is-it-any-good/2026/05"
HEPI = "https://www.hepi.ac.uk/reports/student-generative-ai-survey-2026/"
INDIA = "https://techwireasia.com/2025/11/india-ai-curriculum-schools-2026/"
UNESCO = "https://www.uoc.edu/en/blogs/unesco-chair/read-now-unesco-ai-competency-framework-for-teachers"
SCORECARD = "https://github.com/eshalmin-basit/mini-ml-analysis/blob/main/data/scorecard_2027.csv"
SIGNALS = "https://openai.com/signals/data-download/"

# Pew topline, question TCHATSPEC, based on all 1,458 US teens. Several answers allowed.
TOOLS = [("ChatGPT", 59), ("Gemini", 23), ("Meta AI", 20), ("Copilot", 14), ("Character.ai", 9), ("Claude", 3)]


def link(url, text):
    return f'<a href="{url}" target="_blank" rel="noopener">{e(text)}</a>'


def load_inputs():
    if not all(p.exists() for p in (TEMPLATE, RECORDS, EXTENSION)):
        cells = json.loads(NOTEBOOK.read_text(encoding="utf-8"))["cells"]
        src = next(c for c in ("".join(c["source"]) for c in cells) if "outlook07_html = " in c)
        html = next(n.value.value for n in ast.parse(src).body
                    if isinstance(n, ast.Assign) and n.targets[0].id == "outlook07_html")
        for tag, path, mark in [("records", RECORDS, "__DATA__"), ("extension", EXTENSION, "__EXTENSION__")]:
            start = html.index(">", html.index(f'id="{tag}"')) + 1
            end = html.index("</script>", start)
            path.write_text(json.dumps(json.loads(html[start:end]), indent=1, ensure_ascii=False), encoding="utf-8")
            html = html[:start] + mark + html[end:]
        TEMPLATE.write_text(html, encoding="utf-8")
    return [TEMPLATE.read_text(encoding="utf-8")] + [json.loads(p.read_text(encoding="utf-8")) for p in (RECORDS, EXTENSION)]


def line_chart(series, top, label):
    L, R, T, B = 47, 440, 24, 226
    X, V = (lambda i: L + (R - L) * i / 3), (lambda v: B - (B - T) * v / top)
    s = f'<svg class="chart" viewBox="0 0 530 262" role="img" aria-label="{e(label)}" font-size="14" fill="#5a5263">'
    for k in range(4):
        v = top * k / 3
        s += f'<path d="M{L} {V(v):.1f}H{R}" stroke="#e7e3e8"/><text x="{L-8}" y="{V(v)+5:.1f}" text-anchor="end">{v:.0f}%</text>'
    for i, y in enumerate(Y):
        s += f'<text x="{X(i):.1f}" y="252" text-anchor="middle">{y}</text>'
    for name, vals, color in series:
        s += f'<polyline fill="none" stroke="{color}" stroke-width="2.5" stroke-linejoin="round" points="{" ".join(f"{X(i):.1f},{V(v):.1f}" for i, v in enumerate(vals))}"/>'
        for i, v in enumerate(vals):
            s += f'<circle cx="{X(i):.1f}" cy="{V(v):.1f}" r="5" fill="{color}" stroke="white" stroke-width="2"><title>{e(name)}, {Y[i]}: {v:.1f}% of titles</title></circle>'
        s += f'<text x="{R+11}" y="{V(vals[-1])+1:.1f}" fill="#110918" font-weight="600">{e(name)}</text><text x="{R+11}" y="{V(vals[-1])+18:.1f}">{vals[-1]:.1f}%</text>'
    return s + "</svg>"


def bars(rows, top, color="var(--focus)"):
    return '<div class="bars">' + "".join(
        f'<div><span>{e(n)}</span><i><b style="width:{100*v/top:.1f}%;background:{color if k == 0 else "#a79bb3"}"></b></i><strong>{v}%</strong></div>'
        for k, (n, v) in enumerate(rows)) + "</div>"


def predictions(r):
    f = sorted(r["forecast"], key=lambda t: -t["estimate"])
    top = f[0]
    by = {t["topic"]: t for t in f}
    assert top["topic"] == "Tutoring" and .6 <= top["p_top"] < .75, "The headline no longer matches the forecast"
    assert by["Feedback"]["call"] == "Leaning up" and {t["topic"] for t in f if t["call"] == "Likely down"} == {"Academic integrity", "Privacy and safety"}
    sc = {m["model"]: m for m in r["scores"]}
    q = r["summary"]
    past = r["replay_2026"]
    right = sum((t["p_rise"] > .5) == (t["actual"] > t["last"]) for t in past)
    inside = sum(t["low"] <= t["actual"] <= t["high"] for t in past)
    x = lambda v: f"{min(100, v / 18 * 100):.2f}%"
    cls = lambda c: "up" if "up" in c else "down" if "down" in c else "flat"
    rows = "".join(
        f'<button class="fc" data-t="{e(t["topic"])}" aria-pressed="{"true" if t is top else "false"}"><span>{e(t["topic"])}</span>'
        f'<i><u style="left:{x(t["low"])};width:calc({x(t["high"])} - {x(t["low"])})"></u><s style="left:{x(t["last"])}"></s><b style="left:{x(t["estimate"])}"></b></i>'
        f'<strong>{t["estimate"]:.1f}%</strong><em class="{cls(t["call"])}">{e(t["call"])}</em></button>' for t in f)
    replay = "".join(
        f'<tr><td>{e(t["topic"])}</td><td>{t["last"]:.1f}%</td><td>{t["estimate"]:.1f}%</td><td>{t["low"]:.1f}–{t["high"]:.1f}%</td><td class="pct">{t["actual"]:.1f}%</td></tr>'
        for t in sorted(past, key=lambda t: -t["actual"]))
    data = json.dumps([{k: t[k] for k in ("topic", "last", "estimate", "low", "high", "p_rise", "call", "history")} for t in f]).replace("<", r"\u003c")
    return f'''<section id="predict">
<div class="lede one"><div><h1>AI tutoring will probably stay the top topic in 2027</h1>
<p class="lead">Our model gives tutoring a {100*top["p_top"]:.0f}% chance of being the largest of 14 topics in AI in education research next year. It expects most topics to stay close to their 2026 share. Feedback is leaning up. Academic integrity and privacy are likely to slip back after a strong 2026.</p></div></div>

<div class="part tight"><div class="grid wide-left"><article class="panel"><h2>Predicted share of papers in 2027</h2>
<div class="key"><span><b></b>2027 prediction</span><span><u></u>Likely range</span><span><s></s>2026 actual</span></div>
<div class="fcs">{rows}</div><div class="scale"><span></span><i><small style="left:0">0%</small><small style="left:33.33%">6%</small><small style="left:66.67%">12%</small><small style="left:100%">18%</small></i></div>
<p class="muted">Share of arXiv paper titles on AI in education, January–November. A title can match several topics.</p></article>
<article class="panel"><h2 id="pName"></h2><div id="pChart"></div><p id="pText"></p>
<p class="muted">“Likely” means at least a 70% chance of moving that way, “leaning” 60 to 70%. Anything closer to even is too close to call.</p></article></div></div>

<div class="part"><h2>How far can you trust this?</h2>
<p class="intro">We went back to nine past dates, hid everything after each one, predicted the following year for all 14 topics and compared the result with what happened. Test years overlap, so these are not {q["tests"]} independent tests.</p>
<div class="figures"><div><strong>{q["confident_right"]} of {q["confident_calls"]}</strong><p>calls were right when the model was confident (“likely up” or “likely down”).</p></div>
<div><strong>{sc["estimate"]["direction"]:.0f}%</strong><p>of larger moves, one point or more, were called in the right direction. A coin toss gets 50%.</p></div>
<div><strong>{sc["estimate"]["mae"]:.2f} pts</strong><p>average miss, against {sc["repeat"]["mae"]:.2f} for simply repeating last year’s share.</p></div></div>
<div class="grid"><article class="panel"><h3>What it would have said about 2026</h3><div class="scroll"><table><thead><tr><th>Topic</th><th>2025</th><th>Predicted</th><th>Range</th><th>Actual</th></tr></thead><tbody>{replay}</tbody></table></div></article>
<article class="panel"><h3>What it gets wrong</h3><p>Using data only up to 2025, the model called the direction of {right} of 14 topics correctly for 2026, and {inside} landed inside the likely range. It missed the jump in tutoring.</p>
<p><b>Most of its edge comes from ChatGPT.</b> Without that topic, repeating last year’s share does slightly better: an average miss of {sc["repeat"]["mae_no_chatgpt"]:.2f} points against {sc["estimate"]["mae_no_chatgpt"]:.2f}. Use the direction and range more than the exact number.</p>
<p><b>It cannot see surprises.</b> No model trained on 2022 would have predicted ChatGPT’s effect in 2023. A new product or policy could do the same in 2027.</p>
<p><b>Small topics are fragile.</b> Academic integrity had 12 titles in 2026, so a few papers can change the result.</p>
<p><b>We can check it next year.</b> Every 2027 prediction is saved in a {link(SCORECARD, "public scorecard")}, with space for the real figures.</p></article></div></div>
<details><summary>How the model works</summary>
<p>A state-space model tracks each topic’s underlying share from quarterly title counts since 2022. It trusts large quarters more than small ones, and learns how volatile each topic is from its own history and from the other topics. It then simulates the next year 20,000 times. The likely range holds the middle 80% of those simulations. In the backtest it held the true value {q["coverage80"]:.0f}% of the time, so it is slightly cautious.</p>
<p>The chance of being the top topic treats topics as independent. The topic list was written with knowledge of recent years, which flatters any backtest a little. These predictions describe research papers, not how many schools or students use AI. An earlier model, trained on a wider set of titles, is kept in the ML Research Lab.</p></details>
</section>
<script id="predictData" type="application/json">{data}</script>
'''


PREDICT_JS = '''
{const P=JSON.parse($('predictData').textContent),rows=[...document.querySelectorAll('.fc')];
const show=name=>{const t=P.find(p=>p.topic===name),v=[...t.history,t.estimate],top=Math.max(3,Math.ceil(Math.max(t.high,...t.history)*1.12/3)*3),L=46,R=492,T=16,B=226,X=i=>L+(R-L)*i/4,Y=n=>B-n*(B-T)/top;
 let s='<svg class="chart" viewBox="0 0 530 260" role="img" aria-label="'+t.topic+': '+t.history.map((n,i)=>(2023+i)+' '+n.toFixed(1)+'%').join(', ')+', 2027 predicted '+t.estimate.toFixed(1)+'%" font-size="14" fill="#5a5263">';
 for(let k=0;k<4;k++)s+='<path d="M'+L+' '+Y(top*k/3)+'H'+R+'" stroke="#e7e3e8"/><text x="'+(L-8)+'" y="'+(Y(top*k/3)+5)+'" text-anchor="end">'+(top*k/3)+'%</text>';
 for(let i=0;i<5;i++)s+='<text x="'+X(i)+'" y="250" text-anchor="middle">'+(2023+i)+'</text>';
 s+='<path d="M'+X(3)+' '+Y(v[3])+'L'+X(4)+' '+Y(t.high)+'V'+Y(t.low)+'Z" fill="#bd1755" opacity=".13"/><polyline fill="none" stroke="#403251" stroke-width="2.5" points="'+t.history.map((n,i)=>X(i)+','+Y(n)).join(' ')+'"/><path d="M'+X(3)+' '+Y(v[3])+'L'+X(4)+' '+Y(v[4])+'" stroke="#bd1755" stroke-width="2.5" stroke-dasharray="7 5"/>';
 v.forEach((n,i)=>s+='<circle cx="'+X(i)+'" cy="'+Y(n)+'" r="5" fill="'+(i<4?'#403251':'#bd1755')+'" stroke="white" stroke-width="2"><title>'+(2023+i)+': '+n.toFixed(1)+'%</title></circle>');
 $('pName').textContent=t.topic;$('pChart').innerHTML=s+'</svg>';
 const pr=Math.round(t.p_rise*100);
 $('pText').textContent='We predict '+t.estimate.toFixed(1)+'% in 2027, and likely between '+t.low.toFixed(1)+'% and '+t.high.toFixed(1)+'%. In 2026 it was '+t.last.toFixed(1)+'%. Chance of a higher share: '+pr+'%.';
 rows.forEach(r=>r.setAttribute('aria-pressed',r.dataset.t===name))};
rows.forEach(r=>r.onclick=()=>{show(r.dataset.t);if(innerWidth<920)$('pName').scrollIntoView({block:'start'})});show(P[0].topic)}
'''


def section(a):
    topic = {t["topic"]: t for t in a["topics"]}
    ag, cg, tu = topic["Agents"], topic["ChatGPT"], topic["Tutoring"]
    up = {t["topic"] for t in a["topics"] if t["verdict"] == "Rising"}
    down = {t["topic"] for t in a["topics"] if t["verdict"] == "Falling"}
    assert up == {"Tutoring", "Agents", "AI literacy", "Low-resource and multilingual"} and down == {"ChatGPT"}, "The text no longer matches the data"
    assert max(a["topics"], key=lambda t: t["s2026"])["topic"] == "Tutoring"
    rising = [p for p in a["phrases"] if p["verdict"] == "Rising"]
    assert a["phrases_year_jumps"] == 0 and {"llm tutors", "ai tutoring", "ai tutors", "multi agent"} <= {p["topic"] for p in rising}
    h = {int(r["survey_edition"]): r for r in a["hepi"]}
    uses = [("Explain concepts", "explain_concepts_pct"), ("Summarise an article", "summarize_article_pct"),
            ("Suggest research ideas", "research_ideas_pct"),
            ("Put AI text straight into work", "direct_inclusion_pct"), ("None of these uses", "none_pct")]
    sig0, sig1 = a["signals"][0], a["signals"][-1]
    s = lambda t, y: f'{topic[t][f"s{y}"]:.1f}%'
    name = lambda p: p[0].upper() + p[1:] if not p.startswith(("ai ", "llm ")) else p.replace("ai ", "AI ", 1).replace("llm ", "LLM ", 1)
    fix = lambda p: name(p).replace("llms", "LLMs").replace("agentic ai", "agentic AI").replace("Agentic ai", "Agentic AI")
    phrase_rows = "".join(
        f'<tr><td>{e(fix(p["topic"]))}</td>' + "".join(f'<td>{p[f"n{y}"]}</td>' for y in Y) + f'<td class="pct">{p["s2026"]:.1f}%</td></tr>'
        for p in sorted(rising, key=lambda p: -p["s2026"]))
    topic_rows = "".join(
        f'<tr><td>{e(t["topic"])}</td>' + "".join(f'<td>{t[f"s{y}"]:.1f}%</td>' for y in Y) + f'<td>{"Unclear" if t["verdict"] == "No clear trend" else "<b>" + t["verdict"] + "</b>"}</td></tr>'
        for t in sorted(a["topics"], key=lambda t: -t["s2026"]))
    use_rows = "".join(f'<tr><td>{e(n)}</td>' + "".join(f"<td>{h[y][k]:.0f}%</td>" for y in (2024, 2025, 2026)) + "</tr>" for n, k in uses)

    opps = [
        ("Training and coaching for teachers", "Strong",
         f'{link(EDWEEK, "42% of US teachers")} had received no AI training as of last winter. India planned to make AI and computational thinking mandatory from Class 3 in 2026–27, with training for {link(INDIA, "over 10 million teachers")}.',
         "Practical courses tied to the lessons teachers already give, with follow-up coaching."),
        ("AI tutors that explain, with teacher oversight", "Strong",
         f'{link(HEPI, "61% of UK undergraduates")} use AI to explain concepts, up from 36% two years earlier. Tutoring grew from {s("Tutoring", 2023)} to {s("Tutoring", 2026)} of research titles.',
         "Tutors that guide without handing over answers, and show teachers what was asked."),
        ("Assessment that still works when students have AI", "Moderate",
         f'{link(PEW26, "59% of US teens")} say students at their school use AI to cheat at least somewhat often. Research on integrity is still small: {topic["Academic integrity"]["n2026"]} titles in 2026.',
         "Oral, in-class and process-based tasks, with marking support. Not another AI detector."),
        ("AI literacy lessons for students", "Moderate",
         f'{link(RAND_USE, "Over 80% of US students")} said teachers had not explicitly taught them how to use AI for schoolwork. AI literacy made up {s("AI literacy", 2026)} of titles in 2026, up from {s("AI literacy", 2023)} in 2023.',
         "Short, age-graded units that fit an existing timetable."),
        ("Classroom agents", "Early",
         f'Research is growing quickly, from {s("Agents", 2023)} to {s("Agents", 2026)} of titles. We found no survey showing that schools are asking for them yet.',
         "Small pilots on teacher workload before any student-facing launch."),
    ]
    opp = "".join(f'<article><div><h3>{e(t)}</h3><span class="tag {c.lower()}">{c} evidence</span></div><p>{ev}</p><p><b>Where to start.</b> {e(do)}</p></article>' for t, c, ev, do in opps)

    skills = [
        ("Teach with AI, not around it", "AI pedagogy", "Students already use AI mainly to have ideas explained.", "Plan one lesson where students question and correct an AI explanation."),
        ("Redesign tasks and marking", "Ethics of AI", "Most US teens see AI cheating as a regular event at their school.", "Take one take-home task and add a draft, a conversation or an in-class step."),
        ("Teach students to use AI well", "Human-centred mindset", "Most US students say no teacher has shown them how.", "Agree one class rule on when AI helps learning and when it replaces it."),
        ("Check what AI produces", "AI foundations and applications", "Tools change quickly, so judging output lasts longer than knowing one product.", "Test one tool on questions you know well and keep a list of its mistakes."),
        ("Keep learning with colleagues", "AI for professional learning", "Only 9% of US teachers report ongoing AI training.", "Set up a monthly half hour to share what worked and what failed."),
    ]
    skill = "".join(f"<tr><td><b>{e(a_)}</b><small>{e(b)}</small></td><td>{e(c)}</td><td>{e(d)}</td></tr>" for a_, b, c, d in skills)

    return f'''<section id="annual">
<div class="lede"><div><h1>AI tutoring now leads research on AI in education</h1>
<p class="lead">Tutoring appears in {tu["s2026"]:.0f}% of 2026 paper titles, up from {tu["s2023"]:.0f}% in 2023 and more than any other topic we track. AI agents are growing too, while ChatGPT has faded from {cg["s2023"]:.0f}% to {cg["s2026"]:.0f}%. Students already use AI as a matter of course. Teacher training has not caught up.</p>
<nav class="jump" aria-label="In this outlook"><a href="#annual" data-to="s-topics">Emerging topics</a><a href="#annual" data-to="s-adoption">Student adoption</a><a href="#annual" data-to="s-tools">AI tools</a><a href="#annual" data-to="s-market">EdTech opportunities</a><a href="#annual" data-to="s-skills">Teacher skills</a></nav></div>
<figure>{line_chart([("ChatGPT", [cg[f"s{y}"] for y in Y], "#a79bb3"), ("Agents", [ag[f"s{y}"] for y in Y], "#6b4fa0"), ("Tutoring", [tu[f"s{y}"] for y in Y], "#bd1755")], 24, "Share of AI in education paper titles, 2023 to 2026. Tutoring and agents rise and ChatGPT falls.")}
<figcaption>Share of arXiv paper titles on AI in education, January–November each year</figcaption></figure></div>

<div class="part" id="s-topics"><h2>Emerging topics: four are clearly rising</h2>
<p class="intro">Across {sum(a["totals"].values()):,} paper titles, tutoring, agents, AI literacy and low-resource settings are growing as a share of research. The last is still small, with {topic["Low-resource and multilingual"]["n2026"]} titles in 2026. We also tested the {a["phrases_tested"]} phrases used most in recent titles, without choosing them in advance. These {len(rising)} rose, and many are different ways of naming the same thing.</p>
<div class="grid"><article class="panel"><h3>Phrases on a steady rise</h3><div class="scroll"><table><thead><tr><th>Phrase</th>{"".join(f"<th>{y}</th>" for y in Y)}<th>Share</th></tr></thead><tbody>{phrase_rows}</tbody></table></div><p class="muted">Number of titles each year, and share of 2026 titles. The sample grew from {a["totals"]["2023"]} titles in 2023 to {a["totals"]["2026"]} in 2026, so we test shares and not counts.</p></article>
<article class="panel"><h3>All 14 topics we track</h3><div class="scroll"><table><thead><tr><th>Topic</th>{"".join(f"<th>{y}</th>" for y in Y)}<th>Trend</th></tr></thead><tbody>{topic_rows}</tbody></table></div><p class="muted">One year is not a trend. No topic or phrase made a jump from 2025 to 2026 that we could tell apart from chance.</p></article></div></div>

<div class="part" id="s-adoption"><h2>Student adoption: using AI is now the norm</h2>
<div class="figures"><div><strong>{h[2024]["none_pct"]}% → {h[2026]["none_pct"]}%</strong><p>UK undergraduates reporting none of the listed AI uses, 2024 to 2026. {link(HEPI, "HEPI and Kortext")}</p></div>
<div><strong>54%</strong><p>US teens who have used chatbots for schoolwork, autumn 2025. {link(PEW26, "Pew Research Center")}</p></div>
<div><strong>53%</strong><p>US English, maths and science teachers who used AI for school in 2025. {link(RAND_USE, "RAND")}</p></div></div>
<div class="grid"><article class="panel"><h3>How UK undergraduates use AI</h3><div class="scroll"><table><thead><tr><th>Use</th><th>2024</th><th>2025</th><th>2026</th></tr></thead><tbody>{use_rows}</tbody></table></div><p class="muted">Several answers allowed. Each edition surveyed a different group of students. <a href="#usage">See every activity</a></p></article>
<article class="panel"><h3>What this means</h3><p>Most of the growth came between 2024 and 2025. Since then the main uses have levelled off, but putting AI text straight into work rose from {h[2025]["direct_inclusion_pct"]}% to {h[2026]["direct_inclusion_pct"]}%.</p><p>Heavy reliance is still unusual. One in ten US teens do all or most of their schoolwork with a chatbot’s help.</p><p>Among everyone who uses ChatGPT worldwide, not only students, writing fell from {sig0["Writing"]:.0f}% to {sig1["Writing"]:.0f}% of messages between July 2024 and September 2026, while seeking information rose from {sig0["Seeking information"]:.0f}% to {sig1["Seeking information"]:.0f}%. {link(SIGNALS, "OpenAI Signals")}</p></article></div></div>

<div class="part" id="s-tools"><h2>AI tools: ChatGPT leads by more than two to one</h2>
<div class="grid"><article class="panel"><h3>Chatbots US teens ever use</h3>{bars(TOOLS, 60)}<p class="muted">1,458 teens aged 13–17, 25 September to 9 October 2025. Several answers allowed. {link(PEW25, "Pew Research Center")}</p></article>
<article class="panel"><h3>How to read this</h3><p>This shows which tools teens use, not which they like best. We found no reliable survey that asks students directly for their preferred tool, or one that covers Indian students.</p><p>Researchers are moving away from naming products. ChatGPT appeared in {cg["n2023"]} of {a["totals"]["2023"]} titles in 2023 and {cg["n2026"]} of {a["totals"]["2026"]:,} in 2026. No rival replaced it.</p><p><b>For schools:</b> write policies and training around tasks, not around one product.</p></article></div></div>

<div class="part" id="s-market"><h2>EdTech opportunities: start with teachers</h2>
<p class="intro">Each opportunity is ranked by our judgement of how well surveys show the need and whether research is moving the same way. This is not a market size or revenue forecast.</p>
<div class="opps">{opp}</div></div>

<div class="part" id="s-skills"><h2>Teacher skills: five to build in 2027</h2>
<p class="intro">For classroom experiments to go with these, see <a href="#actions">What to try</a>. Our recommendations are matched to the five areas of {link(UNESCO, "UNESCO’s AI competency framework for teachers")}.</p>
<article class="panel"><table class="skills"><thead><tr><th>Skill and UNESCO area</th><th>Why now</th><th>A first step</th></tr></thead><tbody>{skill}</tbody></table></article>
<p class="muted wide">Training access is uneven. In autumn 2024, 67% of low-poverty US districts had trained teachers on AI, against 39% of high-poverty districts. {link(RAND_PD, "RAND")}</p></div>

<details><summary>How we made this outlook, and its limits</summary>
<p><b>Research trends.</b> Titles come from Cornell’s arXiv metadata (CC0), December 2026 snapshot. We started from the {a["broad_total"]:,} titles in our original screen and kept {sum(a["totals"].values()):,} that name an education setting and are not about training AI models. We tightened the screen after reading the 2026 titles, and a few off-topic papers remain. arXiv is strong in computing and weak in classroom research, so it shows where technical research is going and not what schools do. Trends use a Cochran–Armitage test across four years, and single-year jumps a Fisher exact test. Both are corrected for the number of comparisons (Benjamini–Hochberg, 5%). Phrases were chosen because they were common in 2025 or 2026, which favours recent ones.</p>
<p><b>Surveys.</b> They cover the UK and the US and ask different questions, so their percentages should not be compared with each other. The India curriculum details come from a November 2025 news report on the government’s plan.</p>
<p><b>Predictions.</b> The 2027 Predictions tab uses the same titles and topics as this page.</p>
<p><b>Judgement.</b> The opportunities and teacher skills are our reading of this evidence. They are not outputs of a model.</p></details>
</section>
'''


CSS = '''
header nav{flex-wrap:wrap}.intro a,.muted a{color:var(--focus)}
@media(max-width:760px){header nav{gap:0 18px;justify-content:flex-start}}
@media(max-width:460px){header nav{display:flex}header nav a{text-align:left}}
.lede.one{grid-template-columns:minmax(0,1fr);padding:26px 0 34px}.lede.one h1{max-width:17em}.lede.one .lead{max-width:760px}.part.tight{padding-top:26px}.grid.wide-left{grid-template-columns:minmax(0,1.35fr) minmax(0,1fr);align-items:start}
.fc,.scale{display:grid;grid-template-columns:172px minmax(0,1fr) 52px 122px;gap:12px;align-items:center;width:100%}.fc{border:0;border-top:1px solid #edeaec;border-radius:0;background:none;min-height:44px;padding:4px 6px;text-align:left;font-size:15px}.fc:hover{background:#fff4f8;color:var(--ink)}.fc[aria-pressed=true]{background:var(--tint)}.fc[aria-pressed=true] span{font-weight:650}
.fc i{position:relative;height:20px;display:block}.fc u{position:absolute;top:6px;height:8px;border-radius:4px;background:#e3b3c6}.fc b{position:absolute;top:4px;width:12px;height:12px;margin-left:-6px;border-radius:50%;background:var(--focus)}.fc s{position:absolute;top:0;width:3px;height:20px;margin-left:-1.5px;background:#403251}
.fc strong{text-align:right;font-weight:650}.fc em{font-style:normal;font-size:14px;color:var(--muted)}.fc em.up,.fc em.down{color:var(--ink);font-weight:600}.fc em.up:before{content:"↑ "}.fc em.down:before{content:"↓ "}
.scale{padding:0 6px}.scale i{position:relative;height:20px}.scale small{position:absolute;transform:translateX(-50%);font-size:13px;color:var(--muted);font-style:normal}
.key{display:flex;flex-wrap:wrap;gap:18px;font-size:14px;color:var(--muted);margin:12px 0 10px}.key span{display:flex;align-items:center;gap:7px}.key b{width:12px;height:12px;border-radius:50%;background:var(--focus)}.key u{width:24px;height:8px;border-radius:4px;background:#e3b3c6}.key s{width:3px;height:16px;background:#403251}
#predict .panel h2{margin:0 0 8px}#pText{color:var(--ink)}#predict .part .panel .muted{margin-top:16px}
@media(max-width:1000px){.grid.wide-left{grid-template-columns:minmax(0,1fr)}}
@media(max-width:580px){.fc,.scale{grid-template-columns:minmax(0,1fr) 50px;gap:2px 10px}.fc{padding:9px 6px}.fc span{grid-area:1/1}.fc strong{grid-area:1/2}.fc i{grid-area:2/1}.fc em{grid-area:3/1/4/3;font-size:13px}.scale span{display:none}#pName{scroll-margin-top:20px}#predict td,#predict th{font-size:12px!important;padding:9px 2px 9px 0!important}}

body{color-scheme:light}
.lede{background:white;box-shadow:0 0 0 100vmax white;clip-path:inset(0 -100vmax);display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.05fr);gap:44px;align-items:center;padding:26px 0 40px}
.lede h1{font-size:clamp(34px,4.3vw,54px);line-height:1.06;margin:0 0 18px;max-width:none}.lede .lead{font-size:18px}.lede figure{margin:0}.lede figcaption{font-size:13px;color:var(--muted)}
.jump{display:flex;flex-wrap:wrap;gap:8px;margin-top:22px}.jump a{font-size:14px;padding:9px 13px;border:1px solid #d8d4db;border-radius:7px}.jump a:hover{border-color:var(--focus)}
.part{padding-top:46px;scroll-margin-top:12px}.part>h2{font-size:clamp(25px,2.6vw,32px);line-height:1.15;margin-bottom:14px}.intro{max-width:760px;margin-bottom:20px}.part .panel h3{font-size:19px;margin-bottom:12px}.part .panel p+p{margin-top:12px}.part .panel .muted{margin-top:14px}.part .panel p b{color:var(--ink)}
.part a,.lede .lead a{color:var(--focus)}.wide{margin-top:14px;font-size:14px}
.screen a{color:var(--focus)}.screen{font-size:15px;padding-top:22px;max-width:820px}#annual .scroll td:first-child,#predict .scroll td:first-child{white-space:normal}#predict .panel th{text-transform:none;letter-spacing:0;font-size:13px}
.figures{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:22px;margin:4px 0 26px}.figures>div{border-top:2px solid var(--ink);padding-top:14px}.figures strong{font-size:clamp(30px,3.6vw,44px);font-weight:600;letter-spacing:-.04em;line-height:1.1}.figures p{font-size:15px;margin-top:6px}
.bars>div{display:grid;grid-template-columns:104px minmax(0,1fr) 44px;gap:10px;align-items:center;margin:13px 0;font-size:15px}.bars i{display:block;height:20px}.bars i b{display:block;height:20px;border-radius:0 4px 4px 0}.bars strong{text-align:right;font-weight:600}
.opps{background:white;border:1px solid var(--border);border-radius:13px;padding:4px 28px}.opps article{display:grid;grid-template-columns:minmax(0,.8fr) minmax(0,1.3fr) minmax(0,1fr);gap:26px;padding:22px 0;border-bottom:1px solid var(--border)}.opps article:last-child{border:0}.opps h3{font-size:19px;line-height:1.25;margin-bottom:9px}.opps p{font-size:15px}.opps b{color:var(--ink)}
.tag{display:inline-block;font-size:13px;font-weight:600;border-radius:5px;padding:3px 9px;background:#eeeaf2;color:#403251}.tag.strong{background:var(--ink);color:white}.tag.early{background:white;border:1px solid #b8b0c0}
.skills td,.skills th{white-space:normal;text-align:left;vertical-align:top;padding:14px 18px 14px 0;font-size:15px;color:var(--muted)}.skills td b{color:var(--ink);display:block}.skills small{font-size:13px}.skills td:first-child{width:32%}
#annual .panel th,.skills th{text-transform:none;letter-spacing:0;font-size:13px}
@media(max-width:860px){.lede{grid-template-columns:minmax(0,1fr);gap:22px}.opps article{grid-template-columns:minmax(0,1fr);gap:9px}.opps{padding:2px 18px}}
@media(max-width:580px){.figures{grid-template-columns:minmax(0,1fr);gap:16px}.part{padding-top:34px}.lede h1{font-size:33px;max-width:none}#annual .scroll td,#annual .scroll th{font-size:12px;padding:9px 2px 9px 0}#annual .scroll td:first-child{padding-right:6px}.bars>div{grid-template-columns:92px minmax(0,1fr) 42px}.skills thead{display:none}.skills tr{display:block;padding:12px 0;border-bottom:1px solid var(--border)}.skills td,.skills td:first-child{display:block;width:auto;border:0;padding:4px 0!important}#annual .skills td{font-size:15px}nav{gap:18px!important}}
'''



def swap(html, old, new):
    assert html.count(old) == 1, f"Expected one match, found {html.count(old)}: {old[:70]}"
    return html.replace(old, new)


def build():
    html, records, extension = load_inputs()
    a = json.loads((ROOT / "data" / "processed" / "outlook_analysis.json").read_text(encoding="utf-8"))
    r = json.loads((ROOT / "data" / "processed" / "forecast_2027.json").read_text(encoding="utf-8"))
    html = swap(html, "<title>AI Ready School | AI in Education Outlook 2027</title>",
                '<title>AI in Education Predictions 2027</title>\n'
                '<meta name="description" content="Which AI in education topics will rise or fall in 2027, with ranges, past accuracy and the trends behind them.">\n'
                '<meta property="og:title" content="AI in Education Predictions 2027">\n'
                '<meta property="og:description" content="Which topics will rise or fall next year? Predictions with likely ranges, tested against past years.">\n'
                '<meta property="og:type" content="website">\n'
                '<meta property="og:url" content="https://eshalmin-basit.github.io/mini-ml-analysis/">')
    html = swap(html, "</style></head>", CSS + "</style></head>")
    html = swap(html, '<nav><a href="#outlook" id="tabOutlook">2027 Outlook</a><a href="#lab" id="tabLab">ML Research Lab</a><a href="#usage">Student use</a><a href="#actions">What to try</a></nav>',
                '<nav><a href="#predictions">2027 Predictions</a><a href="#annual">Trends</a><a href="#usage">Student use</a><a href="#actions">What to try</a><a href="#lab">ML Research Lab</a></nav>')
    html = swap(html, '<section id="forecasts">', predictions(r) + section(a).replace('<section id="annual">', '<section id="annual" hidden>') + '<section id="forecasts" hidden>')
    html = swap(html, "<h1>AI in Education Outlook 2027</h1>", "<h1>Earlier 2027 forecasts</h1>")
    html = swap(html, '<div class="toolbar"><h2>Research trends</h2>', '<p class="screen">This was our first model. It used a wider set of titles that included some papers outside education. For current forecasts, see <a href="#predictions">2027 Predictions</a>.</p><div class="toolbar"><h2>Research trends</h2>')
    html = swap(html, '<div class="lab-controls"><label>Test period', '<p class="screen">This lab tests our first model, trained on a wider set of titles. The model behind the current forecasts is tested on the <a href="#predictions">2027 Predictions</a> tab.</p><div class="lab-controls"><label>Test period')
    # The pilot ideas quote the first model's wider sample, so use the current one.
    la = next(t for t in a["topics"] if t["topic"] == "Learning analytics")
    idea = next(x for x in extension["actions"] if "27 of 1,174 screened titles" in x[2])
    idea[2] = idea[2].replace("27 of 1,174 screened titles", f'{la["n2026"]} of {a["totals"]["2026"]:,} paper titles')
    start = html.index("const destinations=")
    end = html.index("function choose(", start)
    html = html[:start] + '''const destinations={predictions:['predict','AI in Education Predictions 2027'],annual:['annual','AI in Education Trends'],usage:['evidence','How students use AI'],actions:['pilots','What to try in 2027'],lab:['research','ML Research Lab'],outlook:['forecasts','Earlier 2027 forecasts']};
function route(){
 const h=location.hash.slice(1),key=Object.keys(destinations).includes(h)?h:'predictions',old=key==='lab'||key==='outlook';
 document.title=destinations[key][1];
 for(const [k,[id]] of Object.entries(destinations))$(id).hidden=k!==key;
 for(const l of document.querySelectorAll('header nav a')){const k=l.hash.slice(1);l.setAttribute('aria-current',k===key||(k==='lab'&&old)?'page':'false')}
 $('methodInfo').hidden=$('importBtn').hidden=$('source').hidden=$('source').nextElementSibling.hidden=!old;
 window.scrollTo(0,0)
}
for(const j of document.querySelectorAll('[data-to]'))j.onclick=ev=>{ev.preventDefault();$(j.dataset.to).scrollIntoView()};''' + PREDICT_JS + html[end:]
    html = swap(html, "__EXTENSION__", json.dumps(extension, ensure_ascii=True).replace("<", r"\u003c"))
    html = swap(html, "__DATA__", json.dumps(records, ensure_ascii=True).replace("<", r"\u003c"))
    out = ROOT / "docs" / "index.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(html, encoding="utf-8")
    return out


if __name__ == "__main__":
    p = build()
    print(p.relative_to(ROOT).as_posix(), p.stat().st_size)

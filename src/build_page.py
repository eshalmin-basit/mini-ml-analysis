"""Add the annual outlook to the AI Ready School page and write docs/index.html.

The page template and Model 03 records come from the original notebook. They are saved once
into app/template.html and data/processed/model03_records.json, then reused.
"""
import ast
import csv
import json
from html import escape as e
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = Path.home() / "Downloads" / "aireadyschool.ipynb"
EXPORT = Path.home() / "EduForesight_exports" / "20261230_173532_020765"
TEMPLATE = ROOT / "app" / "template.html"
RECORDS = ROOT / "data" / "processed" / "model03_records.json"
Y = [2023, 2024, 2025, 2026]

PEW25 = "https://www.pewresearch.org/internet/2025/12/09/teens-social-media-and-ai-chatbots-2025/"
PEW26 = "https://www.pewresearch.org/internet/2026/02/24/how-teens-use-and-view-ai/"
RAND_USE = "https://www.rand.org/pubs/research_reports/RRA4180-1.html"
RAND_PD = "https://www.rand.org/pubs/research_reports/RRA956-31.html"
EDWEEK = "https://edweek.org/technology/more-schools-are-providing-ai-training-for-teachers-is-it-any-good/2026/05"
HEPI = "https://www.hepi.ac.uk/reports/student-generative-ai-survey-2026/"
INDIA = "https://techwireasia.com/2025/11/india-ai-curriculum-schools-2026/"
UNESCO = "https://www.uoc.edu/en/blogs/unesco-chair/read-now-unesco-ai-competency-framework-for-teachers"
SIGNALS = "https://openai.com/signals/data-download/"

# Pew topline, question TCHATSPEC, based on all 1,458 US teens. Several answers allowed.
TOOLS = [("ChatGPT", 59), ("Gemini", 23), ("Meta AI", 20), ("Copilot", 14), ("Character.ai", 9), ("Claude", 3)]


def link(url, text):
    return f'<a href="{url}" target="_blank" rel="noopener">{e(text)}</a>'


def load_inputs():
    if not TEMPLATE.exists():
        nb = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
        src = next(s for s in ("".join(c["source"]) for c in nb["cells"]) if s.startswith("template = r'''<!doctype"))
        TEMPLATE.write_text(ast.literal_eval(src.split("=", 1)[1].strip()), encoding="utf-8")
    if not RECORDS.exists():
        names = ["backtest_2024_2026.csv", "error_by_topic.csv", "forecast_2027.csv"]
        RECORDS.write_text(json.dumps({n: list(csv.DictReader((EXPORT / n).open(encoding="utf-8-sig", newline="")))
                                       for n in names}), encoding="utf-8")
    return TEMPLATE.read_text(encoding="utf-8"), json.loads(RECORDS.read_text(encoding="utf-8"))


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
<div class="grid"><article class="panel"><h3>How UK undergraduates use AI</h3><div class="scroll"><table><thead><tr><th>Use</th><th>2024</th><th>2025</th><th>2026</th></tr></thead><tbody>{use_rows}</tbody></table></div><p class="muted">Several answers allowed. Each edition surveyed a different group of students.</p></article>
<article class="panel"><h3>What this means</h3><p>Most of the growth came between 2024 and 2025. Since then the main uses have levelled off, but putting AI text straight into work rose from {h[2025]["direct_inclusion_pct"]}% to {h[2026]["direct_inclusion_pct"]}%.</p><p>Heavy reliance is still unusual. One in ten US teens do all or most of their schoolwork with a chatbot’s help.</p><p>Among everyone who uses ChatGPT worldwide, not only students, writing fell from {sig0["Writing"]:.0f}% to {sig1["Writing"]:.0f}% of messages between July 2024 and September 2026, while seeking information rose from {sig0["Seeking information"]:.0f}% to {sig1["Seeking information"]:.0f}%. {link(SIGNALS, "OpenAI Signals")}</p></article></div></div>

<div class="part" id="s-tools"><h2>AI tools: ChatGPT leads by more than two to one</h2>
<div class="grid"><article class="panel"><h3>Chatbots US teens ever use</h3>{bars(TOOLS, 60)}<p class="muted">1,458 teens aged 13–17, 25 September to 9 October 2025. Several answers allowed. {link(PEW25, "Pew Research Center")}</p></article>
<article class="panel"><h3>How to read this</h3><p>This shows which tools teens use, not which they like best. We found no reliable survey that asks students directly for their preferred tool, or one that covers Indian students.</p><p>Researchers are moving away from naming products. ChatGPT appeared in {cg["n2023"]} of {a["totals"]["2023"]} titles in 2023 and {cg["n2026"]} of {a["totals"]["2026"]:,} in 2026. No rival replaced it.</p><p><b>For schools:</b> write policies and training around tasks, not around one product.</p></article></div></div>

<div class="part" id="s-market"><h2>EdTech opportunities: start with teachers</h2>
<p class="intro">Each opportunity is ranked by our judgement of how well surveys show the need and whether research is moving the same way. This is not a market size or revenue forecast.</p>
<div class="opps">{opp}</div></div>

<div class="part" id="s-skills"><h2>Teacher skills: five to build in 2027</h2>
<p class="intro">Our recommendations, matched to the five areas of {link(UNESCO, "UNESCO’s AI competency framework for teachers")}.</p>
<article class="panel"><table class="skills"><thead><tr><th>Skill and UNESCO area</th><th>Why now</th><th>A first step</th></tr></thead><tbody>{skill}</tbody></table></article>
<p class="muted wide">Training access is uneven. In autumn 2024, 67% of low-poverty US districts had trained teachers on AI, against 39% of high-poverty districts. {link(RAND_PD, "RAND")}</p></div>

<details><summary>How we made this outlook, and its limits</summary>
<p><b>Research trends.</b> Titles come from Cornell’s arXiv metadata (CC0), December 2026 snapshot. We started from the {a["broad_total"]:,} titles in our original screen and kept {sum(a["totals"].values()):,} that name an education setting and are not about training AI models. We tightened the screen after reading the 2026 titles, and a few off-topic papers remain. arXiv is strong in computing and weak in classroom research, so it shows where technical research is going and not what schools do. Trends use a Cochran–Armitage test across four years, and single-year jumps a Fisher exact test. Both are corrected for the number of comparisons (Benjamini–Hochberg, 5%). Phrases were chosen because they were common in 2025 or 2026, which favours recent ones.</p>
<p><b>Surveys.</b> They cover the UK and the US and ask different questions, so their percentages should not be compared with each other. The India curriculum details come from a November 2025 news report on the government’s plan.</p>
<p><b>Forecasts.</b> The Forecasts tab estimates title shares for 2027 from the original, wider screen, so its percentages differ from those on this page. Those models are exploratory, and the ML Research Lab shows how often they were wrong.</p>
<p><b>Judgement.</b> The opportunities and teacher skills are our reading of this evidence. They are not outputs of a model.</p></details>
</section>
'''


CSS = '''
body{color-scheme:light}
.lede{background:white;box-shadow:0 0 0 100vmax white;clip-path:inset(0 -100vmax);display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.05fr);gap:44px;align-items:center;padding:26px 0 40px}
.lede h1{font-size:clamp(34px,4.3vw,54px);line-height:1.06;margin:0 0 18px;max-width:none}.lede .lead{font-size:18px}.lede figure{margin:0}.lede figcaption{font-size:13px;color:var(--muted)}
.jump{display:flex;flex-wrap:wrap;gap:8px;margin-top:22px}.jump a{font-size:14px;padding:9px 13px;border:1px solid #d8d4db;border-radius:7px}.jump a:hover{border-color:var(--focus)}
.part{padding-top:46px;scroll-margin-top:12px}.part>h2{font-size:clamp(25px,2.6vw,32px);line-height:1.15;margin-bottom:14px}.intro{max-width:760px;margin-bottom:20px}.part .panel h3{font-size:19px;margin-bottom:12px}.part .panel p+p{margin-top:12px}.part .panel .muted{margin-top:14px}.part .panel p b{color:var(--ink)}
.part a,.lede .lead a{color:var(--focus)}.wide{margin-top:14px;font-size:14px}
.screen{font-size:15px;padding-top:22px;max-width:820px}#annual .scroll td:first-child{white-space:normal}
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
    html, records = load_inputs()
    a = json.loads((ROOT / "data" / "processed" / "outlook_analysis.json").read_text(encoding="utf-8"))
    html = swap(html, "<title>AI Ready School | AI in Education Outlook 2027</title>",
                '<title>AI in Education Outlook 2027</title>\n'
                '<meta name="description" content="Research trends, student adoption, AI tools, EdTech opportunities and teacher skills for 2027.">\n'
                '<meta property="og:title" content="AI in Education Outlook 2027">\n'
                '<meta property="og:description" content="AI tutoring now leads research on AI in education. See the trends, the evidence and what teachers need next.">\n'
                '<meta property="og:type" content="website">\n'
                '<meta property="og:url" content="https://eshalmin-basit.github.io/mini-ml-analysis/">')
    html = swap(html, "</style></head>", CSS + "</style></head>")
    html = swap(html, '<nav><a href="#outlook" id="tabOutlook">2027 Outlook</a>',
                '<nav><a href="#annual" id="tabAnnual">2027 Outlook</a><a href="#outlook" id="tabOutlook">Forecasts</a>')
    html = swap(html, '<section id="forecasts">', section(a) + '<section id="forecasts" hidden>')
    html = swap(html, "<h1>AI in Education Outlook 2027</h1>", "<h1>Research topic forecasts for 2027</h1>")
    html = swap(html, "<details><summary>Data, model and limitations</summary>", '<details id="modelNotes"><summary>Data, model and limitations</summary>')
    html = swap(html, '<div class="toolbar"><h2>Research trends</h2>', '<p class="screen">These forecasts use our original, wider title screen, which includes some papers outside education. Shares therefore differ from the 2027 Outlook tab.</p><div class="toolbar"><h2>Research trends</h2>')
    start = html.index("function route(){")
    end = html.index("\n", start)
    html = html[:start] + '''function route(){
 const v=location.hash==='#lab'?'lab':location.hash==='#outlook'?'outlook':'annual';
 document.title={annual:'AI in Education Outlook 2027',outlook:'Research topic forecasts for 2027',lab:'ML Research Lab'}[v];
 $('annual').hidden=v!=='annual';$('forecasts').hidden=v!=='outlook';$('research').hidden=v!=='lab';
 $('modelNotes').hidden=$('importBtn').hidden=$('source').hidden=$('source').nextElementSibling.hidden=v==='annual';
 for(const [id,k] of [['tabAnnual','annual'],['tabOutlook','outlook'],['tabLab','lab']])$(id).setAttribute('aria-current',k===v?'page':'false');
 window.scrollTo(0,0)}
for(const j of document.querySelectorAll('[data-to]'))j.onclick=ev=>{ev.preventDefault();$(j.dataset.to).scrollIntoView()};''' + html[end:]
    html = swap(html, "__DATA__", json.dumps(records, ensure_ascii=True).replace("<", r"\u003c"))
    out = ROOT / "docs" / "index.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(html, encoding="utf-8")
    return out


if __name__ == "__main__":
    p = build()
    print(p.relative_to(ROOT).as_posix(), p.stat().st_size)

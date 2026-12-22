"""Draw the figures of the December 2026 Meta report from the registry.

Run from the repository root: ``python founder/reports/steward-marathon-2026-12-22/build_report_figures.py``.
It writes ``docs/meta/2026-12-HOLIDAY-STEWARD-MARATHON/*.frag``, which the report's Markdown includes. The
figures are plain HTML and SVG, so they read without JavaScript; the script at the end only adds tooltips.
"""

from __future__ import annotations

import json
import subprocess
from datetime import date
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / "docs/meta/2026-12-HOLIDAY-STEWARD-MARATHON"
DATA = json.loads((HERE / "figures-data.json").read_text(encoding="utf-8"))
STARS = ("5★", "4★", "3★", "2★", "1★")
EVIDENCE = {"github-stars-own": "GitHub stars", "repo-own": "Its own repository", "arxiv": "Research paper",
            "peer-review": "Peer review", "social-signal": "Public posts"}


def registry(commit: str, path: str) -> dict:
    shown = subprocess.run(["git", "show", f"{commit}:{path}"], cwd=ROOT, check=True, capture_output=True)
    return json.loads(shown.stdout)


class State:
    """The published registry at one commit: named skills, trust rows and capabilities."""

    def __init__(self, commit: str):
        index = registry(commit, "docs/graph/named/index.json")
        self.named = {
            row["id"]: row for rows in index["buckets"].values() for row in rows if row["status"] == "named"
        }
        self.trust = {row["skillId"]: row for row in registry(commit, "docs/graph/ledger/data.json")["rows"]}
        self.capabilities = {row["id"]: row for row in registry(commit, "docs/graph/gaia.json")["skills"]}
        self.contributors = {i.split("/")[0] for i, row in self.named.items() if row["level"] != "1★"}


BEFORE, AFTER = State(DATA["registryBefore"]), State(DATA["registryAfter"])


def tm(skillId: str) -> float:
    return AFTER.trust.get(skillId, {}).get("tm") or 0.0


def level(skillId: str) -> str:
    return AFTER.named[skillId]["level"]


def parents(capability: str) -> list[str]:
    return AFTER.capabilities[capability].get("prerequisites") or []


def depth(capability: str) -> int:
    return 1 + max((depth(p) for p in parents(capability)), default=-1)


NEW = sorted(set(AFTER.named) - set(BEFORE.named), key=lambda i: (-int(level(i)[0]), -tm(i), i))
SHOWN = [i for i in NEW if level(i) != "1★"]
ADDED = sorted(set(AFTER.capabilities) - set(BEFORE.capabilities), key=lambda i: (depth(i), i))
NUMBER = {capability: n for n, capability in enumerate(ADDED, 1)}


def skillLink(skillId: str) -> str:
    maker, name = skillId.split("/")
    return f'<a href="../../named/report.html?id={escape(skillId)}">{escape(maker)}/<wbr>{escape(name)}</a>'


def figure(name: str, title: str, sub: str, body: str, caption: str = "", cls: str = "", hint: str = "") -> None:
    note = f"<figcaption>{caption}</figcaption>\n" if caption else ""
    text = (f'<figure class="mf{" " + cls if cls else ""}" id="fig-{name}" aria-labelledby="fig-{name}-t">\n'
            f'<h3 id="fig-{name}-t">{title}</h3>\n<p class="sub"{f' data-hint=" {hint}"' if hint else ""}>{sub}</p>\n{body}\n{note}</figure>\n')
    (OUT / f"{name}.frag").write_text(text, encoding="utf-8")


def table(head: tuple, rows: list[tuple], extra: str = "") -> str:
    cells = "".join(f'<th scope="col">{escape(str(h))}</th>' for h in head)
    body = "".join("<tr>" + "".join(f"<td>{escape(str(c))}</td>" for c in row) + "</tr>" for row in rows)
    return (f'<details class="tv"><summary>Show as a table</summary><div class="tvs" tabindex="0" role="region" aria-label="Table">'
            f"<table><thead><tr>{cells}</tr></thead><tbody>{body}</tbody></table></div>{extra}</details>")


def treeMap() -> None:
    """Every capability as one dot, on the row of its longest chain of prerequisites."""
    caps, width, gap, base = AFTER.capabilities, 760.0, 66, 400
    layers: dict[int, list[str]] = {}
    for i in sorted(caps):
        layers.setdefault(depth(i), []).append(i)
    users: dict[str, list[str]] = {}
    for i in caps:
        for p in parents(i):
            users.setdefault(p, []).append(i)
    place: dict[str, tuple[float, float]] = {}

    def lay(row: int, order: list[str]) -> None:
        span = width - 30 if row == 0 else min(width - 30, 40 + len(order) * 9.4)
        for n, i in enumerate(order):
            stagger = (n % 4) * 13 if row == 0 else (n % 2) * 12 * (row in (1, 2))
            place[i] = (width / 2 + ((n + 0.5) / len(order) - 0.5) * span, base - row * gap + stagger - 18 * (row > 0))

    for row, items in layers.items():
        lay(row, items)
    for sweep in range(8):
        for row in sorted(layers, reverse=bool(sweep % 2)):
            def pull(i: str) -> float:
                near = [place[j][0] for j in (parents(i) + users.get(i, []))]
                return sum(near) / len(near) if near else place[i][0]
            lay(row, sorted(layers[row], key=lambda i: (pull(i), i)))
    old, hot, dots, fresh = "", "", "", ""
    for i in caps:
        for p in parents(i):
            (x, y), (u, v) = place[i], place[p]
            path = f"M{x:.0f} {y:.0f}C{x:.0f} {(y + v) / 2:.0f} {u:.0f} {(y + v) / 2:.0f} {u:.0f} {v:.0f}"
            if i in NUMBER:
                hot += path
            else:
                old += path
    for i, (x, y) in place.items():
        name = escape(caps[i]["name"])
        if i in NUMBER:
            fresh += f'<g data-t="{NUMBER[i]} · {name} (new)"><circle class="n" cx="{x:.0f}" cy="{y:.0f}" r="10"/><text x="{x:.0f}" y="{y + 4:.0f}">{NUMBER[i]}</text></g>'
        else:
            dots += f'<circle cx="{x:.0f}" cy="{y:.0f}" r="3.4" data-t="{name}"/>'
    top = max(layers)
    peak = min(place[i][1] for i in layers[top])
    ends = sorted(layers[top], key=lambda i: place[i][0])
    assert len(ends) == 2, "the crown labels stand left and right of two dots"
    for i, side, anchor in ((ends[0], -9, "end"), (ends[1], 9, "start")):
        fresh += f'<text class="t" x="{place[i][0] + side:.0f}" y="{place[i][1] + 4:.0f}" text-anchor="{anchor}">{escape(caps[i]["name"])}</text>'
    tiles = "".join(f'<div class="tile"><b>{len(now)}</b><span>{label}</span><i>+{len(now) - len(then)} this month</i></div>' for now, then, label in (
        (AFTER.capabilities, BEFORE.capabilities, "capabilities"), (AFTER.named, BEFORE.named, "named skills"),
        (AFTER.contributors, BEFORE.contributors, "contributors")))
    body = (f'<svg class="crown" viewBox="0 {peak - 16:.0f} {width:.0f} {base + 58 - peak:.0f}" role="img" aria-label="Map of {len(caps)} capabilities in {top + 1} rows, '
            f'with {len(ADDED)} new ones marked"><path class="e" d="{old}"/><path class="h" d="{hot}"/>{dots}{fresh}</svg>'
            f'<p class="base"><span>Bottom row: {len(layers[0])} basics</span><span>Higher up: built from what is below</span></p><div class="tiles">{tiles}</div>')
    figure("map", "The Gaia Skill Tree, with its four new capabilities",
           "Every dot is a capability: one kind of work an AI agent can do. Lines run down to what it builds on. Blue is new.", body, cls="hero",
           hint="Point at or tap a dot for its name.")


def newcomers() -> None:
    def tag(i: str) -> str:
        ref = AFTER.named[i]["genericSkillRef"]
        if ref in NUMBER:
            return f'<i class="tag">opened capability {NUMBER[ref]}</i>'
        return '<i class="tag gold">took the top spot</i>' if AFTER.trust[i]["origin"] else ""

    cells = "".join(
        f'<li><p class="who">{skillLink(i)} <b>{level(i)}</b></p><p>{escape(DATA["does"][i])}</p>{tag(i)}</li>' for i in SHOWN)
    hidden = len(NEW) - len(SHOWN)
    last = next(i for i in NEW if i not in SHOWN)
    cells += f'<li class="hid"><p class="who">Number ten <b>{level(last)}</b></p><p>Its name appears when it reaches 2★.</p>{tag(last)}</li>'
    makers: dict[str, int] = {}
    for i in SHOWN:
        makers[i.split("/")[0]] = makers.get(i.split("/")[0], 0) + 1
    busiest = max(makers, key=lambda m: makers[m])
    assert (makers[busiest], len(NEW), hidden) == (4, 10, 1), "the caption counts these in words"
    figure("newcomers", "Ten new skills, and what they do", "Open one to see its proof and copy its install command.",
           f'<ul class="arrivals">{cells}</ul>', f"{escape(busiest)} brought four of the ten.")


def capabilities() -> None:
    first = {row["genericSkillRef"]: i for i, row in AFTER.named.items() if row["genericSkillRef"] in NUMBER}
    body, rows = '<div class="caps">', []
    for ref in ADDED:
        item, holder = AFTER.capabilities[ref], first[ref]
        hidden = level(holder) == "1★"
        shown = "<span>a 1★ skill, name not public yet</span>" if hidden else f"{skillLink(holder)} <b>{level(holder)}</b>"
        parts = [AFTER.capabilities[p]["name"] for p in parents(ref)]
        body += (f'<div class="cap"><div class="n skill">{shown}</div><div class="v"></div>'
                 f'<div class="n core"><i>{NUMBER[ref]}</i><strong>{escape(item["name"])}</strong><span>{escape(DATA["capabilities"][ref])}</span></div>')
        if parts:
            assert len(parts) == 2, "the fork is drawn for two"
            body += ('<svg class="fork" viewBox="0 0 100 20" preserveAspectRatio="none" aria-hidden="true"><path d="M50 0V10M25 20V10H75V20"/></svg>'
                     '<div class="roots">' + "".join(f'<div class="n root">{escape(p)}</div>' for p in parts) + "</div>")
        else:
            body += '<p class="solo">Stands on its own</p>'
        body += "</div>"
        rows.append((item["name"], " + ".join(parts) or "stands on its own", "not public yet" if hidden else holder, level(holder)))
    body += "</div>" + table(("New capability", "Builds on", "First skill", "Stars"), rows)
    figure("capabilities", "What the four new capabilities are", "Top: the first skill that can do it. Bottom: what the work builds on.", body,
           "When a second skill arrives for the same work, the two compete for its top spot.")


def threshold(value: float, top: float) -> str:
    return f'<b class="th" style="left:{value / top * 100:.2f}%"></b>'


def axis(top: float, marks: tuple) -> str:
    return ('<div class="axis" aria-hidden="true"><div></div><div class="ax">' + "".join(
        f'<span style="left:{v / top * 100:.2f}%">{v}{f"<i>{label}</i>" if label else ""}</span>' for v, label in marks) + "</div></div>")


def origin() -> None:
    top = 140.0
    pairs = [("Captions for videos", "fahniazz/captions", "heygen-com/embedded-captions"),
             ("Websites that play as you scroll", "scrolltide/scrolltide-ai-studio", "oso95/scroll-world")]
    changed = {i for i in set(AFTER.trust) | set(BEFORE.trust)
               if bool(AFTER.trust.get(i, {}).get("origin")) != bool(BEFORE.trust.get(i, {}).get("origin")) and i in BEFORE.trust}
    assert changed == {loser for _, _, loser in pairs}

    def row(skillId: str, holds: bool) -> str:
        value = tm(skillId)
        laurel = f'<span class="laurel" aria-hidden="true"><img src="../../assets/origin-wreath-gold.svg" alt="" width="40" height="40"><b>{skillId[0].upper()}</b></span>'
        note = "<strong>holds Origin now</strong>" if holds else "held it until 19 December"
        return (f'<div class="dr{" win" if holds else ""}"><div class="dl">{laurel if holds else "<span class=laurel></span>"}<div>{skillLink(skillId)} <b>{level(skillId)}</b>'
                f'<span>{note}</span></div></div><div class="dp">{threshold(50, top)}{threshold(100, top)}<u style="width:{value / top * 100:.2f}%"></u>'
                f'<em style="left:{value / top * 100:.2f}%">{value:.2f}</em></div></div>')

    body = "".join(f'<div class="duel"><p class="lead">{title}</p>{row(w, True)}{row(lo, False)}</div>' for title, w, lo in pairs)
    body += axis(top, ((0, ""), (50, "grade B"), (100, "grade A")))
    body += table(("Kind of work", "Skill", "Stars", "Trust Magnitude", "Origin"),
                  [(t, i, level(i), f"{tm(i):.2f}", "now" if i == w else "until 19 December") for t, w, lo in pairs for i in (w, lo)])
    figure("origin", "Two newcomers went straight to the top spot",
           "Origin marks the best-proven skill for one kind of work. It does not say who had the idea first.", body,
           "The bars show Trust Magnitude, the sum of all proof behind a skill. More published stars win; with equal stars the higher Trust Magnitude wins. The build works it out, nobody hands it out.")


def score() -> None:
    picks = ["garrytan/gstack", "fahniazz/captions"]
    top = tm(picks[0])
    kinds = list(EVIDENCE)
    body = '<div class="legend">' + "".join(f'<span><s class="k{n}"></s>{EVIDENCE[k]}</span>' for n, k in enumerate(kinds)) + "</div>"
    rows = []
    for i in picks:
        parts = AFTER.trust[i]["typeBreakdown"]
        assert set(parts) <= set(kinds) and abs(sum(parts.values()) - tm(i)) < 0.02
        segments = "".join(
            f'<span class="k{kinds.index(k)}" style="flex:{v} 0 0" data-t="{EVIDENCE[k]}: {v:.2f}">{f"{v:.0f}" if v > 30 else ""}</span>'
            for k, v in sorted(parts.items(), key=lambda kv: kinds.index(kv[0])))
        body += (f'<div class="sc"><p>{skillLink(i)} <b>{tm(i):.2f}</b></p><div class="seg" role="img" style="width:{tm(i) / top * 100:.2f}%" '
                 f'aria-label="{", ".join(f"{EVIDENCE[k]} {v:.2f}" for k, v in parts.items())}">{segments}</div></div>')
        rows += [(i, EVIDENCE[k], f"{v:.2f}") for k, v in parts.items()]
    figure("score", "What a score is made of", "The leader has five kinds of proof. The new captions skill made it to grade A with two.",
           body + table(("Skill", "Kind of proof", "Points"), rows),
           "In a terminal, <code>gaia trust explain fahniazz/captions</code> shows the same sum. The command crashes today; its repair ships with release 10.1.0.")


def leaders() -> None:
    top, count = 500.0, 10
    order = [sorted(state.trust.values(), key=lambda row: (-row["tm"], row["skillId"]))[:count] for state in (BEFORE, AFTER)]
    assert [row["skillId"] for row in order[0]] == [row["skillId"] for row in order[1]], "the title says the order did not change"
    body, rows, short = "", [], []
    for place, row in enumerate(order[1], 1):
        value, i = row["tm"], row["skillId"]
        if value > 250 and row["grade"] != "S":
            short.append(i)
        cls = ' class="ink open"' if i in short else ' class="ink"'
        body += (f'<div class="dr"><div class="dl"><i>{place}</i><div>{skillLink(i)} <b>{row["currentStars"]}</b><span>{escape(DATA["does"][i])}</span></div></div>'
                 f'<div class="dp">{threshold(100, top)}{threshold(250, top)}<u{cls} style="width:{value / top * 100:.2f}%"></u>'
                 f'<em style="left:{value / top * 100:.2f}%">{value:.2f}<i class="gr">{row["grade"]}</i></em></div></div>')
        rows.append((place, i, row["currentStars"], row["grade"], f"{value:.2f}"))
    assert short == ["panniantong/agent-reach"]
    body += axis(top, ((0, ""), (100, "grade A"), (250, "grade S")))
    figure("leaders", "The overall top ten did not move", "Same skills, same order as at the start of December. The letter is the grade.",
           f'<div class="rank">{body}</div>' + table(("Place", "Skill", "Stars", "Grade", "Trust Magnitude"), rows),
           "The open bar has the points for grade S, but not the independent proof that S also asks for.")


def stars() -> None:
    body = '<div class="legend"><span><s class="new"></s>new in December</span><span><s class="old"></s>already in the tree</span></div>\n<div class="stars">'
    rows = []
    for star in STARS:
        ids = sorted((i for i in AFTER.named if level(i) == star), key=lambda i: (i in NEW, -tm(i), i))
        fresh = sum(i in NEW for i in ids)

        def tip(i: str) -> str:
            if star == "1★":
                return "1★ · its name appears at 2★"
            return f"{i} · {star} · " + (f"Trust Magnitude {tm(i):.2f}" if tm(i) else "not scored")

        dots = "".join(f'<i{" class=new" if i in NEW else ""} data-t="{escape(tip(i))}"></i>' for i in ids)
        gain = f" <em>+{fresh}</em>" if fresh else ""
        body += (f'<div class="sr"><div class="sl"><b>{star}</b><span>{len(ids)}{gain}</span></div>'
                 f'<div class="dots" role="img" aria-label="{len(ids)} skills at {star}, {fresh} of them new">{dots}</div></div>')
        rows.append((star, len(ids), fresh))
    high = sum(level(i) in ("3★", "4★", "5★") for i in NEW)
    assert (high, len(NEW)) == (9, 10), "the title counts these in words"
    body += "</div>" + table(("Stars", "Named skills", "New"), rows, '<p class="more"><a href="../../named/">Browse all named skills</a></p>')
    figure("stars", "Nine of the ten newcomers arrived at 3★ or higher", "Each dot is one named skill.", body,
           "Stars show how much proof stands behind a skill. No skill that was already in the tree gained or lost a star this month.",
           hint="Point at or tap a dot for its name.")


def upkeep() -> None:
    def bars(rows: tuple, whole: float) -> str:
        return "".join(f'<div class="ub"><span>{label}</span><div><u style="width:{value / whole * 100:.2f}%"></u></div><b>{shown}</b></div>'
                       for label, value, shown in rows)

    found, button, week = DATA["findings"], DATA["copyButton"], DATA["weeks"]
    cards = (f'<section><h4>Fewer faults</h4>{bars((("morning", found["before"], found["before"]), ("evening", found["after"], found["after"])), found["before"])}'
             f'<p>Open findings of the daily checks. {found["falseAlarms"]} of those that went away were false alarms.</p></section>'
             f'<section><h4>“Copy page for agents” works</h4>{bars((("before", button["workedBefore"] / button["pagesBefore"], button["workedBefore"]), ("now", button["worksAfter"] / button["pagesAfter"], button["worksAfter"])), 1)}'
             f'<p>Pages where the button works, of {button["pagesAfter"]} that have it. It copies a summary for your own agent. <a href="#site-footer-mount">Try it below</a>.</p></section>')
    months: dict[str, list[int]] = {}
    for w in range(week["first"], week["last"] + 1):
        months.setdefault(date.fromisocalendar(week["year"], w, 1).strftime("%B"), []).append(w)
    cards += '<section class="wide"><h4>A weekly report for every week since July</h4><div class="cal">' + "".join(
        f'<div class="mo"><p>{month}</p><div>' + "".join(
            f'<a{" class=new" if w in week["added"] else ""} href="../../reports/{week["year"]}-{w}/" aria-label="Week {w}{", added on 22 December" if w in week["added"] else ""}">{w}</a>'
            for w in items) + "</div></div>" for month, items in months.items()
    ) + "</div><p>Blue weeks were added on 22 December. Weeks 51 and 52 repeat the list of week 50, because the data behind them had not been refreshed.</p></section>"
    steps = (("Fault found", "done"), ("Repair made", "done"), ("Checked by others", "done"), ("Live", "done"))
    lane = "".join(f'<li><em aria-hidden="true">✓</em><span>{label}</span><span class="vh">, {state}</span></li>' for label, state in steps)
    gates = ("The rules for stars, trust and Origin", "How the site looks", "Releases", "What the Steward itself may do")
    cards += (f'<section class="wide"><h4>Small repairs can now go live without waiting</h4><ol class="lane">{lane}</ol>'
              '<p>“Others” are agents that built no part of the repair. The founder has to allow each run. Among the things that still always wait for a person:</p>'
              '<ul class="gate">' + "".join(f"<li>{g}</li>" for g in gates) + "</ul></section>")
    figure("upkeep", "What the repair day changed", "22 December, morning to evening.", f'<div class="cards">{cards}</div>', cls="small")


STYLE = """<style>
.mf{--m-ink:#111;--m-mute:#5f5f5f;--m-line:#e3e3df;--m-soft:#f6f6f3;--m-new:#1d4ed8;--m-old:#868c98;--m-rule:#a9aeb8;
  margin:2rem -2rem 2.6rem;padding:1.5rem 1.6rem 1.3rem;background:#fff;border:1px solid var(--m-line);border-radius:6px;
  font-family:var(--font-sans);font-size:.92rem;line-height:1.45;color:var(--m-ink);font-variant-numeric:lining-nums;
  print-color-adjust:exact;-webkit-print-color-adjust:exact}
.mf p,.mf li{text-align:left;hyphens:manual;margin:0}
.mf h3{margin:0 0 .2rem;font:700 1.25rem/1.25 var(--font-sans);text-wrap:balance}
.mf h4{margin:0 0 .7rem;font:700 .95rem/1.3 var(--font-sans)}
.mf .sub{color:var(--m-mute);font-size:.9rem;margin:0 0 1.2rem}
.mf .lead{font-weight:700;font-size:.9rem;margin:0 0 .4rem}
.mf figcaption{color:var(--m-mute);font-size:.84rem;margin-top:1.1rem;text-align:left}
.mf code{background:var(--m-soft)}
.mf a{color:inherit;text-decoration:underline;text-decoration-color:var(--m-rule);text-underline-offset:2px}
.mf a:hover{text-decoration-color:currentColor}
.mf a:focus-visible,.mf summary:focus-visible,.mf .tvs:focus-visible{outline:2px solid var(--m-new);outline-offset:2px}
.mf s,.mf u{text-decoration:none}
.mf .vh{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
.mf .legend{display:flex;flex-wrap:wrap;gap:.3rem 1.1rem;font-size:.84rem;color:var(--m-mute);margin:0 0 .9rem}
.mf .legend s{display:inline-block;width:.75rem;height:.75rem;border-radius:3px;margin-right:.35rem;vertical-align:-1px;background:var(--m-old)}
.mf .legend .new{background:var(--m-new);border-radius:50%}.mf .legend .old{border-radius:50%}
.mf .tv{margin-top:1rem;font-size:.84rem}.mf .tv summary{cursor:pointer;color:var(--m-mute);width:max-content}
.mf .tvs{overflow-x:auto}.mf .tv table{margin:.6rem 0 0;font-family:inherit;font-size:.84rem;min-width:100%}
.mf .tv th,.mf .tv td{padding:.35rem .8rem .35rem 0;font-variant-caps:normal;white-space:nowrap}.mf .more{margin-top:.6rem}
.mf.hero{border:0;padding:0;margin-top:1rem}
.mf.hero h3{font-size:1.7rem}.mf.hero .sub{font-size:1rem;max-width:34rem}
.mf .crown{display:block;width:100%;height:auto;margin:.4rem 0 .5rem}
.mf .crown path{fill:none}.mf .crown .e{stroke:#7d8492;stroke-width:.7;opacity:.3}.mf .crown .h{stroke:var(--m-new);stroke-width:2.4}
.mf .crown circle{fill:var(--m-old);stroke:#fff;stroke-width:1}.mf .crown circle:hover{fill:var(--m-ink)}
.mf .crown .n{fill:var(--m-new);stroke-width:2.5}.mf .crown g text{fill:#fff;font:700 11.5px var(--font-sans);text-anchor:middle;pointer-events:none}.mf .crown .t{fill:var(--m-mute);font:500 12px var(--font-sans)}
.mf .base{display:flex;justify-content:space-between;gap:1rem;font-size:.84rem;color:var(--m-mute);border-top:1px solid var(--m-line);padding-top:.5rem}
.mf .tiles{display:grid;grid-template-columns:repeat(3,1fr);gap:1rem;margin-top:1.4rem}
.mf .tile b{display:block;font-size:2.6rem;line-height:1.05;font-weight:700}
.mf .tile span{display:block;font-size:.95rem}.mf .tile i{display:block;font-style:normal;font-size:.88rem;font-weight:700;color:var(--m-new)}
.mf .arrivals{list-style:none;padding:0;margin:0;display:grid;grid-template-columns:1fr 1fr;gap:0 2rem}
.mf .arrivals li{border-top:1px solid var(--m-line);padding:.75rem 0 .85rem}
.mf .arrivals .who{font-weight:600;margin-bottom:.15rem;overflow-wrap:anywhere}.mf .arrivals .who b{white-space:nowrap}.mf .hid{color:var(--m-mute)}
.mf .tag{display:inline-block;margin-top:.4rem;padding:.05rem .55rem;border-radius:999px;font-style:normal;font-size:.74rem;font-weight:600;white-space:nowrap;color:var(--m-new);box-shadow:inset 0 0 0 1px var(--m-new)}
.mf .tag.gold{color:#7a4a00;box-shadow:inset 0 0 0 1px #c8a84b;background:#fdf8ea}
.mf .caps{display:grid;grid-template-columns:1fr 1fr;gap:1.6rem 1.8rem}
.mf .cap{text-align:center;display:flex;flex-direction:column}
.mf .n{border-radius:6px;padding:.5rem .6rem;font-size:.86rem;overflow-wrap:anywhere}
.mf .skill{border:1.5px solid var(--m-rule)}.mf .skill span{color:var(--m-mute)}
.mf .v{width:1.5px;height:16px;background:var(--m-old);margin:0 auto}
.mf .core{background:var(--m-new);color:#fff;position:relative;padding:.65rem .6rem}
.mf .core i{position:absolute;left:-10px;top:-10px;width:1.6rem;height:1.6rem;line-height:1.6rem;border-radius:50%;background:#fff;color:var(--m-new);box-shadow:0 0 0 2px var(--m-new);font-style:normal;font-weight:700;font-size:.82rem}
.mf .core strong{display:block;font-size:1rem}.mf .core span{font-size:.84rem}
.mf .fork{display:block;width:100%;height:22px}.mf .fork path{fill:none;stroke:var(--m-old);stroke-width:1.5;vector-effect:non-scaling-stroke}
.mf .roots{display:grid;grid-template-columns:1fr 1fr;gap:.5rem}.mf .root{background:var(--m-soft);border:1px solid var(--m-line)}
.mf .solo{text-align:center;font-size:.84rem;color:var(--m-mute);margin-top:.6rem}
.mf .duel{margin-bottom:1.4rem}
.mf .dr,.mf .axis{display:grid;grid-template-columns:17.5rem 1fr;gap:.8rem;align-items:center}
.mf .dl{display:flex;gap:.5rem;align-items:center;font-size:.88rem;line-height:1.35}.mf .dl>div{min-width:0}
.mf .dl span span,.mf .dl div>span{display:block;font-size:.82rem;color:var(--m-mute)}.mf .dl strong{color:var(--m-ink)}.mf .dl b{white-space:nowrap}
.mf .laurel{position:relative;flex:none;width:40px;height:40px}.mf .laurel img{position:absolute;inset:0;width:40px;height:40px;display:block}
.mf .laurel b{position:absolute;inset:8px;border-radius:50%;background:var(--m-new);color:#fff;display:grid;place-items:center;font-size:.85rem}
.mf .duel .dr{padding:.25rem 0}
.mf .dp{position:relative;height:2.9rem;border-left:1px solid var(--m-rule)}
.mf .th{position:absolute;top:0;bottom:0;width:0;border-left:1.5px dashed var(--m-rule)}
.mf .dp u{position:absolute;left:0;top:50%;height:18px;margin-top:-9px;border-radius:0 4px 4px 0;background:var(--m-old)}
.mf .win .dp u{background:var(--m-new)}
.mf .dp em{position:absolute;top:50%;transform:translateY(-50%);display:flex;align-items:center;padding:0 .3rem;margin-left:.2rem;font-style:normal;font-weight:700;font-size:.88rem;background:#fff;white-space:nowrap}
.mf .dp u.ink{background:var(--m-ink);height:16px;margin-top:-8px}.mf .dp u.open{background:#fff;box-shadow:inset 0 0 0 2px var(--m-ink)}
.mf .gr{margin-left:.45rem;width:1.35rem;height:1.35rem;display:grid;place-items:center;border:1.5px solid var(--m-ink);border-radius:4px;font-style:normal;font-size:.78rem}
.mf .rank .dr,.mf .rank .axis{grid-template-columns:19rem 1fr}.mf .rank .dl{align-items:baseline}.mf .rank .dl>i{flex:none;width:1.3rem;font-style:normal;color:var(--m-mute)}
.mf .ax{position:relative;height:1.3rem;font-size:.8rem;color:var(--m-mute)}
.mf .ax span{position:absolute;transform:translateX(-50%);white-space:nowrap}.mf .ax span:first-child{transform:none}
.mf .ax i{font-style:normal}.mf .ax i:before{content:" · "}
.mf .k0{background:#0d9488!important}.mf .k1{background:#c2410c!important}.mf .k2{background:#6d28d9!important}.mf .k3{background:#db2777!important}.mf .k4{background:#4d7c0f!important}
.mf .sc{margin-bottom:1rem}.mf .sc p{margin-bottom:.35rem}.mf .sc p b{margin-left:.4rem}
.mf .seg{display:flex;gap:2px;height:30px}.mf .seg span{border-radius:4px;color:#fff;font-size:.82rem;font-weight:600;line-height:30px;padding-left:.45rem;min-width:0}
.mf .sr{display:grid;grid-template-columns:4.6rem 1fr;gap:.8rem;padding:.6rem 0;border-top:1px solid var(--m-line)}
.mf .sl b{display:block;font-size:1.05rem;line-height:1.2}.mf .sl span{font-size:.84rem;color:var(--m-mute)}
.mf .sl em{font-style:normal;font-weight:700;color:var(--m-new)}
.mf .dots{display:flex;flex-wrap:wrap;align-content:flex-start;align-items:center;gap:3px;padding-top:.25rem}
.mf .dots i{width:10px;height:10px;border-radius:50%;background:var(--m-old)}
.mf .dots i.new{width:14px;height:14px;margin:-2px 0;background:var(--m-new)}.mf .dots i:hover{outline:2px solid var(--m-ink);outline-offset:1px}
.mf .cards{display:grid;grid-template-columns:1fr 1fr;gap:1rem}
.mf .cards section{background:var(--m-soft);border-radius:6px;padding:1rem 1.1rem}.mf .cards .wide{grid-column:1/-1}
.mf .cards section>p{font-size:.84rem;color:var(--m-mute);margin-top:.7rem}
.mf.small{border:0;padding:0}
.mf .ub{display:grid;grid-template-columns:4rem 1fr 2.6rem;gap:.6rem;align-items:center;font-size:.84rem;margin:.3rem 0}
.mf .ub div{height:14px;background:#e4e6ea;border-radius:3px}.mf .ub u{display:block;height:100%;background:var(--m-ink);border-radius:3px;min-width:3px}
.mf .ub b{font-size:1.15rem;text-align:right}
.mf .cal{display:flex;flex-wrap:wrap;gap:.8rem 1.2rem}
.mf .mo p{font-size:.8rem;color:var(--m-mute);margin-bottom:.3rem}.mf .mo div{display:flex;gap:3px}
.mf .mo a{display:grid;place-items:center;width:2.1rem;height:2.1rem;border-radius:4px;background:#fff;box-shadow:inset 0 0 0 1px var(--m-old);text-decoration:none;font-size:.82rem;font-weight:600}
.mf .mo a.new{background:var(--m-new);box-shadow:none;color:#fff}.mf .mo a:hover{box-shadow:0 0 0 2px var(--m-ink)}
.mf .lane{list-style:none;display:grid;grid-template-columns:repeat(4,1fr);padding:0;margin:.9rem 0 0}
.mf .lane li{position:relative;text-align:center;font-size:.86rem;padding:2.5rem .3rem 0}
.mf .lane li:before{content:"";position:absolute;top:1rem;left:-50%;width:100%;height:2px;background:var(--m-ink)}
.mf .lane li:first-child:before{display:none}
.mf .lane em{position:absolute;z-index:1;top:0;left:50%;margin-left:-1rem;width:2rem;height:2rem;line-height:2rem;border-radius:50%;font-style:normal;font-weight:700;background:var(--m-ink);color:#fff}
.mf .gate{list-style:none;padding:0;margin:.6rem 0 0;display:flex;flex-wrap:wrap;gap:.4rem}
.mf .gate li{background:#fff;border:1px solid var(--m-rule);border-radius:6px;padding:.25rem .65rem;font-size:.84rem}
.mf-tip{position:fixed;z-index:50;pointer-events:none;background:#111;color:#fff;font:500 .82rem/1.35 var(--font-sans);padding:.35rem .6rem;border-radius:4px;max-width:18rem;opacity:0}
@media(max-width:700px){
.mf{margin:2rem -.6rem;padding:1.1rem .9rem 1rem}.mf.hero,.mf.small{padding:0}
.mf.hero h3{font-size:1.4rem}.mf .crown circle{r:4.6}.mf .crown .n{r:15}.mf .crown g text{font-size:18px;transform:translateY(2px)}.mf .crown .t{font-size:20px}
.mf .base{font-size:.8rem}.mf .tiles{gap:.5rem}.mf .tile b{font-size:1.9rem}.mf .tile span{font-size:.84rem}.mf .tile i{font-size:.78rem}
.mf .arrivals,.mf .caps,.mf .cards{grid-template-columns:1fr}
.mf .arrivals a,.mf .more a{display:inline-block;padding:.35rem 0}
.mf .dr,.mf .axis,.mf .rank .dr,.mf .rank .axis{grid-template-columns:1fr;gap:.1rem}.mf .axis>div:first-child{display:none}
.mf .dp,.mf .ax{margin-right:4.6rem}.mf .dp{height:2rem}.mf .rank .dl{padding-top:.5rem}
.mf .ax{height:2.4rem;text-align:center}.mf .ax i{display:block}.mf .ax i:before{content:none}
.mf .sr{grid-template-columns:3.6rem 1fr;gap:.4rem}
.mf .mo a{width:2.6rem;height:2.6rem}.mf .lane li{font-size:.8rem}
}
@media(forced-colors:active){.mf{forced-color-adjust:none}}
@media print{.mf{break-inside:avoid;margin-inline:0}.mf .tv,.mf-tip{display:none}h2{break-after:avoid}}
</style>
"""

SCRIPT = """<script>
(function(){
  var tip=document.createElement('div');tip.className='mf-tip';tip.setAttribute('aria-hidden','true');document.body.appendChild(tip);
  function hide(){tip.style.opacity='0';}
  function show(mark,x,y){
    tip.textContent=mark.getAttribute('data-t');tip.style.opacity='1';
    var w=tip.offsetWidth,h=tip.offsetHeight;
    tip.style.left=Math.max(8,Math.min(window.innerWidth-w-8,x-w/2))+'px';
    tip.style.top=(y-h-16<8?y+20:y-h-16)+'px';
  }
  function nearest(fig,x,y){
    var best=null,far=20;
    fig.querySelectorAll('[data-t]').forEach(function(m){
      var r=m.getBoundingClientRect(),d=Math.hypot(r.left+r.width/2-x,r.top+r.height/2-y);
      if(d<far){far=d;best=m;}
    });
    return best;
  }
  document.querySelectorAll('.mf').forEach(function(fig){
    if(!fig.querySelector('[data-t]'))return;
    var sub=fig.querySelector('[data-hint]');
    if(sub)sub.append(sub.getAttribute('data-hint'));
    fig.addEventListener('pointermove',function(e){
      if(e.pointerType==='touch')return;
      var mark=e.target.closest('[data-t]');
      if(mark)show(mark,e.clientX,e.clientY);else hide();
    });
    fig.addEventListener('pointerdown',function(e){
      var mark=e.target.closest('[data-t]')||nearest(fig,e.clientX,e.clientY);
      if(mark)show(mark,e.clientX,e.clientY);else hide();
    });
    fig.addEventListener('pointerleave',function(e){if(e.pointerType!=='touch')hide();});
  });
  window.addEventListener('scroll',hide,{passive:true});
  document.addEventListener('keydown',function(e){if(e.key==='Escape')hide();});
})();
</script>
"""


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "style.frag").write_text(STYLE, encoding="utf-8")
    (OUT / "script.frag").write_text(SCRIPT, encoding="utf-8")
    for draw in (treeMap, newcomers, capabilities, origin, score, leaders, stars, upkeep):
        draw()
    print(f"wrote {len(list(OUT.glob('*.frag')))} fragments to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

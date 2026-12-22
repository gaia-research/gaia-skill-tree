"""Draw the figures of the December 2026 Meta report from the registry and the measured scan numbers.

Run from the repository root: ``python founder/reports/steward-marathon-2026-12-22/build_report_figures.py``.
It writes ``docs/meta/2026-12-HOLIDAY-STEWARD-MARATHON/*.frag``, which the report's Markdown includes. The
figures are plain HTML, so they read without JavaScript; the script at the end only adds tooltips.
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
WREATH = '<img class="wreath" src="../../assets/origin-wreath-gold.svg" alt="" width="30" height="30">'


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
        shown = [skillId for skillId, row in self.named.items() if row["level"] != "1★"]
        self.contributors = {skillId.split("/")[0] for skillId in shown}


BEFORE, AFTER = State(DATA["registryBefore"]), State(DATA["registryAfter"])
NEW = sorted(set(AFTER.named) - set(BEFORE.named), key=lambda i: (AFTER.named[i]["level"], i), reverse=True)


def tm(skillId: str) -> float:
    return AFTER.trust.get(skillId, {}).get("tm") or 0.0


def number(value: float) -> str:
    return f"{value:.2f}".rstrip("0").rstrip(".")


def skillLink(skillId: str) -> str:
    return f'<a href="../../named/report.html?id={escape(skillId)}">{escape(skillId)}</a>'


def figure(name: str, title: str, sub: str, body: str, caption: str) -> None:
    text = (f'<figure class="mf" id="fig-{name}">\n<h4>{title}</h4>\n<p class="sub">{sub}</p>\n{body}\n'
            f"<figcaption>{caption}</figcaption>\n</figure>\n")
    (OUT / f"{name}.frag").write_text(text, encoding="utf-8")


def table(summary: str, head: tuple, rows: list[tuple]) -> str:
    cells = "".join(f"<th>{escape(str(h))}</th>" for h in head)
    body = "".join("<tr>" + "".join(f"<td>{escape(str(c))}</td>" for c in row) + "</tr>" for row in rows)
    return (f'<details class="tv"><summary>{summary}</summary><div class="tvs"><table><thead><tr>{cells}</tr></thead>'
            f"<tbody>{body}</tbody></table></div></details>")


def tree() -> None:
    tiles = [(len(AFTER.named), len(BEFORE.named), "named skills"),
             (len(AFTER.capabilities), len(BEFORE.capabilities), "capabilities"),
             (len(AFTER.contributors), len(BEFORE.contributors), "contributors")]
    body = '<div class="tiles">' + "".join(
        f'<div class="tile"><b>{now}</b><i>+{now - then} since 2 December</i><span>{label}</span></div>'
        for now, then, label in tiles) + "</div>\n"
    body += ('<div class="legend"><span><s class="new"></s>new in December</span>'
             '<span><s class="old"></s>already in the tree</span></div>\n<div class="stars">')
    rows = []
    for star in STARS:
        ids = [i for i, row in AFTER.named.items() if row["level"] == star]
        fresh = [i for i in ids if i in NEW]
        ordered = sorted((i for i in ids if i not in NEW), key=lambda i: (-tm(i), i)) + sorted(fresh, key=lambda i: -tm(i))
        dots = "".join(
            f'<i{" class=new" if i in NEW else ""} data-t="'
            + escape(f"{i} · {star} · Trust Magnitude {number(tm(i))}" if star != "1★" else "1★ · its name appears at 2★")
            + '"></i>' for i in ordered)
        rows.append((star, len(ids), f"+{len(fresh)}" if fresh else "0"))
        gain = f' <em>+{len(fresh)}</em>' if fresh else ""
        names = f'<p class="top">{" · ".join(skillLink(i) for i in ordered)}</p>' if star == "5★" else ""
        body += (f'<div class="sr"><div class="sl"><b>{star}</b><span>{len(ids)}{gain}</span></div>'
                 f'<div><div class="dots" role="img" aria-label="{len(ids)} skills at {star}, {len(fresh)} of them new">{dots}</div>{names}</div></div>')
    body += "</div>\n"
    named = [i for i in NEW if AFTER.named[i]["level"] != "1★"]
    hidden = len(NEW) - len(named)
    chips = "".join(f'<li>{skillLink(i)}<b>{AFTER.named[i]["level"]}</b></li>' for i in named)
    body += f'<p class="lead">The newcomers</p><ul class="chips">{chips}<li class="hid">{hidden} more at 1★, name still hidden</li></ul>'
    body += table("Show as a table", ("Stars", "Named skills", "New"), rows)
    figure("tree", "Every named skill, one dot each", "Point at a dot to see which skill it is.", body,
           "Stars show how much proof stands behind a skill. Nobody already in the tree gained or lost a star in this period. "
           "A skill gets its public name at 2★.")


def threshold(value: float, top: float) -> str:
    return f'<b class="th" style="left:{value / top * 100:.2f}%"></b>'


def leaders() -> None:
    top, count = 450.0, 10
    order = [sorted(state.trust.values(), key=lambda row: (-row["tm"], row["skillId"]))[:count] for state in (BEFORE, AFTER)]
    assert [row["skillId"] for row in order[0]] == [row["skillId"] for row in order[1]], "the caption says the order did not change"
    body, rows = "", []
    for place, row in enumerate(order[1], 1):
        value = row["tm"]
        body += (f'<div class="dr"><div class="dl"><i>{place}</i>{skillLink(row["skillId"])} <b>{row["currentStars"]}</b></div>'
                 f'<div class="dp slim">{threshold(100, top)}{threshold(250, top)}<u class="ink" style="width:{value / top * 100:.2f}%"></u>'
                 f'<em style="left:{value / top * 100:.2f}%">{number(value)}</em></div></div>')
        rows.append((place, row["skillId"], row["currentStars"], row["grade"], number(value)))
    body += ('<div class="axis"><div></div><div class="ax">' + "".join(
        f'<span style="left:{v / top * 100:.2f}%">{label}</span>' for v, label in ((0, "0"), (100, "100 · grade A"), (250, "250 · grade S")))
        + "</div></div>")
    third = order[1][3]
    assert third["tm"] > 250 and third["grade"] == "A"
    figure("leaders", "The ten with the most trust", "Trust Magnitude adds up all the proof behind a skill.",
           f'<div class="rank">{body}</div>' + table("Show as a table", ("Place", "Skill", "Stars", "Grade", "Trust Magnitude"), rows),
           f"The same ten in the same order as on 2 December. Grade S also needs independent proof, such as a verified benchmark. That is why "
           f"<b>{escape(third['skillId'])}</b> is past the line and still grade A.")


def duel(title: str, winner: str, loser: str, top: float) -> str:
    def row(skillId: str, holds: bool) -> str:
        value = tm(skillId)
        mark = f"{WREATH}<strong>holds Origin</strong>" if holds else "held Origin until 19 December"
        return (f'<div class="dr{" win" if holds else ""}"><div class="dl">{skillLink(skillId)} <b>{AFTER.named[skillId]["level"]}</b>'
                f'<span>{mark}</span></div><div class="dp">{threshold(50, top)}{threshold(100, top)}<u style="width:{value / top * 100:.2f}%"></u>'
                f'<em style="left:{value / top * 100:.2f}%">{number(value)}</em></div></div>')

    assert AFTER.trust[winner]["origin"] and not AFTER.trust[loser]["origin"] and BEFORE.trust[loser]["origin"]
    return f'<div class="duel"><p class="lead">{title}</p>{row(winner, True)}{row(loser, False)}</div>'


def origin() -> None:
    top = 140.0
    pairs = [("Video captions", "fahniazz/captions", "heygen-com/embedded-captions"),
             ("Scroll-driven worlds", "scrolltide/scrolltide-ai-studio", "oso95/scroll-world")]
    body = "".join(duel(*pair, top) for pair in pairs)
    body += ('<div class="axis"><div></div><div class="ax">'
             + "".join(f'<span style="left:{v / top * 100:.2f}%">{t}</span>' for v, t in ((0, "0"), (50, "50 · grade B"), (100, "100 · grade A")))
             + "</div></div>")
    body += table("Show as a table", ("Capability", "Skill", "Stars", "Trust Magnitude", "Origin"),
                  [(name, i, AFTER.named[i]["level"], number(tm(i)), "holds it" if n == 0 else "until 19 December")
                   for name, w, lo in pairs for n, i in enumerate((w, lo))])
    figure("origin", "Two newcomers took Origin", "Trust Magnitude of the old and the new holder. The dashed lines are the borders of grade B and grade A.",
           body, "Origin goes to the skill with the most published stars. If stars are equal, the higher Trust Magnitude decides. "
           "The build works it out; nobody hands it out.")


def capabilities() -> None:
    fresh = sorted(set(AFTER.capabilities) - set(BEFORE.capabilities),
                   key=lambda i: (len(AFTER.capabilities[i].get("prerequisites") or []), i))
    holders = {row["genericSkillRef"]: i for i, row in AFTER.named.items() if row["genericSkillRef"] in fresh}
    plain = {
        "creative-divergence": "Getting past the first, safest idea",
        "layered-sprite-construction": "Pixel art you can turn around in 3D",
        "mutation-based-test-adequacy": "Proof that tests would catch a mistake",
        "verified-adaptive-explanation": "Explanations fitted to one reader, and checked",
    }
    body, rows = '<div class="caps">', []
    for ref in fresh:
        item, holder = AFTER.capabilities[ref], holders[ref]
        level = AFTER.named[holder]["level"]
        shown = skillLink(holder) if level != "1★" else "<span>name still hidden</span>"
        parts = [AFTER.capabilities[p]["name"] for p in item.get("prerequisites") or []]
        body += (f'<div class="cap"><div class="n skill">{shown} <b>{level}</b></div><div class="v"></div>'
                 f'<div class="n core"><strong>{escape(item["name"])}</strong><span>{plain[ref]}</span></div>')
        if parts:
            body += ('<svg class="fork" viewBox="0 0 100 20" preserveAspectRatio="none" aria-hidden="true">'
                     '<path d="M50 0V10M25 20V10H75V20"/></svg><div class="roots">'
                     + "".join(f'<div class="n root">{escape(p)}</div>' for p in parts) + "</div>")
        else:
            body += '<p class="solo">A basic capability: it builds on nothing else</p>'
        body += "</div>"
        rows.append((item["name"], ", ".join(parts) or "nothing (basic)", holder if level != "1★" else "hidden until 2★", level))
    body += "</div>" + table("Show as a table", ("New capability", "Builds on", "First skill", "Stars"), rows)
    figure("capabilities", "Four new kinds of work",
           "Top: the first skill that can do it. Middle: the new capability. Bottom: what it is built from.", body,
           "A capability is a kind of work. A named skill is one person's way of doing it. When a second skill for the same work arrives, the two compete for Origin.")


def flow() -> None:
    def lane(title: str, note: str, steps: list[tuple[str, str, str]], cls: str) -> str:
        cells = "".join(f'<li class="{state}"><em aria-hidden="true">{mark}</em><span>{label}</span></li>' for state, mark, label in steps)
        return f'<div class="lane {cls}"><p class="lead">{title}</p><ol>{cells}</ol><p class="ln">{note}</p></div>'

    pulls = DATA["openPullRequests"]
    body = lane("Before", f"{pulls['morning']} pull requests were waiting that morning.",
                [("ok", "✓", "Problem found"), ("ok", "✓", "Repair made"), ("wait", "…", "Waits for a person"), ("off", "", "Live")], "then")
    body += lane("Now", f"{pulls['evening']} were waiting that evening.",
                 [("ok", "✓", "Problem found"), ("ok", "✓", "Repair made"), ("ok", "✓", "Checked by others"), ("ok", "✓", "Live")], "now")
    gates = ("The rules for stars, trust and Origin", "How the site looks", "Releases", "What the Steward itself may do")
    body += ('<div class="gate"><p class="lead">Always waits for a person</p><ul>'
             + "".join(f"<li>{g}</li>" for g in gates) + "</ul></div>")
    figure("flow", "The path of a repair", "Gaia Steward is the process that looks after the tree.", body,
           "“Checked by others” means agents that built no part of the repair. If a page changes, one of them also compares pictures of it before and after. "
           "Each run needs the founder's permission.")


def areas() -> None:
    rows = sorted(DATA["areas"], key=lambda r: (-(r[1] - r[2]), -r[1]))
    before, after, top = sum(r[1] for r in rows), sum(r[2] for r in rows), 60
    assert (before, after) == (259, 141)
    body = (f'<div class="tiles two"><div class="tile"><b>{before}</b><span>open findings in the morning</span></div>'
            f'<div class="tile"><b>{after}</b><span>open findings in the evening</span></div></div>'
            '<div class="legend"><span><s class="old dot"></s>morning</span><span><s class="ink dot"></s>evening</span></div><div class="dumb">')
    for label, then, now, note in rows:
        low, high = sorted((then, now))
        flag = f"<sup>{note}</sup>" if note else ""
        body += (f'<div class="ar"><div class="al">{label}{flag}</div><div class="ap" data-t="{escape(label)}: {then} in the morning, {now} in the evening">'
                 f'<u style="left:{low / top * 100:.2f}%;width:{(high - low) / top * 100:.2f}%"></u>'
                 f'<s class="old" style="left:{then / top * 100:.2f}%"></s><s class="ink" style="left:{now / top * 100:.2f}%"></s></div>'
                 f'<div class="av">{then} → {now}</div></div>')
    body += ('<div class="ar axis"><div></div><div class="ax">' + "".join(f'<span style="left:{v / top * 100:.2f}%">{v}</span>' for v in (0, 20, 40, 60))
             + "</div><div></div></div></div>")
    figure("areas", "What got cleaner in one day", "Each line runs from the morning to the evening of 22 December. Further left is better.", body,
           "<b>a</b> 20 of these were false alarms about frozen skills, which no longer change. The check was corrected; no score moved. "
           "<b>b</b> None is confirmed as a real secret. Each one now gets its own review. "
           "<b>c</b> A false alarm that this day's own work caused. The pages are fine, and the repair comes with this report.")


def button() -> None:
    d = DATA["copyButton"]

    def waffle(title: str, works: int, pages: int) -> str:
        cells = "".join(f'<i{" class=on" if n < works else ""}></i>' for n in range(pages))
        return (f'<div class="wf"><p class="lead">{title}</p><div class="cells" role="img" aria-label="{works} of {pages} pages">{cells}</div>'
                f'<p class="wn"><b>{works}</b> of {pages} pages</p></div>')

    body = ('<div class="legend"><span><s class="ink"></s>the button works</span><span><s class="old"></s>nothing happens, or it fails</span></div>'
            '<div class="wfs">' + waffle("Before", d["workedBefore"], d["pagesBefore"]) + waffle("Now", d["worksAfter"], d["pagesAfter"]) + "</div>")
    figure("button", "“Copy page for agents” works everywhere", "One square is one page of this site.", body,
           "The button at the bottom of each page copies a summary of Gaia that you can paste into your own agent. Try it below.")


def weeks() -> None:
    d, months = DATA["weeks"], {}
    for week in range(d["first"], d["last"] + 1):
        months.setdefault(date.fromisocalendar(d["year"], week, 1).strftime("%B"), []).append(week)
    body = ('<div class="legend"><span><s class="new"></s>published on 22 December</span><span><s class="old"></s>already there</span></div><div class="cal">')
    for month, items in months.items():
        body += f'<div class="mo"><p>{month}</p><div>' + "".join(
            f'<a{" class=new" if w in d["added"] else ""} href="../../reports/{d["year"]}-{w}/" aria-label="Weekly report, week {w}">{w}</a>'
            for w in items) + "</div></div>"
    body += "</div>"
    count = d["last"] - d["first"] + 1
    figure("weeks", f"{count} weekly reports, no gap", "Pick a week to read what moved.", body,
           "Weeks 51 and 52 repeat the list of week 50, because they were made from data that had not been refreshed. They stay as they were made. "
           "New reports refresh their data first.")


def explain() -> None:
    body = ('<div class="terms"><div class="term"><p>gaia-cli 10.0.1</p><pre>$ gaia trust explain fahniazz/captions\n'
            "<b>ImportError: cannot import name\n'load_registry' from 'gaia_cli.registry'</b></pre></div>"
            '<div class="term"><p>Next release</p><pre>$ gaia trust explain fahniazz/captions\n'
            "Trust Magnitude: 104.98 (grade: A)\n\n  github-stars-own    68.98\n  repo-own            36.00</pre></div></div>")
    assert number(tm("fahniazz/captions")) == "104.98"
    figure("explain", "Ask why a skill has its score", "The same command, before and after.", body,
           "Output shortened. The repair is finished and ships with the next release of the command-line tool.")


STYLE = """<style>
.mf{--m-ink:#111;--m-mute:#666;--m-line:#e3e3df;--m-soft:#f6f6f3;--m-new:#1d4ed8;--m-old:#a9aeb8;--m-gold:#b45309;--m-good:#15803d;
  margin:2.2rem -2rem 2.6rem;padding:1.4rem 1.6rem 1.2rem;background:#fff;border:1px solid var(--m-line);border-radius:6px;
  font-family:var(--font-sans);font-size:.9rem;line-height:1.45;color:var(--m-ink);font-variant-numeric:lining-nums}
.mf p,.mf li{text-align:left;hyphens:manual;margin:0}
.mf h4{margin:0 0 .15rem;font-size:1.08rem;font-weight:700}
.mf .sub{color:var(--m-mute);font-size:.85rem;margin:0 0 1.1rem}
.mf .lead{font-weight:700;font-size:.85rem;margin:0 0 .45rem}
.mf figcaption{color:var(--m-mute);font-size:.8rem;border-top:1px solid var(--m-line);margin-top:1.1rem;padding-top:.7rem;text-align:left}
.mf a{color:inherit;text-decoration:underline;text-decoration-color:var(--m-old);text-underline-offset:2px}
.mf a:hover{text-decoration-color:currentColor}
.mf a:focus-visible,.mf summary:focus-visible{outline:2px solid var(--m-new);outline-offset:2px}
.mf s{text-decoration:none}
.mf .legend{display:flex;flex-wrap:wrap;gap:.3rem 1.1rem;font-size:.8rem;color:var(--m-mute);margin:0 0 .9rem}
.mf .legend s{display:inline-block;width:.7rem;height:.7rem;border-radius:2px;margin-right:.35rem;vertical-align:-1px;background:var(--m-old)}
.mf .legend .new{background:var(--m-new)}.mf .legend .ink{background:var(--m-ink)}.mf .legend .dot{border-radius:50%}
.mf .tiles{display:grid;grid-template-columns:repeat(3,1fr);gap:.7rem;margin-bottom:1.3rem}
.mf .tiles.two{grid-template-columns:repeat(2,1fr)}
.mf .tile{background:var(--m-soft);border-radius:6px;padding:.8rem .9rem}
.mf .tile b{display:block;font-size:2rem;line-height:1.1;font-weight:700}
.mf .tile i{display:block;font-style:normal;font-size:.78rem;font-weight:600;margin-top:.15rem}
.mf .tile span{display:block;font-size:.8rem;color:var(--m-mute)}
.mf .sr{display:grid;grid-template-columns:4.6rem 1fr;gap:.8rem;padding:.55rem 0;border-top:1px solid var(--m-line)}
.mf .sl b{display:block;font-size:1.05rem;line-height:1.2}.mf .sl span{font-size:.8rem;color:var(--m-mute)}
.mf .sl em{font-style:normal;font-weight:700;color:var(--m-ink)}
.mf .dots{display:flex;flex-wrap:wrap;align-content:flex-start;gap:3px;padding-top:.25rem}
.mf .dots i{width:10px;height:10px;border-radius:50%;background:var(--m-old)}
.mf .dots i.new{background:var(--m-new)}.mf .dots i:hover{outline:2px solid var(--m-ink);outline-offset:1px}
.mf .stars+.lead{margin-top:1.1rem}
.mf .chips{list-style:none;padding:0;display:flex;flex-wrap:wrap;gap:.4rem;margin:0}
.mf .chips li{border:1px solid var(--m-line);border-radius:999px;padding:.2rem .7rem;font-size:.82rem;margin:0}
.mf .chips b{margin-left:.4rem}.mf .chips .hid{color:var(--m-mute);border-style:dashed}
.mf .tv{margin-top:1rem;font-size:.82rem}.mf .tv summary{cursor:pointer;color:var(--m-mute);width:max-content}
.mf .tvs{overflow-x:auto}.mf .tv table{margin:.6rem 0 0;font-family:inherit;font-size:.82rem;min-width:100%}
.mf .tv th,.mf .tv td{padding:.35rem .6rem .35rem 0;font-variant-caps:normal;white-space:nowrap}
.mf .duel{margin-bottom:1.3rem}
.mf .dr,.mf .axis{display:grid;grid-template-columns:15.5rem 1fr;gap:.8rem;align-items:center}
.mf .dr{padding:.3rem 0}
.mf .dl{font-size:.85rem;overflow-wrap:anywhere}.mf .dl span{display:block;font-size:.78rem;color:var(--m-mute)}
.mf .dl strong{color:var(--m-ink)}.mf .wreath{vertical-align:-9px;margin:0 .35rem 0 -2px;width:30px;height:30px}
.mf .dp{position:relative;height:2.6rem;border-left:1px solid var(--m-line)}
.mf .dp.slim{height:1.9rem}
.mf .th{position:absolute;top:0;bottom:0;width:0;border-left:1.5px dashed var(--m-mute);opacity:.55}
.mf .rank .dr{padding:0}.mf .rank .dl i{display:inline-block;width:1.5rem;font-style:normal;color:var(--m-mute)}
.mf .dp u.ink{background:var(--m-ink);height:13px;margin-top:-6.5px}
.mf .top{font-size:.82rem;margin-top:.3rem}
.mf .dp u{position:absolute;left:0;top:50%;height:16px;margin-top:-8px;border-radius:0 4px 4px 0;background:var(--m-old)}
.mf .win .dp u{background:var(--m-new)}
.mf .dp em{position:absolute;top:50%;transform:translateY(-50%);padding:0 .35rem;margin-left:.2rem;font-style:normal;font-weight:700;font-size:.85rem;background:#fff}
.mf .ax{position:relative;height:1.2rem;font-size:.75rem;color:var(--m-mute)}
.mf .ax span{position:absolute;transform:translateX(-50%);white-space:nowrap}.mf .axis:not(.ar) .ax span:first-child{transform:none}
.mf .caps{display:grid;grid-template-columns:1fr 1fr;gap:1.4rem 1.6rem}
.mf .cap{text-align:center;display:flex;flex-direction:column}
.mf .n{border-radius:6px;padding:.45rem .6rem;font-size:.82rem;overflow-wrap:anywhere}
.mf .skill{border:1.5px solid var(--m-new)}.mf .skill span{color:var(--m-mute)}
.mf .v{width:1.5px;height:16px;background:var(--m-mute);margin:0 auto}
.mf .core{background:var(--m-ink);color:#fff}.mf .core strong{display:block;font-size:.95rem}.mf .core span{color:#d6d6d2;font-size:.8rem}
.mf .fork{display:block;width:100%;height:22px}.mf .fork path{fill:none;stroke:var(--m-mute);stroke-width:1.5;vector-effect:non-scaling-stroke}
.mf .roots{display:grid;grid-template-columns:1fr 1fr;gap:.5rem}.mf .root{background:var(--m-soft);border:1px solid var(--m-line)}
.mf .solo{text-align:center;font-size:.8rem;color:var(--m-mute);margin-top:.6rem}
.mf .lane{padding:.2rem 0 1.2rem}
.mf .lane ol{list-style:none;display:grid;grid-template-columns:repeat(4,1fr);padding:0;margin:0}
.mf .lane li{position:relative;text-align:center;font-size:.82rem;padding:2.5rem .3rem 0;margin:0}
.mf .lane li:before{content:"";position:absolute;top:1rem;left:-50%;width:100%;height:2px;background:var(--m-ink)}
.mf .lane li:first-child:before{display:none}
.mf .lane em{position:absolute;z-index:1;top:0;left:50%;margin-left:-1rem;width:2rem;height:2rem;line-height:2rem;border-radius:50%;font-style:normal;font-weight:700;background:var(--m-ink);color:#fff}
.mf .lane .wait em{background:#fff;color:var(--m-gold);box-shadow:inset 0 0 0 2px var(--m-gold)}
.mf .lane .off em{background:#fff;box-shadow:inset 0 0 0 2px var(--m-old)}.mf .lane .off{color:var(--m-mute)}
.mf .lane .off:before{background:repeating-linear-gradient(90deg,var(--m-old) 0 6px,transparent 6px 11px)}
.mf .now li:last-child em{background:var(--m-good)}
.mf .ln{font-size:.82rem;color:var(--m-mute);margin-top:.7rem}
.mf .then{border-bottom:1px solid var(--m-line);margin-bottom:1.1rem}
.mf .gate{background:var(--m-soft);border-radius:6px;padding:.8rem .9rem}
.mf .gate ul{list-style:none;padding:0;margin:0;display:flex;flex-wrap:wrap;gap:.4rem}
.mf .gate li{background:#fff;border:1px solid var(--m-line);border-radius:6px;padding:.25rem .65rem;font-size:.82rem;margin:0}
.mf .ar{display:grid;grid-template-columns:14rem 1fr 4.4rem;gap:.8rem;align-items:center}
.mf .al{font-size:.84rem}.mf .al sup{font-size:.7em;margin-left:.15rem}.mf .av{font-size:.82rem;text-align:right;font-variant-numeric:tabular-nums lining-nums;white-space:nowrap}
.mf .ap{position:relative;height:1.75rem;background:repeating-linear-gradient(90deg,var(--m-line) 0 1px,transparent 1px 33.333%)}
.mf .ap:hover{background-color:var(--m-soft)}
.mf .ap u{position:absolute;top:50%;height:2px;margin-top:-1px;background:var(--m-old)}
.mf .ap s{position:absolute;top:50%;width:11px;height:11px;margin:-5.5px 0 0 -5.5px;border-radius:50%;background:var(--m-old);box-shadow:0 0 0 2px #fff}
.mf .ap .ink{background:var(--m-ink)}
.mf .wfs{display:grid;grid-template-columns:1fr 1fr;gap:2rem}
.mf .cells{display:grid;grid-template-columns:repeat(14,1fr);gap:3px}
.mf .cells i{aspect-ratio:1;border-radius:2px;background:var(--m-old)}.mf .cells i.on{background:var(--m-ink)}
.mf .wn{margin-top:.6rem;font-size:.85rem;color:var(--m-mute)}.mf .wn b{font-size:1.5rem;color:var(--m-ink)}
.mf .cal{display:flex;flex-wrap:wrap;gap:1rem 1.3rem}
.mf .mo p{font-size:.78rem;color:var(--m-mute);margin-bottom:.35rem}.mf .mo div{display:flex;gap:3px}
.mf .mo a{display:grid;place-items:center;width:2rem;height:2rem;border-radius:4px;background:#e4e6ea;color:var(--m-ink);text-decoration:none;font-size:.8rem;font-weight:600}
.mf .mo a.new{background:var(--m-new);color:#fff}.mf .mo a:hover{box-shadow:0 0 0 2px var(--m-ink)}
#fig-weeks .legend .old{background:#e4e6ea}
.mf .terms{display:grid;grid-template-columns:1fr 1fr;gap:.8rem}
.mf .term p{font-size:.8rem;color:var(--m-mute);margin-bottom:.35rem}
.mf .term pre{margin:0;height:calc(100% - 1.6rem);background:var(--m-ink);color:#f1f1ee;border:0;border-radius:6px;padding:.9rem 1rem;font-family:var(--font-mono);font-size:.68rem;line-height:1.65;white-space:pre-wrap;overflow-wrap:anywhere}
.mf .term pre b{color:#fca5a5;font-weight:500}
.mf-tip{position:fixed;z-index:50;pointer-events:none;background:#111;color:#fff;font:500 .78rem/1.35 var(--font-sans);padding:.35rem .6rem;border-radius:4px;max-width:18rem;opacity:0}
@media(max-width:700px){
.mf{margin:2rem -.6rem;padding:1.1rem .9rem 1rem}
.mf .tiles{gap:.4rem}.mf .tile{padding:.6rem}.mf .tile b{font-size:1.5rem}.mf .tile i{font-size:.72rem}
.mf .sr{grid-template-columns:3.6rem 1fr;gap:.4rem}
.mf .dp{margin-right:3.2rem}.mf .dl{padding-top:.35rem}.mf .axis:not(.ar) .ax{margin-right:3.2rem}
.mf .dr,.mf .axis:not(.ar){grid-template-columns:1fr;gap:.1rem}.mf .axis:not(.ar)>div:first-child{display:none}
.mf .caps,.mf .wfs,.mf .terms{grid-template-columns:1fr}.mf .terms .term pre{height:auto}
.mf .lane li{font-size:.75rem}
.mf .ar{grid-template-columns:1fr 4rem;gap:0 .6rem;padding:.25rem 0}.mf .al{grid-column:1}.mf .av{grid-column:2;grid-row:1}.mf .ap{grid-column:1/3;margin:0 6px}
.mf .ar.axis .ax{grid-column:1/3;margin:0 6px}.mf .ar.axis>div:not(.ax){display:none}
}
@media print{.mf{break-inside:avoid}}
</style>
"""

SCRIPT = """<script>
(function(){
  var tip=document.createElement('div');tip.className='mf-tip';tip.setAttribute('aria-hidden','true');document.body.appendChild(tip);
  function hide(){tip.style.opacity='0';}
  document.querySelectorAll('.mf').forEach(function(fig){
    fig.addEventListener('pointermove',function(e){
      var mark=e.target.closest('[data-t]');
      if(!mark){hide();return;}
      tip.textContent=mark.getAttribute('data-t');tip.style.opacity='1';
      var w=tip.offsetWidth,h=tip.offsetHeight;
      tip.style.left=Math.max(8,Math.min(window.innerWidth-w-8,e.clientX-w/2))+'px';
      tip.style.top=(e.clientY-h-14<8?e.clientY+18:e.clientY-h-14)+'px';
    });
    fig.addEventListener('pointerleave',hide);
  });
  window.addEventListener('scroll',hide,{passive:true});
})();
</script>
"""


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "style.frag").write_text(STYLE, encoding="utf-8")
    (OUT / "script.frag").write_text(SCRIPT, encoding="utf-8")
    for draw in (tree, leaders, origin, capabilities, flow, areas, button, weeks, explain):
        draw()
    print(f"wrote {len(list(OUT.glob('*.frag')))} fragments to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

"""Draw the figures of the 29 December 2026 Meta report from the registry.

Run from the repository root:
``python founder/reports/3d-motion-skills-2026-12-29/build_report_figures.py``.
It writes ``docs/meta/2026-12-3D-MOTION-SKILLS/*.frag``, which the report's Markdown includes. Stars, names and
links between capabilities are read from the registry commits in ``figures-data.json``; it stops if they disagree
with the text. The figures are plain HTML and SVG and need no JavaScript.
"""

from __future__ import annotations

import json
import subprocess
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / "docs/meta/2026-12-3D-MOTION-SKILLS"
DATA = json.loads((HERE / "figures-data.json").read_text(encoding="utf-8"))


def registry(commit: str, path: str) -> dict:
    shown = subprocess.run(["git", "show", f"{commit}:{path}"], cwd=ROOT, check=True, capture_output=True)
    return json.loads(shown.stdout)


def load(commit: str) -> tuple[dict, dict]:
    index = registry(commit, "docs/graph/named/index.json")
    named = {row["id"]: row for rows in index["buckets"].values() for row in rows}
    return named, {row["id"]: row for row in registry(commit, "docs/graph/gaia.json")["skills"]}


NAMED0, CAPS0 = load(DATA["registryBefore"])
NAMED, CAPS = load(DATA["registryAfter"])
NEWCAPS = [i for i in CAPS if i not in CAPS0]
NEWSKILLS = {i for i in NAMED if i not in NAMED0}


def breakable(skillId: str) -> str:
    return escape(skillId).replace("/", "/<wbr>")


def dossier(skillId: str) -> str:
    return f'<a href="../../named/report.html?id={escape(skillId)}">{breakable(skillId)}</a>'


def asks() -> str:
    rows = []
    marks = {"right": "Right skill", "partly": "Partly right", "none": "Nothing"}
    for p in DATA["probe"]:
        if not p["before"]:
            was = "nothing"
        else:
            was = "the same skill" if p["beforeRight"] else f'the wrong skill ({breakable(p["before"])})'
        now = dossier(p["now"]) if p["now"] else "No skill yet"
        if p["ask"].startswith("Animate a math"):
            now = "Missed the skill we have"
        rows.append(f'<li class="{p["verdict"]}"><p class="ask">“{escape(p["ask"])}”</p>'
                    f'<p class="got"><b>{marks[p["verdict"]]}</b> {now}</p><p class="was">Before: {was}</p></li>')
    before = sum(1 for p in DATA["probe"] if p["before"] and p["beforeRight"])
    now = sum(1 for p in DATA["probe"] if p["verdict"] == "right")
    return f"""<figure class="mf hero" id="fig-asks" aria-labelledby="fig-asks-t">
<h3 id="fig-asks-t">Twelve plain requests: {before} found the right skill before, {now} do now</h3>
<p class="sub">We sent the same words to Skill Heaven on 28 and 29 December. It is the plugin that finds a skill for an agent while it works.</p>
<ul class="asks">{"".join(rows)}</ul>
<figcaption>We wrote the requests ourselves, during the research that found the skills. This tests whether a skill is found, not how good its result is.</figcaption>
</figure>
"""


def newcomers() -> str:
    listed = [i for g in DATA["groups"] for i in g["skills"]]
    if set(listed) != NEWSKILLS or len(listed) != len(NEWSKILLS):
        raise SystemExit(f"figures-data.json and the registry disagree: {set(listed) ^ NEWSKILLS}")
    parts = []
    for g in DATA["groups"]:
        items = "".join(f'<li><p class="who">{dossier(i)} <b>{NAMED[i]["level"]}</b></p><p>{escape(text)}</p></li>'
                        for i, text in g["skills"].items())
        parts.append(f'<h4>{escape(g["title"])}</h4><ul class="arrivals">{items}</ul>')
    return f"""<figure class="mf" id="fig-newcomers" aria-labelledby="fig-newcomers-t">
<h3 id="fig-newcomers-t">Twenty new skills, and what they do</h3>
<p class="sub">Open one to see its proof and its source. Stars show how much proof stands behind a skill.</p>
{"".join(parts)}
</figure>
"""


def label(capability: str) -> str:
    """The capability's name. A few older records still carry their id as the name."""
    name = CAPS[capability]["name"]
    return name.replace("-", " ").title() if name == capability else name


def wrap(name: str, width: int = 21) -> list[str]:
    lines = [""]
    for word in name.split():
        if lines[-1] and len(lines[-1]) + 1 + len(word) > width:
            lines.append(word)
        else:
            lines[-1] = f"{lines[-1]} {word}".strip()
    return lines


def graph() -> str:
    fusions = ["video-to-3d", "image-to-procedural-3d", "animated-3d-film", "playable-3d-game", "scroll-driven-web-design",
               "scroll-world", "character-story-video", "anime-music-video", "music-video"]
    roots = ["code-execution", "reference-guided-visual-iteration", "modeling-3d", "timeline-animation",
             "creative-direction", "evaluate-output", "code-generation", "realtime-3d-scenes", "design-generation",
             "scroll-animation", "character-animation", "video-composition", "video-captions", "beat-synchronization"]
    needed = {p for f in fusions for p in CAPS[f]["prerequisites"]} - set(fusions)
    if needed != set(roots) or not set(NEWCAPS) <= set(fusions + roots):
        raise SystemExit(f"The graph figure misses a capability: {needed ^ set(roots)}")
    height, boxW, box, top = 700, 152, 38, 26
    y = {i: top + 24 + n * (height - top - 48) / (len(roots) - 1) for n, i in enumerate(roots)}
    y |= {i: top + 24 + n * (height - top - 48) / (len(fusions) - 1) for n, i in enumerate(fusions)}
    edges, nodes = [], []
    for f in fusions:
        for p in sorted(CAPS[f]["prerequisites"]):
            kind = "h" if p in NEWCAPS else "e"
            if p in fusions:
                edges.append((1, f'<path class="{kind}" d="M{400 - boxW} {y[p]:.0f}C{208} {y[p]:.0f} {208} {y[f]:.0f} {400 - boxW} {y[f]:.0f}"/>'))
            else:
                edges.append((kind == "h", f'<path class="{kind}" d="M{boxW} {y[p]:.0f}C200 {y[p]:.0f} 200 {y[f]:.0f} {400 - boxW} {y[f]:.0f}"/>'))
    for i in roots + fusions:
        x = 0.75 if i in roots else 400 - boxW - 0.75
        lines = wrap(label(i).replace("Video to 3D Scene Reconstruction", "Video to 3D Scene"))
        first = y[i] + 4.3 - (len(lines) - 1) * 6.8
        text = "".join(f'<tspan x="{x + boxW / 2:.0f}" y="{first + n * 13.6:.1f}">{escape(s)}</tspan>' for n, s in enumerate(lines))
        nodes.append(f'<g class="{"new" if i in NEWCAPS else "old"}"><rect x="{x}" y="{y[i] - box / 2:.1f}" width="{boxW}" height="{box}" rx="5"/><text>{text}</text></g>')
    edges.sort(key=lambda e: e[0])
    table = "".join(f'<tr><td>{escape(label(f))}</td><td>{escape(", ".join(label(p) for p in CAPS[f]["prerequisites"]))}</td></tr>' for f in fusions)
    return f"""<figure class="mf" id="fig-graph" aria-labelledby="fig-graph-t">
<h3 id="fig-graph-t">How the new capabilities connect</h3>
<p class="sub">A capability is one kind of work. Each one on the right builds on those it is joined to.</p>
<p class="legend"><span><s class="new"></s>New ({len(NEWCAPS)})</span><span><s class="old"></s>Already in the tree</span></p>
<svg class="net" viewBox="0 0 400 {height}" role="img" aria-label="Links from {len(roots)} foundations to {len(fusions)} capabilities. The table below lists them.">
<text class="t" x="0" y="12">Foundations</text><text class="t end" x="400" y="12">Built from them</text>
{"".join(e for _, e in edges)}{"".join(nodes)}</svg>
<details class="tv"><summary>Show as a table</summary><div class="tvs" tabindex="0" role="region" aria-label="Links between capabilities"><table><thead><tr><th>Capability</th><th>Builds on</th></tr></thead><tbody>{table}</tbody></table></div></details>
</figure>
"""


STYLE = """<style>
.mf .asks{list-style:none;padding:0;margin:0}
.mf .asks li{display:grid;grid-template-columns:1fr 1fr;gap:.1rem 1.6rem;border-top:1px solid var(--m-line);padding:.7rem 0 .75rem}
.mf .ask{grid-row:span 2;font-weight:600}.mf .got{overflow-wrap:anywhere}.mf .was{font-size:.84rem;color:var(--m-mute);overflow-wrap:anywhere}
.mf .got b{display:inline-block;margin-right:.35rem;padding:.02rem .5rem;border-radius:999px;font-size:.78rem;white-space:nowrap;box-shadow:inset 0 0 0 1px var(--m-rule)}
.mf .right .got b{background:var(--m-new);color:#fff;box-shadow:none}.mf .partly .got b{color:var(--m-new);box-shadow:inset 0 0 0 1px var(--m-new)}
#fig-graph .legend .old{background:var(--m-soft);box-shadow:inset 0 0 0 1px var(--m-rule)}
.mf .arrivals+h4{margin-top:1.3rem}
.mf .net{display:block;width:100%;max-width:36rem;height:auto;margin:0 auto}
.mf .net path{fill:none}.mf .net .e{stroke:var(--m-rule);stroke-width:1}.mf .net .h{stroke:var(--m-new);stroke-width:1.5}
.mf .net rect{fill:var(--m-soft);stroke:var(--m-rule)}.mf .net .new rect{fill:var(--m-new);stroke:var(--m-new)}
.mf .net text{font:600 11.5px var(--font-sans);text-anchor:middle;fill:var(--m-ink)}.mf .net .new text{fill:#fff}
.mf .net .t{font-weight:500;fill:var(--m-mute);text-anchor:start}.mf .net .end{text-anchor:end}
#fig-graph.mf .tv td:last-child{white-space:normal;min-width:14rem}
@media(max-width:700px){.mf .asks li{grid-template-columns:1fr}.mf .ask{grid-row:auto}}
</style>
"""

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, body in {"style": STYLE, "asks": asks(), "newcomers": newcomers(), "graph": graph()}.items():
        (OUT / f"{name}.frag").write_text(body, encoding="utf-8")
    print(f"{len(NEWSKILLS)} skills, {len(NEWCAPS)} capabilities; tree {len(NAMED0)}->{len(NAMED)} skills, {len(CAPS0)}->{len(CAPS)} capabilities")

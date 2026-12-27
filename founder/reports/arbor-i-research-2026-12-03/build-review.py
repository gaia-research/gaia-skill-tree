#!/usr/bin/env python3
"""Regenerate review.html from FOUNDER-REVIEW.md, review-manifest.json,
rollup.json and receipts/MANIFEST.tsv. Standard library only, no network.

Usage: python3 build-review.py <report-folder>
"""
import csv
import html
import json
import re
import sys
from pathlib import Path

ROLLUP_REL = Path("research-snapshot/rollup.json")  # copy of gaia-research experiments/arbor-i-campaign/results/rollup.json
STORAGE_KEY = "arbor-i-review-2026-12-03"


def esc(text):
    return html.escape(str(text), quote=True)


# ---------------------------------------------------------------- Markdown

def inline(text):
    """Convert inline Markdown (code, links, bold, italics) to HTML."""
    codes = []

    def stash(m):
        codes.append("<code>" + esc(m.group(1)) + "</code>")
        return "\x00%d\x00" % (len(codes) - 1)

    text = re.sub(r"`([^`]+)`", stash, text)
    text = esc(text)

    def link(m):
        label, url = m.group(1), html.unescape(m.group(2))
        if not re.match(r"^(https?://|mailto:|#|[\w./-]+$)", url):
            return m.group(0)
        return '<a href="%s">%s</a>' % (esc(url), label)

    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?![*\w])", r"<em>\1</em>", text)
    return re.sub(r"\x00(\d+)\x00", lambda m: codes[int(m.group(1))], text)


def split_row(line):
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]
    return [c.strip() for c in line.split("|")]


def is_table_sep(line):
    return bool(re.match(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$", line))


LIST_RE = re.compile(r"^(\s*)([-*]|\d+\.)\s+(.*)$")


def render_markdown(source):
    lines = source.splitlines()
    out = []
    i = 0
    n = len(lines)

    def starts_block(idx):
        s = lines[idx]
        return (
            not s.strip()
            or re.match(r"^#{1,6}\s", s)
            or LIST_RE.match(s)
            or (s.lstrip().startswith("|") and idx + 1 < n and is_table_sep(lines[idx + 1]))
        )

    while i < n:
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        m = re.match(r"^(#{1,6})\s+(.*)$", line)
        if m:
            if len(m.group(1)) == 1:
                i += 1  # the page header already carries the campaign title
                continue
            level = min(len(m.group(1)) + 1, 6)
            title = m.group(2).strip()
            slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
            out.append('<h%d id="%s">%s</h%d>' % (level, esc(slug), inline(title), level))
            i += 1
            continue
        if line.lstrip().startswith("|") and i + 1 < n and is_table_sep(lines[i + 1]):
            head = split_row(line)
            i += 2
            rows = []
            while i < n and lines[i].lstrip().startswith("|"):
                rows.append(split_row(lines[i]))
                i += 1
            out.append(render_table(head, rows))
            continue
        m = LIST_RE.match(line)
        if m:
            ordered = m.group(2)[0].isdigit()
            tag = "ol" if ordered else "ul"
            items = []
            while i < n:
                mm = LIST_RE.match(lines[i])
                if not mm:
                    break
                buf = [mm.group(3)]
                i += 1
                while i < n and lines[i].strip() and not LIST_RE.match(lines[i]) and not starts_block(i):
                    buf.append(lines[i].strip())
                    i += 1
                while i < n and not lines[i].strip() and i + 1 < n and LIST_RE.match(lines[i + 1]):
                    i += 1  # blank line between items of one list
                items.append("<li>%s</li>" % inline(" ".join(buf)))
            out.append("<%s>%s</%s>" % (tag, "".join(items), tag))
            continue
        buf = [line.strip()]
        i += 1
        while i < n and not starts_block(i):
            buf.append(lines[i].strip())
            i += 1
        out.append("<p>%s</p>" % inline(" ".join(buf)))
    return "\n".join(out)


def render_table(head, rows, cls=""):
    width = len(head)
    parts = ['<div class="table-wrap"><table%s>' % (' class="%s"' % cls if cls else "")]
    parts.append("<thead><tr>%s</tr></thead>" % "".join('<th scope="col">%s</th>' % inline(h) for h in head))
    parts.append("<tbody>")
    for r in rows:
        r = (r + [""] * width)[:width]
        parts.append("<tr>%s</tr>" % "".join("<td>%s</td>" % inline(c) for c in r))
    parts.append("</tbody></table></div>")
    return "".join(parts)


def raw_table(head, rows, caption=None):
    """Table whose cells are already HTML-escaped by the caller."""
    parts = ['<div class="table-wrap"><table>']
    if caption:
        parts.append("<caption>%s</caption>" % caption)
    parts.append("<thead><tr>%s</tr></thead><tbody>" % "".join('<th scope="col">%s</th>' % esc(h) for h in head))
    for r in rows:
        parts.append("<tr>%s</tr>" % "".join("<td>%s</td>" % c for c in r))
    parts.append("</tbody></table></div>")
    return "".join(parts)


# ---------------------------------------------------------------- Decisions

def render_decisions(decisions):
    cards = []
    for d in decisions:
        did = d["id"]
        opts = d.get("options") or []
        ruling = d.get("founderRuling")
        if ruling:
            cards.append(
                '<article class="card ruled" id="decision-%(id)s" data-ruled="%(id)s">'
                '<h3><span class="did">%(id)s</span> %(title)s</h3>'
                '<p class="ruling"><strong>Founder ruling, %(date)s: %(outcome)s.</strong> %(summary)s</p>'
                '<p class="muted">Recorded verbatim in %(source)s. Original context: %(context)s</p>'
                '<p class="rec"><strong>Lead\'s recommendation at the time:</strong> %(rec)s</p>'
                '</article>' % {
                    "id": esc(did), "title": esc(d["title"]), "date": esc(ruling["date"]),
                    "outcome": esc(ruling["outcome"]), "summary": esc(ruling["summary"]),
                    "source": esc(ruling["source"]), "context": esc(d["context"]),
                    "rec": esc(d["leadRecommendation"]),
                }
            )
            continue
        if opts:
            radios = []
            for k, label in enumerate(opts):
                rid = "opt-%s-%d" % (did, k)
                radios.append(
                    '<div class="opt"><input type="radio" id="%s" name="choice-%s" value="%s">'
                    '<label for="%s">%s</label></div>' % (rid, esc(did), esc(label), rid, esc(label))
                )
            choice = '<fieldset><legend>Your choice</legend>%s</fieldset>' % "".join(radios)
        else:
            choice = ('<p class="muted">The review states no fixed options for this decision. '
                      'Write your ruling in the note.</p>')
        cards.append(
            '<article class="card" id="decision-%(id)s" data-decision="%(id)s">'
            '<h3><span class="did">%(id)s</span> %(title)s</h3>'
            '<p>%(context)s</p>'
            '<p class="rec"><strong>Lead\'s recommendation:</strong> %(rec)s</p>'
            '%(choice)s'
            '<div class="note"><label for="note-%(id)s">Note (optional)</label>'
            '<textarea id="note-%(id)s" name="note-%(id)s" rows="2"></textarea></div>'
            '<p class="next"><strong>What happens next:</strong> %(next)s</p>'
            '</article>' % {
                "id": esc(did), "title": esc(d["title"]), "context": esc(d["context"]),
                "rec": esc(d["leadRecommendation"]), "choice": choice,
                "next": esc(d["whatHappensNext"]),
            }
        )
    return "\n".join(cards)


# ---------------------------------------------------------------- Results

def fmt_endpoint(d):
    if not d:
        return "none"
    parts = []
    for name, v in d.items():
        mean = v.get("mean")
        mean_txt = "" if mean is None else ", mean %.2f" % mean
        parts.append("%s: %s of %s%s" % (esc(name), esc(v.get("count")), esc(v.get("n")), mean_txt))
    return "<br>".join(parts)


def fmt_activation(a):
    txt = esc(a.get("anySkillActivation", ""))
    per = a.get("activation") or {}
    if per:
        txt += "<br>" + "<br>".join("%s %s" % (esc(k), esc(v)) for k, v in per.items())
    return txt


def render_results(rollup):
    out = []
    totals = rollup.get("totals", {})
    out.append(
        "<p>%s. Trials counted: %s of %s recorded; contaminated and excluded: %s; "
        "with a permission denial: %s; at a turn limit: %s.</p>" % (
            esc(rollup.get("evidenceClass", "")), esc(totals.get("trialsCounted")),
            esc(totals.get("trialsRecorded")), esc(totals.get("contaminated")),
            esc(totals.get("withPermissionDenial")), esc(totals.get("turnLimit")))
    )
    rows = rollup.get("rows", [])
    matrix_rows = [r for r in rows if r.get("arms")]
    out.append("<h3>Experiment cells with a matrix (%d)</h3>" % len(matrix_rows))
    for r in matrix_rows:
        gate = r.get("gate", {})
        caption = "%s, %s, effort %s. Calibration gate: %s. Counted %s of %s recorded%s." % (
            esc(r.get("experiment")), esc(r.get("model")), esc(r.get("effort")),
            esc(gate.get("status")), esc(r.get("trialsCounted")), esc(r.get("trialsRecorded")),
            "; incomplete" if r.get("incomplete") else "")
        body = []
        for arm, a in r["arms"].items():
            body.append([
                esc(arm),
                "%s of %s" % (esc(a.get("counted")), esc(a.get("recorded"))),
                fmt_endpoint(a.get("primaryEndpoints")),
                fmt_endpoint(a.get("jointEndpoint")),
                fmt_activation(a),
            ])
        out.append(raw_table(
            ["Arm", "Counting trials", "Primary endpoint", "Joint endpoint", "Activation"],
            body, caption))
    out.append("<h3>Calibration gates (%d cells)</h3>" % len(rows))
    gate_rows = []
    for r in rows:
        g = r.get("gate", {})
        anchors = g.get("anchors", {})
        status = esc(g.get("status"))
        gate_rows.append([
            esc(r.get("experiment")), esc(r.get("model")), esc(r.get("effort")),
            esc(anchors.get("metric")),
            esc(", ".join(str(v) for v in anchors.get("values", []))),
            '<strong class="%s">%s</strong>' % ("pass" if g.get("status") == "PASS" else "fail", status),
            "yes" if r.get("matrix") else "no",
        ])
    out.append(raw_table(
        ["Experiment", "Model", "Effort", "Gate metric", "Anchor values", "Status", "Matrix ran"],
        gate_rows))
    return "\n".join(out)


def render_receipts(path):
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.reader(fh, delimiter="\t")
        header = next(reader)
        data = [r for r in reader if r]
    idx = {h: k for k, h in enumerate(header)}
    rows = []
    for r in data:
        rows.append([
            "<code>%s</code>" % esc(r[idx["file"]]),
            esc(r[idx["schema"]].replace("gaia.arbor-benchmark-receipt/", "receipt ").replace("gaia.arbor-edge-observation/", "edge obs ")),
            esc(r[idx["target"]]),
            esc(r[idx["claimId"]]),
            "<code>%s</code>" % esc(r[idx["sha256"]][:12]),
        ])
    return ("<p>%d drafted records, listed from <code>arbor-proposal/receipts/MANIFEST.tsv</code>. "
            "Nothing is imported.</p>" % len(data)) + raw_table(
        ["File", "Schema", "Target", "Claim", "SHA-256 (first 12)"], rows)


def render_manifest_parts(man):
    repos = raw_table(
        ["Repository", "Branch", "PR", "Issue"],
        [[esc(r["name"]), "<code>%s</code>" % esc(r.get("branch") or ""),
          esc("#%s" % r["pr"]) if r.get("pr") else "", esc("#%s" % r["issue"]) if r.get("issue") else ""]
         for r in man["repositories"]])
    arts = raw_table(
        ["Artifact", "Repository", "Path"],
        [[esc(a["label"]), esc(a["repository"]), "<code>%s</code>" % esc(a["path"])] for a in man["artifacts"]])
    return repos, arts


# ---------------------------------------------------------------- Page

CSS = """
:root{--ink:#1d2127;--muted:#58606b;--line:#d5d9df;--bg:#f6f7f8;--card:#fff;--accent:#1f4e79;--accent-soft:#e8eff6;--pass:#1d6b3a;--fail:#8a2a2a}
*{box-sizing:border-box}
html{font-size:17px}
body{margin:0;background:var(--bg);color:var(--ink);font-family:Georgia,"Iowan Old Style","Times New Roman",serif;line-height:1.6}
main{max-width:62rem;margin:0 auto;padding:2.5rem 1.5rem 5rem}
header.top{border-bottom:3px solid var(--accent);padding-bottom:1.25rem;margin-bottom:2rem}
h1,h2,h3,h4,label,legend,th,caption,button,.mono-ish{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif}
h1{font-size:1.8rem;line-height:1.25;margin:0 0 .75rem}
h2{font-size:1.4rem;margin:3rem 0 .75rem;padding-top:1rem;border-top:1px solid var(--line)}
h3{font-size:1.1rem;margin:1.75rem 0 .5rem}
h4{font-size:1rem;margin:1.25rem 0 .4rem}
p,li{max-width:46rem}
li{margin:.3rem 0}
a{color:var(--accent)}
a:focus-visible,button:focus-visible,input:focus-visible,textarea:focus-visible{outline:3px solid var(--accent);outline-offset:2px}
code{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:.85em;background:#eceef1;padding:.08em .3em;border-radius:3px;overflow-wrap:anywhere}
.lede{font-size:1.1rem;max-width:46rem;margin:.25rem 0}
.evidence{margin:.75rem 0 0;padding:.6rem .9rem;background:var(--accent-soft);border-left:4px solid var(--accent);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;font-size:.92rem;max-width:46rem}
.table-wrap{overflow-x:auto;margin:1rem 0 1.5rem;background:var(--card);border:1px solid var(--line);border-radius:4px}
table{border-collapse:collapse;width:100%;font-size:.88rem}
caption{text-align:left;font-size:.88rem;font-weight:600;padding:.6rem .8rem;border-bottom:1px solid var(--line);background:#fafbfc}
th,td{padding:.5rem .7rem;text-align:left;vertical-align:top;border-bottom:1px solid var(--line)}
th{background:#eef1f4;font-weight:600;font-size:.82rem;white-space:nowrap}
tbody tr:nth-child(even){background:#fafbfc}
tbody tr:last-child td{border-bottom:0}
.pass{color:var(--pass)}.fail{color:var(--fail)}
.muted{color:var(--muted)}
.card{background:var(--card);border:1px solid var(--line);border-top:4px solid var(--accent);border-radius:4px;padding:1.1rem 1.4rem 1.2rem;margin:1.75rem 0;break-inside:avoid}
.card h3{margin-top:0}
.card.ruled{border-top-color:var(--line)}
.ruling{padding:.5rem .8rem;border-left:4px solid var(--accent);background:var(--accent-soft)}
.did{display:inline-block;min-width:2.2rem;padding:.05rem .5rem;margin-right:.4rem;background:var(--accent);color:#fff;border-radius:3px;font-size:.9rem;text-align:center}
.rec{padding:.5rem .8rem;background:var(--accent-soft);border-radius:3px;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;font-size:.92rem}
fieldset{border:1px solid var(--line);border-radius:3px;margin:1rem 0;padding:.5rem .9rem .7rem}
legend{font-size:.85rem;font-weight:600;padding:0 .4rem}
.opt{display:flex;align-items:flex-start;gap:.55rem;margin:.35rem 0;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;font-size:.95rem}
.opt input{margin-top:.3rem;width:1.05rem;height:1.05rem}
.note label{display:block;font-size:.85rem;font-weight:600;margin-bottom:.25rem}
textarea{width:100%;font:inherit;font-size:.92rem;padding:.5rem;border:1px solid #8a929c;border-radius:3px;background:#fff;color:var(--ink);resize:vertical}
.next{font-size:.9rem;color:var(--muted)}
.actions{margin:1.5rem 0;padding:1rem 1.2rem;background:var(--card);border:1px solid var(--line);border-radius:4px}
button{font-size:.95rem;font-weight:600;padding:.55rem 1rem;border:1px solid var(--accent);background:var(--accent);color:#fff;border-radius:3px;cursor:pointer}
button.secondary{background:#fff;color:var(--accent)}
#copy-status{margin-left:.75rem;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;font-size:.9rem}
#json-out{display:none;margin-top:.75rem;font-family:ui-monospace,Menlo,Consolas,monospace;font-size:.8rem}
.jump{position:sticky;top:0;z-index:2;display:flex;flex-wrap:wrap;gap:.4rem 1.3rem;margin:-1rem 0 1.5rem;padding:.55rem 0;background:var(--bg);border-bottom:1px solid var(--line);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;font-size:.9rem}
.jump a{text-decoration:none;font-weight:600}
.jump a:hover{text-decoration:underline}
footer{margin-top:3rem;padding-top:1rem;border-top:1px solid var(--line);font-size:.85rem;color:var(--muted)}
@media print{
 :root{--bg:#fff}
 body{font-size:11pt}
 main{max-width:none;padding:0}
 .actions button,#json-out,.jump{display:none}
 .card,.table-wrap{break-inside:avoid}
 h2,h3{break-after:avoid}
 a{color:inherit;text-decoration:underline}
 textarea{border:1px solid #888;min-height:3rem}
}
@media (max-width:40rem){html{font-size:16px}main{padding:1.25rem 1rem 3rem}}
"""

JS = """
(function () {
  var KEY = %(key)s;
  var cards = document.querySelectorAll('.card[data-decision]');
  function read() {
    try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) { return {}; }
  }
  function collect() {
    var out = {};
    cards.forEach(function (card) {
      var id = card.getAttribute('data-decision');
      var picked = card.querySelector('input[type=radio]:checked');
      var note = card.querySelector('textarea').value;
      if (picked || note.trim()) { out[id] = { choice: picked ? picked.value : null, note: note }; }
    });
    return out;
  }
  function tally() {
    var n = 0;
    cards.forEach(function (card) { if (card.querySelector('input[type=radio]:checked')) { n += 1; } });
    document.getElementById('decided').textContent = String(n);
  }
  function save() {
    try { localStorage.setItem(KEY, JSON.stringify(collect())); } catch (e) {}
    tally();
  }
  function restore() {
    var saved = read();
    cards.forEach(function (card) {
      var id = card.getAttribute('data-decision');
      var s = saved[id];
      if (!s) { return; }
      if (s.choice) {
        card.querySelectorAll('input[type=radio]').forEach(function (r) { if (r.value === s.choice) { r.checked = true; } });
      }
      card.querySelector('textarea').value = s.note || '';
    });
  }
  restore();
  tally();
  cards.forEach(function (card) {
    card.addEventListener('change', save);
    card.addEventListener('input', save);
  });
  var status = document.getElementById('copy-status');
  var out = document.getElementById('json-out');
  document.getElementById('copy-json').addEventListener('click', function () {
    var payload = JSON.stringify({ recordedAt: new Date().toISOString(), choices: collect() }, null, 2);
    out.value = payload;
    out.style.display = 'block';
    function ok() { status.textContent = 'Copied. Paste it back to the agent.'; }
    function fallback() {
      out.focus(); out.select();
      try { document.execCommand('copy'); ok(); } catch (e) { status.textContent = 'Copy failed: select the text below and copy it by hand.'; }
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(payload).then(ok, fallback);
    } else { fallback(); }
  });
  document.getElementById('clear-choices').addEventListener('click', function () {
    if (!window.confirm('Clear every saved choice and note on this page?')) { return; }
    try { localStorage.removeItem(KEY); } catch (e) {}
    cards.forEach(function (card) {
      card.querySelectorAll('input[type=radio]').forEach(function (r) { r.checked = false; });
      card.querySelector('textarea').value = '';
    });
    out.style.display = 'none';
    status.textContent = 'Cleared.';
    tally();
  });
})();
"""


def build(folder):
    folder = Path(folder).resolve()
    review = (folder / "FOUNDER-REVIEW.md").read_text(encoding="utf-8")
    man = json.loads((folder / "review-manifest.json").read_text(encoding="utf-8"))
    rollup_path = (folder / ROLLUP_REL).resolve()
    rollup = json.loads(rollup_path.read_text(encoding="utf-8"))
    receipts_html = render_receipts(folder / "arbor-proposal" / "receipts" / "MANIFEST.tsv")
    repos_html, arts_html = render_manifest_parts(man)

    page = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s: founder review</title>
<style>%(css)s</style>
</head>
<body>
<main>
<header class="top">
<h1>%(title)s: founder review</h1>
<p class="lede">This review exists because the campaign you authorized has reached its review gate and needs your decisions; nothing in it is merged, admitted or published.</p>
<p class="evidence"><strong>Evidence class:</strong> %(evidence)s</p>
</header>
<nav class="jump" aria-label="Sections of this page">
<a href="#narrative">Review</a>
<a href="#decisions-h">Decisions (<span id="decided">0</span> of %(count)s open chosen; %(ruled)s ruled)</a>
<a href="#results-h">Results</a>
<a href="#receipts-h">Receipts</a>
<a href="#where-h">Repositories and artifacts</a>
</nav>

<section id="narrative" aria-label="Review narrative">
%(narrative)s
</section>

<section id="decisions" aria-labelledby="decisions-h">
<h2 id="decisions-h">Decisions</h2>
<p>Each card approves only what it states. Nothing is pre-selected. Cards the founder has already ruled on show the recorded ruling and take no further choice.</p>
%(cards)s
<div class="actions">
<button type="button" id="copy-json">Copy choices as JSON</button>
<button type="button" id="clear-choices" class="secondary">Clear saved choices</button>
<span id="copy-status" role="status" aria-live="polite"></span>
<p>Choices are saved only in this browser, on this computer. They are not sent anywhere: paste the copied JSON back to the agent, or commit it yourself under <code>founder/reports/</code>, before anything acts on it.</p>
<label for="json-out" class="muted" style="display:block;margin-top:.5rem">Copied JSON (appears after you press the button)</label>
<textarea id="json-out" readonly rows="8"></textarea>
</div>
</section>

<section id="results" aria-labelledby="results-h">
<h2 id="results-h">Results from rollup.json</h2>
%(results)s
</section>

<section id="receipts" aria-labelledby="receipts-h">
<h2 id="receipts-h">Drafted receipts</h2>
%(receipts)s
</section>

<section id="where" aria-labelledby="where-h">
<h2 id="where-h">Repositories and artifacts</h2>
%(repos)s
%(arts)s
</section>

<footer>Generated by <code>build-review.py</code> from <code>%(generated)s</code>. Regenerate with <code>python3 build-review.py .</code> from this folder; do not edit this file by hand.</footer>
</main>
<script>%(js)s</script>
</body>
</html>
""" % {
        "title": esc(man["campaign"]),
        "count": sum(1 for d in man["decisions"] if not d.get("founderRuling")),
        "ruled": sum(1 for d in man["decisions"] if d.get("founderRuling")),
        "css": CSS,
        "evidence": esc(man["evidenceClass"]),
        "narrative": render_markdown(review),
        "cards": render_decisions(man["decisions"]),
        "results": render_results(rollup),
        "receipts": receipts_html,
        "repos": repos_html,
        "arts": arts_html,
        "generated": esc(man["generatedFrom"]),
        "js": JS % {"key": json.dumps(STORAGE_KEY)},
    }
    target = folder / "review.html"
    target.write_text(page, encoding="utf-8")
    return target, len(man["decisions"])


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python3 build-review.py <report-folder>")
    path, count = build(sys.argv[1])
    print("wrote %s (%d decision cards)" % (path, count))

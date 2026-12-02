"""Build meta/founder-decisions-2026-11-30-dispositions.json from local git and the record.

Run from the worktree root. Reads only local files and local git.
"""
import json, re, subprocess, datetime, sys

TIP = sys.argv[1] if len(sys.argv) > 1 else "origin/dev/november-2026-meta"
HAND = "founder/handovers/2026-11-november-closeout"
META = "founder/reports/november-closeout-2026-11/meta"
DOS = META + "/dossiers"
PHONE = HAND + "/FOUNDER_DECISIONS_2026-11-30.md"
CAMP = HAND + "/CAMPAIGN.md"
PACKET = HAND + "/founder-choices-2026-12-01-packet.json"
FOLLOW = HAND + "/founder-choices-2026-12-01-followups.json"
SUPPLAN = HAND + "/founder-choices-2026-12-01-support-plan.json"
SUPCAND = HAND + "/founder-choices-2026-12-02-support-candidates.json"
NOV28 = HAND + "/founder-choices-2026-11-28-1800.json"


def git(*a):
    return subprocess.run(["git", *a], capture_output=True, text=True, check=True).stdout.strip()


tipSha = git("rev-parse", TIP)
tipTime = git("log", "-1", "--format=%cI", tipSha)


def utc(iso):
    return datetime.datetime.fromisoformat(iso).astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def merge(ref, pr):
    sha = git("rev-parse", ref)
    subprocess.run(["git", "merge-base", "--is-ancestor", sha, tipSha], check=True)
    subj = git("log", "-1", "--format=%s", sha)
    if f"#{pr}" not in subj:
        raise SystemExit(f"{ref} subject does not name #{pr}: {subj}")
    return {"pr": pr, "mergeSha": sha, "mergedAtUtc": utc(git("log", "-1", "--format=%cI", sha)), "mergeSubject": subj}


# Merge commits, all checked to be ancestors of the tip and to name the PR.
M = {}
for pr, ref in {
    2524: "ab18be4d4", 2545: "49f07ec08", 2558: "340ec39db", 2570: "bb152547d", 2571: "825118791",
    2575: "5567c85eb", 2576: "60db5e573", 2580: "dfcc9ce74", 2581: "af303bd79", 2569: "1732a1f9b",
    2582: "4aea889c8", 2584: "fda4145f8", 2574: "66deafaee", 2577: "2f85bd935", 2572: "b103fc64a", 2578: "6fcededfb", 2588: "19d01abc4",
    2573: "56d990d9d", 2597: "6361c62c4", 2579: "018cc3835", 2602: "235d0cc8f", 2606: "e7c2edef2",
    2607: "c38395ccd", 2596: "d6fd52af3", 2600: "8a74deec1", 2598: "2d937193f", 2612: "a7cdc61ef",
    2609: "248bdd666", 2603: "b86da4b5f", 2616: "3292421ec", 2614: "002a53c4f", 2619: "8440c2324",
    2610: "e2155efb4", 2620: "00e0a48ca", 2617: "5644b1ad7", 2622: "790118aea", 2615: "0bcfde53f",
    2623: "a61d30f96", 2626: "9fffa47d5", 2630: "4f4bd90d2",
}.items():
    M[pr] = merge(ref, pr)
# #2558 landed on main and entered the integration branch with this merge of main.
M[2558]["enteredIntegrationVia"] = {"mergeSha": git("rev-parse", "d97750c3a"), "subject": git("log", "-1", "--format=%s", "d97750c3a")}


def ex(pr, effect):
    d = dict(M[pr])
    d["effect"] = effect
    return d


# Verbatim phone-doc card text, cut from the recorded file.
phone = open(PHONE, encoding="utf-8").read().splitlines()
cards = {}
cur = None
for line in phone:
    m = re.match(r"^(DEF-\d|HOLD-\d{3}) · ", line)
    if m:
        cur = m.group(1)
        cards[cur] = [line]
        continue
    if cur and (re.match(r"^(Part B|Stored vs|Tolerated|Tier 4|Suite Star|Individual|Champion cluster|PR #2524|Separate founder|Paired|Historical|Steward Wave|Open #1996|Timeline occurrences|Awakened Origin|Done\?)", line) or line.strip() == ""):
        cur = None
        continue
    if cur:
        cards[cur].append(line)
cards = {k: "\n".join(v) for k, v in cards.items()}

packet = json.load(open(PACKET))
follow = json.load(open(FOLLOW))
supplan = json.load(open(SUPPLAN))
supcand = json.load(open(SUPCAND))
nov28 = json.load(open(NOV28))["choices"]
holds = {h["id"]: h for h in json.load(open(META + "/holds.json"))["holds"]}


def phoneRuling(i):
    if i not in cards:
        return None
    return {"source": PHONE, "recordedAt": "2026-11-30 ~03:10 PST (Lead's reading: CAMPAIGN.md, Founder rulings (verbatim), entry 2026-11-30)", "cardVerbatim": cards[i]}


def packetRuling(key, path=PACKET, data=None, recordedAt="2026-12-01 ~15:05 PST (CAMPAIGN.md, Founder ruling 2026-12-01 ~15:05 PST)"):
    data = packet if data is None else data
    return {"source": f"{path}#{key}", "recordedAt": recordedAt, "verbatim": data[key]}


CAMP_REF = lambda sec: f"{CAMP} § {sec}"

items = []


def add(i, target, disposition, rulings, execution=None, gate=None, verification=None, dossiers=None, notes=None):
    rec = {"id": i, "target": target, "disposition": disposition, "founderRulings": [r for r in rulings if r]}
    if execution:
        rec["execution"] = execution
    if gate:
        rec["founderGate"] = gate
    if verification:
        rec["verifiedAtTip"] = verification
    if dossiers:
        rec["dossiers"] = dossiers
    if notes:
        rec["notes"] = notes
    items.append(rec)


# ---------------- Part A ----------------
add("DEF-1", "mattpocock/engineering suite", "executed", [phoneRuling("DEF-1")],
    execution=[ex(2576, "CLI: guarded additions to existing nested suites, the CLI gap the refresh needed"),
               ex(2575, "CLI: gaia dev update-named --description"),
               ex(2580, "Six curated upstream skills joined mattpocock/engineering; ranks/TM/grade/Origin unchanged; frozen components byte-identical"),
               ex(2602, "Suite description refreshed from upstream text (update-named --description)")],
    verification="registry/named/mattpocock/engineering.md: level 4★, TM 102.4, not frozen",
    dossiers=[DOS + "/p2-meta-hold034-036-mattpocock-suites.md"],
    notes="Uncurated upstream skills are a later steward/upstream curation event, per the founder note.")
add("DEF-2", "infra/upstream-change-sensor", "no-op", [phoneRuling("DEF-2")],
    notes="Dropped under the founder's rule (\"If it is near, drop.\"): the shared reviewer ruled DROP at 0ecf190f1 and PR #2586 was closed unmerged. Nothing landed on the integration branch. Recorded in " + CAMP_REF("Lead decisions 2026-12-01 12:17–12:21 PST") + ".")
add("DEF-3", "Live Jev advice switch", "founder-gated", [phoneRuling("DEF-3"), packetRuling("def3")],
    gate="Learnings phase: draft PR #2587 (cli/dec01-jev-switch, base main) lands after the founder lands #2556; the founder sets the repo variable GAIA_JEV_ENABLED=true (" + CAMP_REF("Founder ruling 2026-12-01 ~15:05 PST — December 1 packet answers (verbatim)") + ").",
    notes="Not on the integration branch by design: #2587 targets main. Reviewer PASS recorded in " + CAMP_REF("Lead actions 2026-12-01 12:30–12:47 PST") + ".")
add("DEF-4", "Issue #2562", "executed", [phoneRuling("DEF-4")],
    execution=[ex(2588, "Flaky test fixed (test(watcher): stop comparing wall-clock generatedAt in legacy fanout parity (#2562))")],
    gate="Issue #2562 closes with epic #2527 (added as its sub-issue 2026-11-30 03:28 PST, " + CAMP_REF("Founder rulings (verbatim)") + "); closure is part of the epic close, not a separate decision.")
add("DEF-5", "Standby Cloudflare Worker gaia-skill-tree-backup", "no-op", [phoneRuling("DEF-5")],
    notes="Keep: no change made. Runbook founder/SITE_FAILOVER_RUNBOOK.md.")
add("DEF-6", "Repo git identity", "executed", [phoneRuling("DEF-6")],
    verification="Local main checkout: git config --local user.name = mbtiongson1, user.email = 153011150+mbtiongson1@users.noreply.github.com (observed 2026-12-02). Local configuration only: no PR, and the time of the switch is not recorded in CAMPAIGN.md.",
    notes="Traceable only as current local state; see the hand-back.")

# ---------------- Part B ----------------
def research(i, dossier, extra=None):
    return dossier


def resolvedEarly(i, pr):
    h = holds[i]
    add(i, h["target"], "executed", [],
        execution=[ex(pr, h.get("resolutionNote", ""))],
        notes="Resolved before the 2026-11-30 founder packet (holds.json status " + h["status"] + "); not a card on the phone doc, so no founder ruling was needed or given.")


add("HOLD-001", "majiayu000/edge-model-compression", "executed",
    [{"source": NOV28 + "#HOLD-001", "recordedAt": "2026-11-28 18:00 PST", "verbatim": nov28["HOLD-001"]},
     phoneRuling("HOLD-001"),
     packetRuling("hold-001")],
    execution=[ex(2602, "Record removed with gaia dev rm (founder: \"REMOVE the record\"); generic edge-optimization evidence untouched")],
    verification="registry/named/majiayu000/edge-model-compression.md absent")
add("HOLD-002", "kishorkukreja/inventory-optimization", "executed",
    [{"source": NOV28 + "#HOLD-002", "recordedAt": "2026-11-28 18:00 PST", "verbatim": nov28["HOLD-002"]},
     phoneRuling("HOLD-002")],
    execution=[ex(2602, "Not renamed (repo/owner/path unchanged); github-stars-own refreshed 24→102; TM 13.31→35.3 C; stored 2★ unchanged; published 1★→2★")],
    verification="registry/named/kishorkukreja/inventory-optimization.md: level 2★, TM 35.3",
    notes="Lead decision: " + CAMP_REF("Lead decisions 2026-12-01 13:50–13:58 PST — HOLD-001..003 (founder notes of 2026-11-28)"))
add("HOLD-003", "jpoutrin/create-plugin", "no-op",
    [{"source": NOV28 + "#HOLD-003", "recordedAt": "2026-11-28 18:00 PST", "verbatim": nov28["HOLD-003"]},
     phoneRuling("HOLD-003"),
     packetRuling("hold-003-rename"),
     {"source": CAMP_REF("Founder messages 2026-12-01 ~16:55 PST (verbatim)"), "recordedAt": "2026-12-01 ~16:55 PST", "verbatim": "ok fine lets revert to the create-plugin one"}],
    verification="registry/named/jpoutrin/create-plugin.md present: level 2★, TM 7.14",
    notes="The founder withdrew the rename before it ran; the record keeps its id and name. Nothing was written or undone.")
add("HOLD-004", "cis2042/product-design-harness", "executed", [phoneRuling("HOLD-004")],
    execution=[ex(2581, "Calibrated to 1★ (TM 9.76 ungraded; GRADE_MAX_STARS caps ungraded at 1★)")],
    verification="level 1★, TM 9.76")
add("HOLD-005", "yylo-dev/plan-ledger-tasks-yylo", "executed", [phoneRuling("HOLD-005")],
    execution=[ex(2582, "Verified external proxy-containment evidence added via CLI; TM stamp calibrated to C / 40.45; stored 2★ unchanged; published 1★→2★")],
    verification="level 2★, TM 40.45",
    dossiers=[DOS + "/p2-meta-hold005-yylo-containment.md"])
resolvedEarly("HOLD-006", 2524)
for i, t in (("HOLD-007", "emilkowalski/apple-design"), ("HOLD-008", "emilkowalski/emil-design-eng")):
    add(i, t, "no-op", [phoneRuling(i), packetRuling("hold007-008")],
        verification="level 2★, TM 129.67", notes="Retain: both stay 2★ standalone; hold closed.")

KD = {"HOLD-009": "deepchem", "HOLD-010": "pymc", "HOLD-011": "pytorch-lightning", "HOLD-012": "qiskit",
      "HOLD-013": "scanpy", "HOLD-014": "stable-baselines3", "HOLD-015": "torch-geometric", "HOLD-016": "transformers",
      "HOLD-026": "rdkit", "HOLD-027": "deepchem", "HOLD-028": "pymc", "HOLD-029": "pytorch-lightning",
      "HOLD-030": "scanpy", "HOLD-031": "scvi-tools", "HOLD-032": "stable-baselines3", "HOLD-033": "torch-geometric"}
KDLEVEL = {"deepchem": ("3★", "111.0", "1★→3★ (grade A; 4★ blocked by META §2.4 live usage; founder \"three-star\")"),
           "pymc": ("3★", "120.0", "1★→3★ (grade A; 4★ blocked by META §2.4 live usage; founder \"three-star\")"),
           "torch-geometric": ("3★", "111.0", "1★→3★ (grade A; 4★ blocked by META §2.4 live usage; founder \"three-star\")"),
           "pytorch-lightning": ("2★", "41.0", "1★→2★ (grade C)"), "qiskit": ("2★", "48.96", "1★→2★ (grade C)"),
           "scanpy": ("3★", "50.0", "1★→3★ (grade B, blob verified)"), "stable-baselines3": ("3★", "50.0", "1★→3★ (grade B, blob verified)"),
           "transformers": ("3★", "50.0", "1★→3★ (grade B, blob verified)"),
           "rdkit": ("1★", "5.0", None), "scvi-tools": ("1★", "5.0", None)}
for i, s in KD.items():
    lvl, tm, eff = KDLEVEL[s]
    rul = [phoneRuling(i), packetRuling("kdense")]
    if s in ("deepchem", "pymc", "torch-geometric"):
        rul.append(packetRuling("kdense-a", FOLLOW, follow, "2026-12-01 ~16:55 PST (CAMPAIGN.md, Founder messages 2026-12-01 ~16:55 PST (verbatim))"))
    common = dict(verification=f"registry/named/k-dense-ai/{s}.md: level {lvl}, TM {tm}",
                  dossiers=[DOS + "/p2-meta-hold009-016-hold026-033-kdense-provenance.md", DOS + "/dec01-packet/index.html"])
    if eff:
        add(i, f"k-dense-ai/{s}", "executed", rul, execution=[ex(2602, "dev-calibrate on current TM: " + eff)] +
            ([ex(2606, "Calibration drift gate tolerates a move narrowed toward the same target"), ex(2612, "META §2.4 live-usage gate encoded; the sensor now targets 3★ for these grade-A records")] if s in ("deepchem", "pymc", "torch-geometric") else []),
            **common, notes="K-Dense credited as skill author in the SKILL.md headers; the founder chose recalibrate.")
    else:
        add(i, f"k-dense-ai/{s}", "no-op", rul, **common,
            notes="Recalibration evaluated in #2602: ungraded TM 5.0 stays 1★ under the card's rule (ungraded stays 1★). No write.")

add("HOLD-017", "laravel/upgrade-laravel-v13", "executed", [phoneRuling("HOLD-017"), packetRuling("hold017")],
    execution=[ex(2602, "Removed with gaia dev rm: laravel/boost HEAD 5d88075 ships the v13 upgrade only as an MCP prompt, not a SKILL.md (founder: \"If it is not a skill, remove from the repo.\")")],
    verification="registry/named/laravel/upgrade-laravel-v13.md absent",
    dossiers=[DOS + "/p2-meta-hold047-framework-upgrade.md", DOS + "/dec01-packet/index.html"])
for i in ("HOLD-018", "HOLD-019", "HOLD-020"):
    resolvedEarly(i, 2524)
add("HOLD-021", "pexp13/sentiment-analysis", "no-op", [phoneRuling("HOLD-021")],
    verification="level 1★, awakened, TM 126.07", notes="Retain.")
add("HOLD-022", "xquik-dev/hermes-tweet", "executed", [phoneRuling("HOLD-022")],
    execution=[ex(2575, "CLI parent for the batch (named-update notes on both parsers)"),
               ex(2569, "Restored to Named 2★; C / 42.47 unchanged; Origin of its bucket"),
               ex(2607, "Retrieval expansion re-stamped after the change")],
    verification="level 2★, status named, TM 42.47",
    notes="Census test fix #2574 (66deafaee) was the parent for #2569's CI.")
resolvedEarly("HOLD-023", 2524)
for i, t in (("HOLD-024", "google-deepmind/pymol"), ("HOLD-025", "google-deepmind/uniprot-database")):
    add(i, t, "no-op", [phoneRuling(i)], verification="level 1★, awakened, TM 10.82",
        dossiers=[DOS + "/p2-meta-hold024-025-science-provenance.md"],
        notes="prepare_individual_dossiers: dossier delivered (publisher vs package-maintainer distinction verified); no attribution or rank change warranted.")
add("HOLD-034", "mattpocock/engineering", "executed", [phoneRuling("HOLD-034")],
    execution=[ex(2580, "Suite component list refreshed (see DEF-1)"), ex(2602, "Description refreshed (see DEF-1)")],
    verification="level 4★ retained",
    dossiers=[DOS + "/p2-meta-hold034-036-mattpocock-suites.md"])
for i, t in (("HOLD-035", "mattpocock/productivity"), ("HOLD-036", "mattpocock/misc")):
    add(i, t, "no-op", [phoneRuling(i)], verification="level 4★ retained",
        dossiers=[DOS + "/p2-meta-hold034-036-mattpocock-suites.md"],
        notes="prepare_individual_dossiers: suite checklist dossier delivered; 4★ retained; no write.")
add("HOLD-037", "gsd-build/get-shit-done → open-gsd/get-shit-done", "executed", [phoneRuling("HOLD-037"), packetRuling("hold037"),
    {"source": CAMP_REF("Founder ruling 2026-12-01 ~15:05 PST — December 1 packet answers (verbatim)"), "recordedAt": "2026-12-01 ~15:10 PST", "verbatim": "\"Lineage rule only (Recommended)\""},
    {"source": CAMP_REF("Founder answers 2026-12-02 — GSD rename follow-ups (verbatim, question tool)"), "recordedAt": "2026-12-02", "verbatim": "\"New declaration (Recommended)\"; \"Fix: keep old text (Recommended)\""}],
    execution=[ex(2598, "Repository lineage rule (RFC #2567, lineage part only) in schema, engine and gaia dev lineage"),
               ex(2600, "Cross-namespace rename CLI (closes #2592)"),
               ex(2620, "Rename keeps free-text history, moves unlocks, publishes id aliases"),
               ex(2617, "Lineage declared; gsd-build/* renamed to open-gsd/* with historical attribution; capstone 169.31 A, 4★"),
               ex(2622, "New governed Arbor declaration for open-gsd/gsd-ship (merged into #2617's branch)"),
               ex(2626, "Search expansions re-keyed to the new ids")],
    verification="registry/named/open-gsd/get-shit-done.md: level 4★, TM 169.31; gsd-build/get-shit-done absent",
    dossiers=[DOS + "/p2-meta-hold037-gsd-migration.md", DOS + "/p2-meta-hold037-scenarios.json"],
    notes="RFC #2567 beyond the lineage rule stays open for Yggdrasil V (new work, not this closeout).")
for i in ("HOLD-038", "HOLD-040", "HOLD-041", "HOLD-043", "HOLD-044", "HOLD-046"):
    add(i, holds[i]["target"], "no-op", [phoneRuling(i)], notes="Keep as is; no change.")
for i in ("HOLD-039", "HOLD-042", "HOLD-045", "HOLD-069", "HOLD-070", "HOLD-071", "HOLD-072", "HOLD-073", "HOLD-074", "HOLD-075", "HOLD-076", "HOLD-077"):
    add(i, holds[i]["target"], "founder-gated", [phoneRuling(i)],
        gate="research_case dossier delivered; any Basic/Fusion creation, migration or ratification needs L4 review (META §§1.2, 2.1a; GOVERNANCE §2), which has not happened. The hold stays open.",
        dossiers=[DOS + "/p2-meta-topology-research.md"])
add("HOLD-047", "framework-upgrade", "executed", [phoneRuling("HOLD-047"),
    {"source": CAMP_REF("Founder rulings (verbatim)") + " — 2026-11-30 03:22 PST", "recordedAt": "2026-11-30 03:22 PST", "verbatim": "HOLD-047: support skill is a thing! Please find. It dropped during Ygg IV. Make sure its documented and we have no cli gaps--approved in the updates."},
    packetRuling("support-skills"), packetRuling("champion"),
    packetRuling("plan", SUPPLAN, supplan, "2026-12-01 ~16:55 PST"), packetRuling("q-a", SUPPLAN, supplan, "2026-12-01 ~16:55 PST"),
    packetRuling("q-b", SUPPLAN, supplan, "2026-12-01 ~16:55 PST"), packetRuling("q-c", SUPPLAN, supplan, "2026-12-01 ~16:55 PST"),
    {"source": SUPCAND, "recordedAt": "2026-12-02", "verbatim": supcand}],
    execution=[ex(2577, "schema: supportSkill mark"), ex(2572, "Support skills never hold Origin; CLI mark/list"),
               ex(2578, "Projections carry the mark"), ex(2579, "Regenerated; framework-upgrade Origin vacated (no eligible holder)"),
               ex(2597, "\"Champion\" retired (founder: retire)"), ex(2602, "remotion-dev/remotion-upgrade removed (founder Q-A)"),
               ex(2603, "Option A: unranked support pieces (gaia dev support), formerNamedId"), ex(2609, "gaia dev support verbs"),
               ex(2616, "support migrate retires records still unlocked in a user tree"),
               ex(2614, "All 9 support skills migrated to unranked support pieces"), ex(2619, "supportSkill mark retired (option A steps 6-7)"),
               ex(2610, "meta-guard covers registry/support/**; CLI reference card (founder approved)"),
               ex(2623, "Badges of the 9 migrated records retired; badges/OG refreshed (founder approved)"),
               ex(2626, "8 orphaned support-piece expansion keys pruned")],
    verification="garrytan/gbrain-upgrade, heygen-com/remotion-to-hyperframes, remotion-dev/remotion-upgrade, laravel/upgrade-laravel-v13 absent from registry/named; registry/support/components.json present; holds.json status resolved-by-founder-ruling (da2704b8c)",
    dossiers=[DOS + "/p2-meta-hold047-framework-upgrade.md", DOS + "/dec01-packet/support.html"])
add("HOLD-048", "langgenius/frontend-code-review", "executed", [phoneRuling("HOLD-048")],
    execution=[ex(2570, "Frozen at 1★ (no drop-in alternative in langgenius/dify; RADAR instructions excluded by the 2026-11-30 09:06 Lead ruling)")],
    verification="in the frozen closure (src/gaia_cli/frozen.py frozenIds); level 1★",
    dossiers=[DOS + "/p2-meta-relinks.md"])
add("HOLD-049", "trailhq/graft → trailhq/trail-code", "executed", [phoneRuling("HOLD-049"), packetRuling("hold049"),
    {"source": CAMP_REF("Founder messages 2026-12-01 ~17:56–18:00 PST (verbatim)"), "recordedAt": "2026-12-01 ~17:56 PST", "verbatim": "simply redirect to the newest install"},
    {"source": CAMP_REF("Founder answers 2026-12-01 ~19:15 PST (verbatim, question tool)"), "recordedAt": "2026-12-01 ~19:15 PST", "verbatim": "\"Keep fixture link (Recommended)\""}],
    execution=[ex(2607, "links.github redirected to the installable test-fixture SKILL.md in trailhq/trail-code; stays 4★"),
               ex(2600, "Rename CLI"), ex(2620, "Rename keeps history"),
               ex(2615, "Renamed trailhq/graft → trailhq/trail-code, name kept, history kept"),
               ex(2626, "Search expansions re-keyed")],
    verification="registry/named/trailhq/trail-code.md: level 4★, TM 145.16; trailhq/graft absent",
    dossiers=[DOS + "/p2-meta-relinks.md"],
    notes="Founder action outside this repo: Trail-Code#581 embeds badges/_assets/trailhq/graft.svg and needs trail-code.svg (CAMPAIGN.md, #2623 answer).")
add("HOLD-050", "garrytan/cso", "executed", [phoneRuling("HOLD-050")],
    execution=[ex(2581, "Frozen at 2★ on the last known upstream version (pinned gstack blob 1bd23303)"), ex(2584, "Arbor exception for the behaviour-changed pinned subject")],
    verification="in the frozen closure; level 2★, upstream_deprecated event present")
for i, t in (("HOLD-051", "mbtiongson1/gaia-wiki-sync"), ("HOLD-052", "mbtiongson1/gaia-integrity")):
    add(i, t, "executed", [phoneRuling(i)], execution=[ex(2581, "Removed from the registry (gaia dev rm)")],
        verification=f"registry/named/{t}.md absent")
add("HOLD-053", "mattpocock/resolving-merge-conflicts", "executed", [phoneRuling("HOLD-053")],
    execution=[ex(2581, "Frozen at 2★, pinned to last pre-removal blob 153fc1b93, definition updated to an archived upstream reference with the reason")],
    verification="in the frozen closure; level 2★; body states why it is frozen")
add("HOLD-054", "gooseworks/browser-automation-notte", "executed", [phoneRuling("HOLD-054")],
    execution=[ex(2571, "Frozen at Named 1★ (card said Awakened; canonical record is Named); no relink to nottelabs")],
    verification="in the frozen closure; level 1★",
    dossiers=[DOS + "/p2-meta-relinks.md"])
add("HOLD-055", "huggingface/huggingface-llm-trainer", "executed", [phoneRuling("HOLD-055"), packetRuling("hold055"),
    {"source": CAMP_REF("Founder answer 2026-12-02 — HOLD-055 Arbor exception (verbatim, question tool)") + " (recorded on docs/november-closeout-campaign at b770ca220; not yet on the integration branch at sourceCommit)", "recordedAt": "2026-12-02", "verbatim": "\"Accept the exception (Recommended)\": \"Merge #2630 as is. The old guidance stays in history, marked behaviour-changed. A new declaration adds little, because the record is now registry-only and can't be installed.\""}],
    execution=[ex(2596, "CLI half: gaia dev update-named --docs-link (closes #2593)"),
               ex(2630, "Data step: update-named --installable false --docs-link <pinned Space SKILL.md>; dead links.github dropped by the CLI; level 1★, TM 0.0, grade ungraded unchanged; Arbor pin marked behaviour-changed (founder-accepted exception)")],
    verification="links.docs = https://huggingface.co/spaces/hf-skills/llm-trainer/blob/020f3b46f46f3c8bb4a534ee33076a0b942cbd56/SKILL.md, no links.github, installable: false; level 1★, TM 0.0; not frozen",
    dossiers=[DOS + "/p2-meta-relinks.md"])
for i in ("HOLD-056", "HOLD-057"):
    resolvedEarly(i, 2545)
add("HOLD-058", "zhaoxuya520/reverse-skill", "no-op", [phoneRuling("HOLD-058")],
    verification="level 4★, TM 127.37",
    dossiers=[DOS + "/p2-meta-relinks.md"],
    notes="prepare_individual_dossiers: the recorded root SKILL.md exists and names itself reverse-skill-router; no removal evidence; custody kept, no write.")
for i in ("HOLD-059", "HOLD-060", "HOLD-061", "HOLD-062", "HOLD-063", "HOLD-064", "HOLD-065"):
    resolvedEarly(i, 2524)
add("HOLD-066", "issue #2261 verified-contributor intake", "founder-gated", [phoneRuling("HOLD-066"), packetRuling("hold066")],
    gate="The 46 Awakened records go on the next L4 page, not this closeout; #2261 closes with the epic (" + CAMP_REF("Founder ruling 2026-12-01 ~15:05 PST — December 1 packet answers (verbatim)") + ").")
add("HOLD-067", "issue #2263 suite cap audit", "no-op", [phoneRuling("HOLD-067")], notes="Keep the 49.9 cap; no change.")
add("HOLD-068", "issue #2276 garrytan suite breadth pruning", "founder-gated", [phoneRuling("HOLD-068")],
    gate="Deferred to the end and its own founder document; the Dec 1 HOLD-068 page carried no choices, so it stays held.",
    dossiers=[DOS + "/dec01-packet/hold068.html"])
add("HOLD-078", ".github/workflows/pr-guards.yml", "founder-gated", [phoneRuling("HOLD-078")],
    gate="defer_case: held; Steward runner steps dropped by the founder 2026-11-28; any replay needs fresh evidence and separate governance.")
add("HOLD-079", ".github/workflows/og-png-regen.yml", "executed", [phoneRuling("HOLD-079"), packetRuling("pr2573")],
    execution=[ex(2573, "OG PNG parity checked without writing to main; PNGs rendered on feature branches")],
    dossiers=[DOS + "/p2-meta-hold079-og-png-regen.md"])
add("HOLD-080", ".github/workflows/meta-guard.yml", "founder-gated", [phoneRuling("HOLD-080")],
    gate="research_case dossier delivered; the timeout/action-pinning question stays with the Lead and Steward governance; no PR authorized.",
    dossiers=[DOS + "/p2-meta-hold080-082-steward.md"])
add("HOLD-081", "SecretScanSensor (52 historical credential_leak findings)", "founder-gated", [phoneRuling("HOLD-081")],
    gate="research_case dossier delivered; founder-only custody preserved; dispositions need source-bound verification under steward-credential-reconciliation-2283.",
    dossiers=[DOS + "/p2-meta-hold080-082-steward.md"])
add("HOLD-082", "Wave 2B held rank governance and exceptional cases", "executed", [phoneRuling("HOLD-082"), packetRuling("hold082")],
    execution=[ex(2602, "gaiabot/gaia-triage removed (founder: remove-triage); Arbor history replays it as canonical \"missing\"")],
    verification="gaiabot/gaia-triage and gaiabot/repo-docs-before-pr absent (the latter removed earlier in 58ce323de, 2026-11-07, an ancestor of the tip)",
    dossiers=[DOS + "/p2-meta-hold080-082-steward.md"],
    notes="The per-skill WHY dossiers for the held 50.0→49.9 stamps and the 16 stale stamps were not written as separate files; frozen recomputation items untouched per the note. The 7 non-frozen hash-only stamps were refreshed in #2607.")
add("HOLD-083", "Issue #1996 (heygen-com/hyperframes-studio)", "founder-gated", [phoneRuling("HOLD-083")],
    gate="research_case dossier delivered: no standalone Studio SKILL.md upstream; guidance lives in skills/hyperframes/SKILL.md. Recommendation is a consolidation note on #1996; closing #1996 needs an explicit founder ruling (holds.json).",
    dossiers=[DOS + "/p2-meta-relinks.md"])
add("HOLD-084", "ruvnet/dual-mode", "founder-gated", [phoneRuling("HOLD-084")],
    verification="level 2★, TM 36.0",
    gate="research_case dossier delivered; three timeline matches have date-order gaps; supersession needs a dedicated proposal and review.",
    dossiers=[DOS + "/p2-meta-relinks.md"])
add("HOLD-085", holds["HOLD-085"]["target"], "executed",
    [{"source": CAMP_REF("Founder rulings (verbatim)") + " — 2026-11-28 08:55 PST", "recordedAt": "2026-11-28 08:55 PST", "verbatim": "Good idea to check badges as well for discrepancies, possibly with a simple sonnet just to finish right away (again, public facing so I ld rather expedite)"}],
    execution=[ex(2558, "Badge ranks refreshed to the published index"), ex(2623, "Final November badge and OG pass (founder approved 2026-12-02)")],
    notes="Not a phone-doc card (resolved by founder ruling before 2026-11-30).")
add("HOLD-086", "src/gaia_cli/origin.py + META.md §4.1", "executed", [phoneRuling("HOLD-086"),
    {"source": CAMP_REF("Founder rulings (verbatim)") + " — 2026-11-30 03:22 PST", "recordedAt": "2026-11-30 03:22 PST", "verbatim": "Yep HOLD-086 need that in code and meta."}],
    execution=[ex(2572, "Origin requires published Named 2★+ (META §4.1 + origin.py)"), ex(2578, "Scripts/API project eligibility"),
               ex(2588, "Docs and agent skills drop \"no star floor\""), ex(2579, "Regenerated: 45 buckets vacated")],
    dossiers=[DOS + "/p2-meta-hold086-skill-delta.md", DOS + "/p2-meta-hold086-terra-56f97efd0.md", DOS + "/p2-meta-hold086-terra-d77304036.md"])

order = {f"DEF-{n}": n for n in range(1, 7)}
items.sort(key=lambda r: (0, order[r["id"]]) if r["id"].startswith("DEF") else (1, int(r["id"][5:])))
ids = [r["id"] for r in items]
expected = [f"DEF-{n}" for n in range(1, 7)] + [f"HOLD-{n:03d}" for n in range(1, 87)]
assert ids == expected, sorted(set(expected) ^ set(ids))
for r in items:
    if r["id"] in cards:
        assert any(x.get("cardVerbatim") == cards[r["id"]] for x in r["founderRulings"]), r["id"]
counts = {}
for r in items:
    counts[r["disposition"]] = counts.get(r["disposition"], 0) + 1

out = {
    "schemaVersion": "gaia-nov-closeout-dispositions/v1",
    "month": "2026-11",
    "sourceBranch": "dev/november-2026-meta",
    "sourceCommit": tipSha,
    "sourceCommitTimeUtc": utc(tipTime),
    "method": "Every PR/SHA was read from local git (first-parent merge commits on the integration branch, each checked as an ancestor of sourceCommit and naming its PR in the subject). Every ruling is cut verbatim from the recorded files; tip state was read from registry/named at sourceCommit. No GitHub API was used.",
    "dispositionVocabulary": {
        "executed": "The ruling's stated action landed on the integration branch (merge SHA given).",
        "no-op": "The ruling required no write (retain, keep, withdrawn, or dossier only with no change warranted).",
        "founder-gated": "Stays held behind the named gate.",
        "approved-not-executed": "Approved and not founder-gated, but the write has not landed at sourceCommit.",
        "unresolved": "Could not be traced in local git or the record.",
    },
    "rulingSources": [PHONE, CAMP, NOV28, PACKET, FOLLOW, SUPPLAN, SUPCAND],
    "counts": {"total": len(items), "byDisposition": counts},
    "items": items,
}
json.dump(out, open(META + "/founder-decisions-2026-11-30-dispositions.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)
open(META + "/founder-decisions-2026-11-30-dispositions.json", "a").write("\n")
print(json.dumps(out["counts"]))

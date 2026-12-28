"""Short strict-publication regressions; full corpus replay belongs to parent."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from scripts import publication_context as pc

UTC = "2026-10-25T12:00:00Z"
REPO = Path(__file__).resolve().parents[1]


@pytest.fixture
def fast_runtime(monkeypatch):
    monkeypatch.setattr(pc, "runtime_identity", lambda: {"python": "synthetic-unit-runtime"})


def _context(tmp_path):
    source = tmp_path / "context-source"
    source.mkdir(exist_ok=True)
    (source / "input.json").write_text('{"fixed":true}')
    return pc.create_context(source, tmp_path / "context-output", UTC)


def _outputs(root):
    for rel in pc.GENERATED_OUTPUTS:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('{}\n')


def _stages():
    return {name: {"status": "success", "outputs": {(selectors[0] + "fixture.json" if selectors[0].endswith("/") else selectors[0]): "synthetic"},
                   "executions": [{"generator": script, "status": "success"}] if script else [],
                   "freshWrites": list(pc.FRESH_OUTPUTS.get(name, ()))}
            for name, (script, selectors) in pc.STAGE_SPECS.items()}


def test_context_binds_dirty_untracked_bytes_runtime_and_revision(tmp_path, fast_runtime, monkeypatch):
    source = tmp_path / "source"
    source.mkdir()
    path = source / "skill-trees/untracked/skill-tree.json"
    path.parent.mkdir(parents=True)
    path.write_text('{"level":1}')
    first = pc.create_context(source, tmp_path / "a", UTC)
    path.write_text('{"level":2}')
    second = pc.create_context(source, tmp_path / "b", UTC)
    assert first["snapshotId"] != second["snapshotId"]
    monkeypatch.setattr(pc, "runtime_identity", lambda: {"python": "changed"})
    assert second["snapshotId"] != pc.create_context(source, tmp_path / "c", UTC)["snapshotId"]
    copied = tmp_path / "copied"
    shutil.copytree(source, copied)
    pc.verify_copied_inputs(copied, second)
    (copied / "extra").touch()
    with pytest.raises(ValueError, match="extra"):
        pc.verify_copied_inputs(copied, second)


def test_context_rejects_overlap_symlink_and_foreign_worktree(tmp_path, fast_runtime):
    source = tmp_path / "source"
    source.mkdir()
    with pytest.raises(ValueError, match="disjoint"):
        pc.create_context(source, source / "inside", UTC)
    link = tmp_path / "link"
    link.symlink_to(tmp_path, target_is_directory=True)
    with pytest.raises(ValueError, match="symlink"):
        pc.create_context(source, link / "child", UTC)
    foreign = next((Path(line[9:]) for line in subprocess.run(
        ["git", "worktree", "list", "--porcelain"], cwd=REPO, capture_output=True, text=True
    ).stdout.splitlines() if line.startswith("worktree ") and Path(line[9:]).resolve() != REPO), None)
    if foreign:
        with pytest.raises(ValueError, match="every repository worktree"):
            pc.create_context(REPO, foreign / "publication-fixture", UTC)


def test_external_manifest_exact_inventory_and_corruption(tmp_path, fast_runtime, monkeypatch):
    # Integrity unit test only; real semantic generation tested below.
    monkeypatch.setattr(pc, "_check_semantic_parity", lambda root: None)
    output = tmp_path / "output"
    output.mkdir()
    _outputs(output)
    context = _context(tmp_path)
    (output / "input.json").write_text('{"fixed":true}')
    before = (output / pc.GENERATED_OUTPUTS[0]).read_bytes()
    pc.stamp_outputs(output, context, _stages())
    assert (output / pc.GENERATED_OUTPUTS[0]).read_bytes() == before
    assert pc.verify_outputs(output, context["snapshotId"])
    assert not pc.verify_outputs(output)  # no sibling-manifest self-attestation
    assert not pc.verify_outputs(output, "wrong-expected-identity")
    manifest_path = output / "publication-artifacts.json"
    original_manifest = manifest_path.read_text()
    payload = json.loads(original_manifest)
    payload["artifacts"]["../escape"] = "a" * 64
    manifest_path.write_text(json.dumps(payload))
    assert not pc.verify_outputs(output, context["snapshotId"])
    manifest_path.write_text(original_manifest)
    stages_path = output / "publication-stages.json"
    original_stages = stages_path.read_text()
    stages_path.write_text('{}')
    assert not pc.verify_outputs(output, context["snapshotId"])
    stages_path.write_text(original_stages)
    (output / "docs/extra.json").write_text('{}')
    assert not pc.verify_outputs(output, context["snapshotId"])
    (output / "docs/extra.json").unlink()
    payload = json.loads((output / "publication-context.json").read_text())
    payload["engineIdentity"] = "corrupted"
    (output / "publication-context.json").write_text(json.dumps(payload))
    assert not pc.verify_outputs(output, context["snapshotId"])


@pytest.mark.parametrize("corruption", ["skipped", "no-execution", "traversal", "wrong-owner"])
def test_stale_files_cannot_substitute_for_execution(tmp_path, fast_runtime, monkeypatch, corruption):
    monkeypatch.setattr(pc, "_check_semantic_parity", lambda root: None)
    output = tmp_path / "output"
    output.mkdir()
    _outputs(output)
    stages = _stages()
    if corruption == "skipped":
        stages["badges"]["status"] = "skipped"
    elif corruption == "no-execution":
        stages["badges"]["executions"] = []
    elif corruption == "traversal":
        stages["badges"]["outputs"] = {"../outside": "digest"}
    else:
        stages["badges"]["outputs"] = {"registry/named-skills.json": "digest"}
    with pytest.raises(ValueError):
        pc.stamp_outputs(output, _context(tmp_path), stages)
    assert not (output / "publication-artifacts.json").exists()


@pytest.mark.parametrize("code,log", [(1, "broken"), (0, "Warning: skipped required output"), (0, "Error: bad data")])
def test_generator_failures_fail_closed_even_with_old_files(tmp_path, code, log):
    (tmp_path / "old.json").write_text('{}')
    pc.begin_stage("probe", tmp_path)
    with pytest.raises(ValueError, match="failed/warned/skipped"):
        pc.record_execution(Path("broken.py"), [], code, log)


def test_inplace_generator_cannot_certify_an_unwritten_stale_file(tmp_path):
    script = tmp_path / "scripts/assemble_gaia.py"
    script.parent.mkdir()
    script.touch()
    output = tmp_path / "registry/gaia.json"
    output.parent.mkdir()
    output.write_text('{"old":true}')
    pc.begin_stage("assembly", tmp_path)
    pc.record_execution(script, [], 0, "silent success but no actual output write")
    with pytest.raises(ValueError, match="skipped output write"):
        pc.finish_stage("assembly", tmp_path)


@pytest.mark.skipif(sys.platform != "linux", reason="requires Linux renameat2/procfs; feature fails closed elsewhere")
def test_atomic_completed_root_never_clobbers_existing_path(tmp_path):
    staging = tmp_path / "private"
    staging.mkdir(mode=0o700)
    (staging / "complete.json").write_text('{}')
    destination = tmp_path / "result"
    destination.mkdir()
    with pytest.raises(FileExistsError):
        pc.publish_staging(staging, destination)
    assert staging.exists() and not (destination / "complete.json").exists()
    destination = tmp_path / "new-result"
    pc.publish_staging(staging, destination)
    assert not staging.exists() and (destination / "complete.json").read_text() == '{}'
    assert destination.stat().st_mode & 0o777 == 0o700


@pytest.mark.skipif(sys.platform == "linux", reason="asserts the off-Linux fail-closed refusal")
def test_off_linux_publication_and_runtime_binding_fail_closed(tmp_path):
    staging = tmp_path / "private"
    staging.mkdir(mode=0o700)
    (staging / "complete.json").write_text('{}')
    destination = tmp_path / "result"
    with pytest.raises(ValueError, match="requires renameat2"):
        pc.publish_staging(staging, destination)
    assert staging.exists() and not destination.exists()
    with pytest.raises(subprocess.CalledProcessError):
        pc._native_runtime_identity()


def test_explicit_time_reaches_diversity_witness_and_default_is_unchanged(monkeypatch):
    import datetime as dt
    from gaia_cli import trustMagnitude as tm
    instant = dt.datetime(2026, 10, 25, 12, tzinfo=dt.timezone.utc)
    skill = {"id": "synthetic/clock", "evidence": [{"type": "peer-review", "source": "https://example.invalid/clock",
             "reviewers": 3, "grade": "A", "lastVerified": "2025-01-01T00:00:00Z"}]}
    monkeypatch.setattr(tm, "_utcNow", lambda: instant)
    expected = (tm._countDistinctEvidenceTypes(skill), tm._hasEligibleIndependentWitness(skill))
    assert expected == (tm._countDistinctEvidenceTypes(skill, evaluationAtUTC=instant),
                        tm._hasEligibleIndependentWitness(skill, evaluationAtUTC=instant))
    def forbidden_clock():
        raise AssertionError("explicit-context path touched wall clock")
    monkeypatch.setattr(tm, "_utcNow", forbidden_clock)
    assert tm._countDistinctEvidenceTypes(skill, evaluationAtUTC=instant) == expected[0]
    assert tm._hasEligibleIndependentWitness(skill, evaluationAtUTC=instant) == expected[1]


def test_stage_does_not_certify_skipped_script(tmp_path):
    script = tmp_path / "scripts/generateNamedIndex.py"
    script.parent.mkdir()
    script.touch()
    (tmp_path / "registry").mkdir()
    (tmp_path / "registry/named-skills.json").write_text('{"old":true}')
    pc.begin_stage("named-index", tmp_path)
    with pytest.raises(ValueError, match="skipped"):
        pc.finish_stage("named-index", tmp_path)


@pytest.mark.parametrize("rel", ["../x", "/absolute", "docs/../x", "docs//x", "docs/./x", "docs\\x"])
def test_context_traversal_rejected_before_file_reads(tmp_path, fast_runtime, rel):
    payload = _context(tmp_path)
    payload["inputDigests"] = {rel: "a" * 64}
    payload["snapshotId"] = pc._snapshot_id(payload["inputDigests"], payload["sourceRevision"], UTC, payload["runtimeIdentity"])
    path = tmp_path / "context.json"
    path.write_text(json.dumps(payload))
    with pytest.raises(ValueError):
        pc.load_context(path)


def test_pinned_datetime_and_absence_default(tmp_path, fast_runtime, monkeypatch):
    monkeypatch.setattr(pc, "_active_rehearsal_context", None)
    monkeypatch.delenv("GAIA_PUBLICATION_CONTEXT", raising=False)
    assert pc.evaluation_at_utc_from_env() is None
    assert pc.evaluation_datetime_from_env() is None
    context = _context(tmp_path)
    root = tmp_path / "context-source"
    path = root / "publication-context.json"
    path.write_text(json.dumps(context))
    monkeypatch.setenv("GAIA_PUBLICATION_CONTEXT", str(path))
    # Ambient context is not authority for a standalone producer/import.
    assert pc.rehearsal_context_from_env() is None
    assert pc.evaluation_at_utc_from_env() is None
    assert pc.evaluation_datetime_from_env() is None

    pc.activate_rehearsal_context(context, root)
    assert pc.rehearsal_context_from_env() == context
    assert pc.evaluation_at_utc_from_env() == UTC
    assert pc.evaluation_datetime_from_env().isoformat() == "2026-10-25T12:00:00+00:00"
    path.write_text('{}')
    with pytest.raises(ValueError):
        pc.activate_rehearsal_context(context, root)


def test_child_activation_inherits_parent_runtime_check_only_when_explicit(tmp_path, fast_runtime, monkeypatch):
    context = _context(tmp_path)
    root = tmp_path / "context-source"
    context_path = root / "publication-context.json"
    context_path.write_text(json.dumps(context))
    calls = []
    monkeypatch.setattr(pc, "runtime_identity", lambda: calls.append("checked") or context["runtimeIdentity"])

    with pytest.raises(ValueError, match="runtime validation proof"):
        pc.activate_rehearsal_context(context, root, verify_inputs=False, inherit_runtime_check=True)
    assert calls == []
    pc.activate_rehearsal_context(context, root, verify_inputs=False)
    assert calls == ["checked"]
    pc.activate_rehearsal_context(context, root, verify_inputs=False, inherit_runtime_check=True)
    assert calls == ["checked"]


def test_production_warning_compatibility_and_strict_worker_refusal(tmp_path, fast_runtime, monkeypatch):
    from scripts import build_docs as builder
    monkeypatch.setitem(sys.modules, "publication_context", pc)
    monkeypatch.setenv("GAIA_PUBLICATION_CONTEXT", "")  # Track restoration after worker sets it directly.
    monkeypatch.setattr(builder, "ROOT", tmp_path / "scratch")
    monkeypatch.setattr(builder, "_STRICT_REHEARSAL", False, raising=False)
    for name in builder.main.__code__.co_names:
        if name.startswith("build_"):
            monkeypatch.setattr(builder, name, lambda check: False)
    def failing(check):
        raise RuntimeError("intentional generator failure")
    monkeypatch.setattr(builder, "build_assembly", failing)
    builder.ROOT.mkdir()
    assert builder.main([]) == 1  # Ordinary write mode fails on a step error, like --check (#2498).
    context = _context(tmp_path)
    (builder.ROOT / "input.json").write_text('{"fixed":true}')
    context_path = builder.ROOT / "publication-context.json"
    context_path.write_text(json.dumps(context))
    assert builder.main(["--publication-rehearsal-worker", str(context_path)]) == 1
    assert not (builder.ROOT / "publication-stages.json").exists()
    assert not (builder.ROOT / "publication-artifacts.json").exists()


DRIVER = r'''
import json
from pathlib import Path
import build_docs as b
from publication_context import begin_stage, finish_stage, STAGE_SPECS, load_context, activate_rehearsal_context
b._STRICT_REHEARSAL = True
activate_rehearsal_context(load_context(b.ROOT / 'publication-context.json'), b.ROOT)
stages = {}
for name in STAGE_SPECS:
    begin_stage(name, b.ROOT)
    getattr(b, 'build_' + {'named-index':'named_index', 'docs-named-index':'docs_named_index',
        'trust-ledger':'trust_ledger', 'api-projection':'api_projection', 'profiles':'profile_pages',
        'og-cards':'og_cards', 'tree-md':'tree_md', 'docs-graph-assets':'docs_graph_assets'}.get(name, name))(False)
    stages[name] = finish_stage(name, b.ROOT)
(b.ROOT / 'publication-stages.json').write_text(json.dumps(stages, sort_keys=True))
'''


def _fixture_source(root):
    for directory in ("scripts", "src"):
        shutil.copytree(REPO / directory, root / directory,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".gaia", "node_modules"))
    # docs/assets/origin-wreath-gold.svg: the OG card generator inlines the Origin wreath.
    for rel in ("pyproject.toml", "META.md", "GOVERNANCE.md", "registry/schema/meta.json", "docs/css/tokens.css",
                "docs/assets/origin-wreath-gold.svg"):
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / rel, path)
    # The profile stage renders the contributor pages with the site's own views.
    shutil.copytree(REPO / "docs/js", root / "docs/js")
    (root / "registry/nodes").mkdir(parents=True)
    (root / "registry/nodes/tool.json").write_text(json.dumps({"id": "tool", "name": "Tool", "type": "basic", "prerequisites": [], "description": "Synthetic fixture capability"}))
    (root / "registry/named/author").mkdir(parents=True)
    (root / "registry/nodes/component.json").write_text(json.dumps({"id": "component", "name": "Component", "type": "basic", "prerequisites": [], "description": "Synthetic component"}))
    (root / "registry/named/author/component.md").write_text('''---
id: author/component
name: Component
contributor: author
origin: true
genericSkillRef: component
status: named
level: 2★
description: Synthetic suite component
---
''')
    suites = root / "registry/suites"
    suites.mkdir()
    (suites / "tool.json").write_text(json.dumps({"id": "author/tool", "capstone": "author/tool", "standalones": ["author/component"]}))
    # Deliberately low TM, stored 4 stars, dated evidence, historical 5-star
    # award, and incumbent Origin. Not an approval or a live challenge fixture.
    (root / "registry/named/author/tool.md").write_text('''---
id: author/tool
name: Synthetic Tool
contributor: author
origin: true
genericSkillRef: tool
status: named
level: 4★
description: Explicitly synthetic rehearsal fixture
createdAt: '2025-01-01'
links:
  github: https://github.com/example/tool/blob/main/SKILL.md
evidence:
  - type: peer-review
    source: https://example.invalid/synthetic-review
    reviewers: 1
    grade: A
    sourceStartedAt: '2025-01-01T00:00:00Z'
    lastVerified: '2025-01-01T00:00:00Z'
timeline:
  - action: rank_up
    timestamp: '2025-01-01T00:00:00Z'
    previousValue: 3★
    newValue: 5★
---
\n## Installation\nSynthetic fixture only.\n''')
    tree = root / "skill-trees/author/skill-tree.json"
    tree.parent.mkdir(parents=True)
    tree.write_text(json.dumps({"userId": "author", "unlockedSkills": [{"skillId": "author/tool", "level": "4★", "unlockedAt": "2025-01-01T00:00:00Z", "levelHistory": [{"level": "5★", "achievedAt": "2025-01-01T00:00:00Z"}]}], "timeline": [{"skillId": "author/tool", "action": "rank_up", "timestamp": "2025-01-01T00:00:00Z", "previousValue": "3★", "newValue": "5★"}]}))


# Each of 11 corruption cases reruns the strict, real multi-surface oracle; measured
# end-to-end time is 122s on the isolated Cairo runtime, so keep a finite 180s budget.
@pytest.mark.timeout(180)
@pytest.mark.skipif(sys.platform != "linux", reason="requires Linux renameat2/procfs; feature fails closed elsewhere")
def test_real_bounded_builders_double_replay_and_surface_corruption(tmp_path, monkeypatch):
    # No model/network/full-corpus calls. Actual existing builders, two roots.
    source = tmp_path / "source"
    _fixture_source(source)
    manifests = []
    roots = []
    for name in ("first", "second"):
        root = tmp_path / name
        context = pc.create_context(source, root, UTC)
        shutil.copytree(source, root)
        pc.verify_copied_inputs(root, context)
        (root / "publication-context.json").write_text(json.dumps(context))
        env = {**os.environ, "PYTHONPATH": os.pathsep.join((str(root), str(root / "src"), str(root / "scripts"))),
               "PYTHONHASHSEED": "0", "PYTHONDONTWRITEBYTECODE": "1"}
        result = subprocess.run([sys.executable, "-c", DRIVER], cwd=root, env=env, capture_output=True, text=True)
        assert result.returncode == 0, result.stdout + result.stderr
        stages = json.loads((root / "publication-stages.json").read_text())
        # Run the semantic oracle once per complete build; this is not a stub.
        manifests.append(pc.stamp_outputs(root, context, stages))
        roots.append(root)
    assert manifests[0]["snapshotId"] == manifests[1]["snapshotId"]
    assert manifests[0]["artifacts"] == manifests[1]["artifacts"]
    for rel in manifests[0]["artifacts"]:
        assert (roots[0] / rel).read_bytes() == (roots[1] / rel).read_bytes(), rel
    root = roots[0]
    named = json.loads((root / "registry/named-skills.json").read_text())["buckets"]["tool"][0]
    assert named["level"] == "4★" and named["origin"] is True
    assert named["eligibilityProposal"]["status"] == "shadow"
    assert named["branch"] == "suite"
    assert "suiteComponents:" not in (root / "registry/named/author/tool.md").read_text()
    component = json.loads((root / "registry/named-skills.json").read_text())["buckets"]["component"][0]
    assert component["suiteRef"] == "author/tool"
    assert "suiteRef:" not in (root / "registry/named/author/component.md").read_text()
    assert named["apexGateStatus"]["sourceTenureDaysGte180AorS"] is True
    assert named["trustMagnitude"] < 25  # pinned dated freshness, not live clock
    assert "5★" in (root / "docs/u/author/index.html").read_text()
    # Reuse the same real generated fixture for per-surface semantic attacks.
    for rel, old, new in (
        ("docs/graph/named/index.json", '"origin": true', '"origin": false'),
        ("docs/graph/gaia.json", '"namedMaxLevel": "4★"', '"namedMaxLevel": "3★"'),
        ("docs/graph/ledger/data.json", '"currentStars": "4★"', '"currentStars": "3★"'),
        ("docs/api/v1/skills/author/tool.json", '"trustMagnitude":', '"wrongTM":'),
        ("docs/api/v1/skills/index.json", '"level": "4★"', '"level": "3★"'),
        ("docs/api/v1/contributors/author.json", '"level": "4★"', '"level": "3★"'),
        ("docs/api/v1/leaderboard.json", '"origin": true', '"origin": false'),
        ("docs/api/v1/search-index.json", '"trustMagnitude":', '"wrongTM":'),
        ("docs/u/author/index.html", '5★', '6★'),
        ("docs/badges/registry.json", '"rank": 4', '"rank": 3'),
        ("docs/badges/_assets/author/tool.svg", '4 stars', '3 stars'),
    ):
        path = root / rel
        before = path.read_text()
        assert old in before, rel
        path.write_text(before.replace(old, new))
        with pytest.raises(ValueError, match="mismatch"):
            pc._check_semantic_parity(root)
        path.write_text(before)
    assert pc.verify_outputs(root, manifests[0]["snapshotId"])


def test_arbor_skill_index_has_exactly_one_producer(tmp_path):
    # docs/graph/arbor/ is the Arbor projection's prefix, but the retrieval index
    # inside it is published by its own step and credited only to that step.
    index = "docs/graph/arbor/skill-index.json"
    identity = "docs/graph/arbor/identity.json"
    edges = "docs/graph/arbor/edges.json"
    for rel in (index, identity, edges):
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text("{}", encoding="utf-8")
    stages = {}
    for name in ("arbor-projection", "arbor-skill-index"):
        pc.begin_stage(name, tmp_path)
        stages[name] = pc.finish_stage(name, tmp_path)
    assert set(stages["arbor-projection"]["outputs"]) == {edges}
    assert set(stages["arbor-skill-index"]["outputs"]) == {index, identity}
    assert pc.stageProduces("arbor-skill-index", index) and not pc.stageProduces("arbor-projection", index)
    assert pc.stageProduces("arbor-skill-index", identity) and not pc.stageProduces("arbor-projection", identity)
    assert pc.stageProduces("arbor-projection", edges) and not pc.stageProduces("arbor-skill-index", edges)


def test_stage_records_crediting_the_index_to_the_projection_are_rejected():
    def record(name, rel):
        script = (pc.STAGE_SPECS.get(name) or pc.AUXILIARY_SPECS[name])[0]
        return {"status": "success", "outputs": {rel: "0" * 64},
                "executions": [{"generator": script, "status": "success", "candidateOutputs": {}}] if script else [],
                "freshWrites": list(pc.FRESH_OUTPUTS.get(name, ())), "changedOutputs": {}, "removedOutputs": []}

    def firstOutput(name):
        selector = pc.STAGE_SPECS[name][1][0]
        return selector + "x.json" if selector.endswith("/") else selector

    stages = {name: record(name, firstOutput(name)) for name in pc.STAGE_SPECS}
    stages["arbor-skill-index"] = record("arbor-skill-index", "docs/graph/arbor/skill-index.json")
    stages["arbor-projection"] = record("arbor-projection", "docs/graph/arbor/edges.json")
    pc._validate_stages(stages)  # each artifact credited to its one producer
    stages["arbor-projection"] = record("arbor-projection", "docs/graph/arbor/skill-index.json")
    with pytest.raises(ValueError, match="mixed generator output attribution"):
        pc._validate_stages(stages)

'use strict';

// The site's scoring settings (docs/js/tm-config.js) against the engine
// (src/gaia_cli/trustMagnitude.py) and the registry contract
// (registry/schema/meta.json). Any difference fails here (#2549).

const test = require('node:test');
const assert = require('node:assert/strict');
const { execFileSync } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const ROOT = path.join(__dirname, '..');
const NOW = '2026-12-24T00:00:00Z';

const sandbox = { window: {} };
vm.runInNewContext(fs.readFileSync(path.join(ROOT, 'docs/js/tm-config.js'), 'utf8'), sandbox);
const TM = sandbox.window.TM_CONFIG;
const contract = JSON.parse(fs.readFileSync(path.join(ROOT, 'registry/schema/meta.json'), 'utf8')).evidence;

// Values made inside the vm have other prototypes, so compare plain copies.
const plain = value => JSON.parse(JSON.stringify(value));
const typeIds = Object.keys(TM.TYPES);

const PYTHON = `
import datetime, json, sys
from gaia_cli import trustMagnitude as tm
from gaia_cli.benchmarkCatalog import loadBenchmarkCatalog
job = json.load(sys.stdin)
# validate=False: the CI job that runs this has no jsonschema package.
catalog = loadBenchmarkCatalog(".", validate=False)
now = datetime.datetime.fromisoformat(job["now"].replace("Z", "+00:00"))
yearAgo = {"lastVerified": (now - datetime.timedelta(days=365.25)).isoformat()}
types = {
    t: {
        "weight": weight,
        "cap": tm.TYPE_CAPS.get(t),
        "factors": tm._PLATEAU_CONFIG[t][0],
        "maxRows": tm._PLATEAU_CONFIG[t][1],
        "decay": round(1 - tm._freshnessFactor(yearAgo, t, now), 3),
        "inherit": tm.EVIDENCE_TYPE_LAYER_CONTRACT[t]["inheritMultiplier"],
    }
    for t, weight in tm.TYPE_WEIGHTS.items()
}
skill = {"id": "acme/demo", "genericSkillRef": "demo"}
print(json.dumps({
    "types": types,
    "aliases": dict(tm.TYPE_ALIASES),
    "selfProducible": sorted(tm.SELF_PRODUCIBLE_TYPES),
    "witnesses": sorted(tm.INDEPENDENT_S_WITNESS_TYPES),
    "suiteCap": tm.SUITE_COMPONENT_REPOSITORY_CAP,
    "grades": {"S": tm.GRADE_S_FLOOR, "A": tm.GRADE_A_FLOOR, "B": tm.GRADE_B_FLOOR, "C": tm.GRADE_C_FLOOR},
    "scores": [tm._finalRowScore(row, skill, None, evaluationAtUTC=now, benchmarkCatalog=catalog) for row in job["rows"]],
}))
`;

function engine(rows) {
  return JSON.parse(execFileSync('python3', ['-c', PYTHON], {
    cwd: ROOT,
    input: JSON.stringify({ now: NOW, rows }),
    env: { ...process.env, PYTHONPATH: 'src', PYTHONDONTWRITEBYTECODE: '1' },
    maxBuffer: 64 * 1024 * 1024,
  }).toString());
}

const named = row => ({ layer: 'named', ...row });
const inherited = row => ({ layer: 'generic', ...row });
const benchmark = {
  type: 'benchmark-result', benchmarkId: 'humaneval@v1.0', score: 40, percentile: 40, unit: 'percentile',
  provenance: 'reported', attestor: 'https://example.test/attestor',
};

const CASES = [
  ...[10, 11, 5000, 1e6, 1e9].map(stars => named({ type: 'github-stars-own', stars })),
  ...[9999, 10000, 5e5].map(externalStars => named({ type: 'proxy-containment', externalStars })),
  named({ type: 'verifier-attestation', verifiers: 3 }),
  ...[50, 900].map(citations => named({ type: 'arxiv', citations })),
  named({ type: 'peer-review', reviewers: 2 }),
  named({ type: 'peer-review', reviewers: 2, date: '2025-06-24' }),
  named({ type: 'peer-review', reviewers: 2, lastVerified: '2025-06-24' }),
  named({ type: 'repo-own', commits: 100, contributors: 2 }),
  named({ type: 'repo-own', commits: 9000, contributors: 40 }),
  named({ type: 'self-attestation' }),
  named({ type: 'fusion-recipe', origins: ['a', 'b'] }),
  named(benchmark),
  named({ ...benchmark, percentile: 95, lastVerified: '2026-06-24' }),
  // The cap comes before the creator and engagement factors, and each applies once.
  named({ type: 'social-signal', views: 999 }),
  named({ type: 'social-signal', views: 1e6, creatorMultiplier: 0.6, engagementRatio: 0.5 }),
  named({ type: 'social-signal', views: 1e12, creatorMultiplier: 1.2, engagementRatio: 1.5 }),
  named({ type: 'social-signal', views: 1e6, creatorMultiplier: 0 }),
  named({ type: 'social-signal', views: 50000, likes: 300, comments: 20 }),
  named({ type: 'social-signal', views: 1000, likes: 900, comments: 900 }),
  named({ type: 'social-signal', views: 50000, date: '2025-12-24' }),
  named({ type: 'social-signal', views: 50000, lastVerified: '2025-12-24' }),
  named({ type: 'social-signal', views: 50000, lastVerified: '2020-01-01' }),
  ...[57, 100, 101, 5000, 1e9].map(downloads => named({ type: 'npm-downloads', downloads })),
  ...[[0, 0], [1, 0], [2, 0], [70, 10], [-500, 200], [1e6, 1e6]].map(([likes, comments]) => named({ type: 'engagement', likes, comments })),
  named({ type: 'engagement', comments: 12 }),
  named({ type: 'engagement', likes: 70, comments: 10, lastVerified: '2024-12-24' }),
  inherited({ type: 'arxiv', citations: 200 }),
  inherited({ type: 'peer-review', reviewers: 2 }),
  inherited({ type: 'proxy-containment', externalStars: 50000 }),
  inherited({ type: 'social-signal', views: 1e6 }),
  inherited({ type: 'engagement', likes: 70, comments: 10 }),
  inherited(benchmark),
];

function publishedRows() {
  const index = JSON.parse(fs.readFileSync(path.join(ROOT, 'docs/graph/named/index.json'), 'utf8'));
  return Object.values(index.buckets).flat().flatMap(skill => (skill.evidence || []).map(row => named(row)));
}

function assertScores(rows, expected) {
  const wrong = [];
  rows.forEach((row, i) => {
    const site = TM.rowScore(row, Date.parse(NOW));
    // null (no score) and 0 both add nothing, so they count as the same.
    if (Math.abs((site || 0) - (expected[i] || 0)) > 1e-6) wrong.push({ row, site, engine: expected[i] });
  });
  assert.deepEqual(wrong.slice(0, 5), [], wrong.length + ' of ' + rows.length + ' rows differ');
}

test('the site and the engine describe the same evidence types with the same parameters', () => {
  const expected = engine([]);
  assert.deepEqual([...typeIds].sort(), Object.keys(expected.types).sort());
  for (const id of typeIds) {
    const site = TM.TYPES[id];
    assert.deepEqual(plain({
      weight: site.weight,
      cap: site.cap,
      factors: site.plateau.factors,
      maxRows: site.plateau.maxRows,
      decay: site.freshness ? site.freshness.decayPerYear : 0,
      inherit: site.inheritMultiplier == null ? null : site.inheritMultiplier,
    // The site writes the structural type's zero as a cap; the engine short-circuits it.
    }), id === 'fusion-recipe' ? { ...expected.types[id], cap: 0 } : expected.types[id], id);
  }
  // The pages also read the retired name 'github-stars'. The engine does not score it,
  // and the published-row test below would fail if a published row used it.
  assert.deepEqual(plain(TM.ALIASES), { ...expected.aliases, 'github-stars': 'github-stars-own' });
  assert.deepEqual([...TM.SELF_PRODUCIBLE].sort(), expected.selfProducible);
  assert.deepEqual([...TM.S_WITNESS_TYPES].sort(), expected.witnesses);
  assert.equal(TM.SUITE_COMPONENT_REPOSITORY_CAP, expected.suiteCap);
  assert.deepEqual(Object.fromEntries(TM.OVERALL_GRADES.map(g => [g.grade, g.floor])), expected.grades);
});

test('the site and the registry contract agree on weights, caps, ceilings and row grade floors', () => {
  assert.deepEqual([...typeIds].sort(), contract.types.map(t => t.id).sort());
  const rank = 'SABC';
  for (const published of contract.types) {
    const site = TM.TYPES[published.id];
    assert.equal(site.weight, published.weight, published.id + ' weight');
    assert.equal(site.cap, published.cap, published.id + ' cap');
    // No ceiling on the site means S, the top.
    assert.equal(site.gradeCeiling || 'S', published.gradeCeiling || 'S', published.id + ' ceiling');
    assert.equal(site.inheritMultiplier, published.inheritMultiplier, published.id + ' inherit multiplier');
    // The site leaves out floors above a type's ceiling, which no row can reach.
    const reachable = Object.entries(contract.perRowGradeThresholds[published.id] || {})
      .filter(([grade]) => rank.indexOf(grade) >= rank.indexOf(published.gradeCeiling || 'S'));
    assert.deepEqual(plain(site.gradeFloors), Object.fromEntries(reachable), published.id + ' floors');
  }
});

test('the site scores example rows as the engine does', () => {
  assertScores(CASES, engine(CASES).scores);
});

test('the site scores every published named-skill evidence row as the engine does', () => {
  const rows = publishedRows();
  assert.ok(rows.length > 0, 'the published index has no evidence rows');
  assertScores(rows, engine(rows).scores);
});

test('no page script keeps its own copy of the row arithmetic', () => {
  for (const file of ['skill-explorer.js', 'evidence-library.js']) {
    const source = fs.readFileSync(path.join(ROOT, 'docs/js', file), 'utf8');
    assert.match(source, /TM\.rowScore\(ev\)/, file);
    assert.doesNotMatch(source, /'peer-review': 0\.30/, file + ' inherit multipliers');
  }
});

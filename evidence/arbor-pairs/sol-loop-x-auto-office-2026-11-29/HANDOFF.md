# Arbor pair proposal: `t3dotgg/sol-loop` × `hikari9/auto-office` — handoff

**Issue:** [#2564](https://github.com/gaia-research/gaia-skill-tree/issues/2564) · **Research and evidence:** [gaia-research#346](https://github.com/gaia-research/gaia-research/pull/346) · **Status:** ready for review. Not merged. No merge, import, stamp or schema change is authorized by this PR.

## 1. What this PR does

It adds reviewable **drafts** that follow the existing edge contracts exactly, under `drafts/`:

| File | Contract | Check |
|---|---|---|
| `edge-declaration.json` | `gaia.arbor-edge-declaration/v1`, two claims (`conflicts`, `duplicates`) | `gaia dev arbor check`: passed |
| `edge-observation-office-default-vs-sol-reviewer.json` | `gaia.arbor-edge-observation/v1`, claim `sol-as-office-lane-reviewer-conflicts` | passed against a throwaway store holding the declaration |
| `edge-observation-office-alone-vs-office-then-sol-loop.json` | `gaia.arbor-edge-observation/v1`, claim `sol-loop-after-office-review-overlaps` | passed against a throwaway store holding the declaration |

Declaration digest (Arbor canonical form): `dc13f6b5220861fca6a440673159ddb39f62bdd17e00deee8160234cfc6959e9`. The drafts are pretty-printed for review; `gaia dev arbor import` writes the canonical form.

It does **not**: import anything into `registry/arbor/sources`, publish a pin, edit a canonical skill, touch a contract, write an interpretation, or add a Hell-Heaven record. No new schema was needed. Both observations are conclusion-free; their numbers are a control/treatment pair of single runs.

## 2. Evidence tiers

Declaration: source-declared (`expert-declared`), owners primary, drafting agent supporting, governance named separately. Observations: workstation smoke evidence (gaia-research B5), N=1 per arm, both arms' `environment` objects equal as the contract requires, arm differences stated in `definition`. Receipts cite files by `sha256` in gaia-research#346. Hidden-test, task and fixture hashes are the ones frozen in `scripts/arbor-pair-bench/protocol/artifacts.json` there.

## 3. Things the curator should know before anything is imported

1. **Sol Loop has no Arbor record or pin yet** (`t3dotgg/sol-loop`, registry file `sha256` `292a2a4c…3fdb`, link pinned to `tstack@11e37a7`, which is the commit tested). Importing the declaration would admit it. `registry/arbor/sources` is Verifier-guarded (`meta-guard.yml`); this PR deliberately touches only `evidence/`.
2. **Auto Office registry pin is stale for what was measured.** The record's link is `da6aa9a`; the benchmark ran `68f4278` (v3.31.23), 1,065 commits later. The edge pins the existing registry bytes (`5cfa2e04…4332`); the observation `definition` text says which release was run. A registry refresh is proposed, not done.
3. **Declaration-first order is not met in record time.** The hypotheses were pre-registered in the research repo before any trial (H1, H4 in `PROTOCOL.md`), but this declaration is dated after the observations. It is flagged here and in the declaration's `basis`; it is not backdated.
4. **Interpretations are curator acts.** Two are *proposed* below as text (both `inconclusive`). They were validated for shape in a throwaway store; there is no importable interpretation file in this PR. The `authority.actor` is a placeholder for whoever adopts them.
5. The fixtures have no headroom (the no-skill placebo already fixes the seeded defects), so the receipts cannot support more than `inconclusive`. A fixture with headroom and N≥3 is the next step.

### Proposed interpretation 1 (not importable; shape-checked)

```json
{
  "schema": "gaia.arbor-edge-interpretation/v1",
  "interpretationId": "arbor-pair.sol-loop-x-auto-office.interp-1",
  "interpretedAt": "2026-11-30T00:00:00Z",
  "pair": {
    "from": {
      "id": "hikari9/auto-office",
      "contentSha256": "5cfa2e0481aa319345709d480be2feaab1cde549baa1cb91cd758fba47764332"
    },
    "to": {
      "id": "t3dotgg/sol-loop",
      "contentSha256": "292a2a4c944f1ee8ce1c7cb5c04912e8a067254725562544f087193a2b163fdb"
    }
  },
  "target": {
    "declarationSha256": "dc13f6b5220861fca6a440673159ddb39f62bdd17e00deee8160234cfc6959e9",
    "claimId": "sol-as-office-lane-reviewer-conflicts"
  },
  "authority": {
    "actor": "PLACEHOLDER: the governed curator who adopts or rejects this proposal",
    "basis": "Proposed by Claude Sonnet 5.5 (agent) from the receipts named in observationSources; not an interpretation until a curator with authority imports it."
  },
  "support": "inconclusive",
  "rationale": "One run per arm on a fixture where a no-skill baseline already fixes every seeded defect. The treatment arm escalated a lane to the human after 7 review dispatches while the control approved in 3, which is the direction the claim predicts, but a single run cannot be separated from orchestrator and reviewer variance and the Haiku fallback reviewed part of the treatment. Recommend inconclusive; a qualified or confirmed reading needs repeats on a fixture with headroom.",
  "observationSources": [
    "66a2825c8997eafbf6d832175ebf54c6c0005a6d1578cf50a85276a5e4ed80e0"
  ]
}
```

### Proposed interpretation 2 (not importable; shape-checked)

```json
{
  "schema": "gaia.arbor-edge-interpretation/v1",
  "interpretationId": "arbor-pair.sol-loop-x-auto-office.interp-2",
  "interpretedAt": "2026-11-30T00:00:00Z",
  "pair": {
    "from": {
      "id": "hikari9/auto-office",
      "contentSha256": "5cfa2e0481aa319345709d480be2feaab1cde549baa1cb91cd758fba47764332"
    },
    "to": {
      "id": "t3dotgg/sol-loop",
      "contentSha256": "292a2a4c944f1ee8ce1c7cb5c04912e8a067254725562544f087193a2b163fdb"
    }
  },
  "target": {
    "declarationSha256": "dc13f6b5220861fca6a440673159ddb39f62bdd17e00deee8160234cfc6959e9",
    "claimId": "sol-loop-after-office-review-overlaps"
  },
  "authority": {
    "actor": "PLACEHOLDER: the governed curator who adopts or rejects this proposal",
    "basis": "Proposed by Claude Sonnet 5.5 (agent) from the receipts named in observationSources; not an interpretation until a curator with authority imports it."
  },
  "support": "inconclusive",
  "rationale": "Sol Loop ran 3 rounds after Office approved and fixed no spec-required defect Office had left, but Office left none: the fixture had no headroom, so the claim's falsifier could not be exercised. Recommend inconclusive.",
  "observationSources": [
    "0631723f2d7ef85e40ea13b9e4f0df8897325a361661825f7e99af0aca3d4457"
  ]
}
```

(The `observationSources` digests are those of the two draft observations in canonical form.)

## 4. Skill Heaven implications (documented here; no Skill Heaven issue opened)

- **Composition.** Two independent convergence loops over one diff each keep their own authority; neither can tell the other it is done. A door or summon surface that composes review skills should pick one owner per finding and one retry budget, not stack loops by default.
- **Activation.** A plugin skill marked manual-only is invoked by a typed slash command; text delivered as a paste never triggers it (cost two trials). Activation surfaces cannot assume a pasted prompt invokes a command.
- **Execution permissions.** Under a don't-ask allowlist, compound shell and out-of-project reads are denied and a well-behaved skill stops. A skill that needs shell patterns should declare them; bypass modes were blocked by the harness classifier.
- **Scoping.** Auto Office's launcher exports only `OFFICE_*` and `PATH`, so a scoped `CODEX_HOME` never reached its Codex sessions. Clean-sandbox (B5) runs of any door must read the child process's own environment, not trust the parent's.
- **Telemetry.** Review rounds, APPROVED verdicts and exit codes are not outcomes. Office's economics collection is off by default (`unknown`, not 0); tokens here were rebuilt from transcripts and rollouts.

**Why no Skill Heaven issue:** none of the friction observed was in the Skill Heaven plugin, `/summon`, or the Skills API; it was in the two skills under test and in the harness. The implications above are for whoever designs those surfaces.

## 5. Observations about a third party's tool (drafted, not filed)

Auto Office is the user's brother's repository and is licensed Proprietary; nothing from it is copied here. Candidate upstream notes for its owner, to send only if wanted: the same `office doctor` output made one orchestrator proceed and another stop and ask; `preferred_seed` is advisory and the router chose a Haiku reviewer; the launcher drops `CODEX_HOME`; a `--no-prs` local run ends with a "push and open a PR" next step and no local-only close path.

## 6. Reusable workflow

The three drafts here are the template for the next pair; the step-by-step runbook (acquisition, pins, preflight, isolation, calibration, pre-registration, execution, evidence, interpretation, human governance, and the pitfalls that voided four trials) is `content/reports/arbor-pair-bench/skill-pair-runbook.md` in gaia-research#346.

## 7. For the founder

Decide: whether to admit the edge declaration (Verifier action), whether to adopt either proposed interpretation, whether to refresh the Auto Office registry pin, and whether to send the third-party notes. Nothing needs a decision to keep this PR open.

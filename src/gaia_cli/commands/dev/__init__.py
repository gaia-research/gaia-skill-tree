import sys
import argparse
from gaia_cli.commands.base import Command

from gaia_cli.commands.dev.helpers import (
    _run_docs_build,
    _add_build_flags,
    _add_restamp_flag,
    _confirm_destructive,
    _replace_section,
    _GENERATED_PREFIXES,
    _GENERATED_SUFFIXES,
    _GENERATED_EXACT,
    _VERSION_FILES,
    _get_contributor,
    _is_verifier,
    _parse_md,
    _write_md,
    _find_named_file,
    _update_named_skill_ref,
    _is_generated,
    _parse_named_frontmatter,
)
from gaia_cli.commands.dev.list import meta_list_command
from gaia_cli.commands.dev.verify import (
    meta_verify_command,
    _loadSkillForVerification,
    meta_verify_tier_command,
)
from gaia_cli.commands.dev.merge import (
    meta_merge_command,
    meta_split_command,
)
from gaia_cli.commands.dev.rename import meta_rename_command
from gaia_cli.commands.dev.calibrate import (
    meta_calibrate_command,
    calibrate_evidence_grades_command,
    calibrate_trust_magnitude_command,
)
from gaia_cli.commands.dev.audit import (
    meta_audit_command,
    meta_diff_command,
)
from gaia_cli.commands.dev.timeline import meta_timeline_command
from gaia_cli.commands.dev.named import meta_update_named_command
from gaia_cli.commands.dev.evidence import (
    meta_evidence_command,
    meta_rm_evidence_command,
)
from gaia_cli.commands.dev.build import (
    meta_build_command,
    meta_add_command,
    meta_remove_command,
    meta_link_command,
    meta_reclassify_command,
)


DEV_USAGE = """\
Registry development commands (requires Verifier authorization):

  gaia dev list [--generic] [--named] [--description] [--json]
  gaia dev audit <skill_id>
  gaia dev diff [ref] [--base <ref>]
  gaia dev prefill <candidate_id> --name ... --description ... --url ... [--vector <file>] [--allow-stale]
  gaia dev assess <packet_path> [--output <path>] [--jev {off,offline,live}] [--state-dir <dir>]
  gaia dev ratify <packet_path> --decision {MAP,NEW_GENERIC} --generic-id ... \\
           [--generic-name ...] [--generic-description ...] [--generic-type {basic,fusion}] \\
           [--prereqs a,b,c] --contributor ... --skill-name ... [--skill-file-url ...] \\
           --assessment <path> --reviewed-by <user> --approval-ref <ref> --reason <reason> \\
           --acknowledge-human-review
  gaia dev embed [--model <model>] [--force] [--check] [--output <path>]
  gaia dev add <name> [--type <type>] [--description <desc>] [--named]
  gaia dev merge <target> <source1> [source2...] [--named] [--yes]
  gaia dev split <source> <target1> <target2>... [--yes]
  gaia dev rename <old_id> <new_id> [--notes TEXT] [--keep-name] [--with-suite]
  gaia dev lineage <skill_id> --repo <owner/repo> --predecessor <owner/repo> \\
           --reachable-at YYYY-MM-DD --reachability-ref <receipt> --approval-ref <ruling>
  gaia dev oneshot plan <sources...> [--candidates FILE] [--apply]   # issue-first run (RFC #2723)
  gaia dev oneshot steward-plan --campaign SLUG [--issue N] [--apply]  # Steward campaign (ADR-0001)
  gaia dev oneshot decide|forecast|grant|branch|step|trailers|review-marker|design-marker|merge-check|status ...
  gaia dev oneshot land <PR> [--apply]                     # merge a PR the main-branch gate authorizes
  gaia dev calibrate <skill_id> <level>
  gaia dev rm <skill_id> [--with-support] [--yes]
  gaia dev link <target> <prereqs> [--reset]
  gaia dev reclassify <skill_id> <new_type>
  gaia dev update-named <skill_id> [--status <status>] [--generic-ref <ref>]
  gaia dev evidence <skillId> <source> [--type <type>] [--trust <number>] [--evaluator <user>]
  gaia dev rm-evidence <skill_id> (--index N | --source URL) [--yes]
  gaia dev timeline <skill_id> --action <action> --notes <notes> [--user <username>]
  gaia dev timeline-resort <contributor/skill_id> [--dry-run]
  gaia dev fuse <generic_id> [--name ...] [--prereqs a,b,c] \\
                [--named-capstone contributor/slug] [--suite-components a,b,c]
  gaia dev build
  gaia dev verify <skill_id>
  gaia dev arbor import <record.json>
  gaia dev arbor replay
  gaia dev arbor pin <skill_id> [--content-sha256 HEX] [--from-git REV]
  gaia dev arbor observe-instruction <skill_id> --content-sha256 HEX --commit SHA [--expect-sha256 HEX]
  gaia dev arbor upstream-check --record
  gaia dev support migrate <named_id> --supports a,b [--pin URL] --reason ... [--yes]
  gaia dev support add <piece_id> --name ... --supports a,b --pin URL --reason ... [--yes]
  gaia dev support rm <piece_id> --reason ... [--yes]

Read-only (no Verifier required):
  gaia dev list
  gaia dev audit <skill_id>
  gaia dev diff [ref]
  gaia dev validate [--intake] [--meta-sync] [--allow-missing-index]
  gaia dev arbor check [record.json]
  gaia dev arbor status [--json] [--subject <skill id>]
  gaia dev arbor lint <record.json> [--json] [--strict]
  gaia dev arbor upstream-check          # report-only; network
  gaia dev support list [--target <named_id>] [--json]
  gaia dev frontier match --lead <lead.json> [--top N] [--repo-root <dir>]
  gaia dev frontier dedupe --lead <lead.json> [--repo-root <dir>] [--fail-on-duplicate]
  gaia dev frontier meta-validate --record <record.json> --receipt <receipt.json> [--request <request.json>] [--artifact-root <dir>]
  gaia dev test <suite>

Challenge admission (mutating; Verifier authorization, checked by the verb):
  gaia dev challenge build-request --case <id> --verifier <login> --builder <id> --notice-ref <https-url> [...]
  gaia dev challenge admit --case <id>

Evidence note: typed magnitude inputs drive per-row Evidence Grade. --trust is
the backward-compatible fallback row trustNumber input when no typed
artifact_score is available; its aggregate grade floors are S>=250, A>=100,
B>=50, C>=20, with values below 20 ungraded.
"""

class DevCommand(Command):
    name = "dev"
    help = "Registry development and maintenance (requires writable registry)"
    epilog = DEV_USAGE
    formatter_class = argparse.RawDescriptionHelpFormatter

    def configure(self, parser: argparse.ArgumentParser) -> None:
        dev_sub = parser.add_subparsers(dest="dev_command")
        from gaia_cli.commands.dev.canonicalCmd import configureCanonical
        configureCanonical(dev_sub.add_parser("canonical", help="Guarded canonical decision planning, validation and recovery"))

        from gaia_cli.commands.dev.challengeCmd import configureChallenge
        configureChallenge(dev_sub.add_parser("challenge", help="Bind a Frontier case bundle into an admission request; attempt admission (held unless the issuer receipt verifies)"))

        from gaia_cli.commands.dev.frontierCmd import configureFrontier
        configureFrontier(dev_sub.add_parser("frontier", help="Advisory registry match and ledger dedupe for challenger leads (read-only)"))

        from gaia_cli.commands.dev.lineageCmd import configureLineage
        configureLineage(dev_sub.add_parser("lineage", help="Declare or withdraw a founder-approved repository lineage (rename/successor) on a named skill or suite"))

        from gaia_cli.commands.dev.oneshotCmd import configureOneshot
        configureOneshot(dev_sub.add_parser("oneshot", help="Issue-first one-shot run: plan, steward-plan, grant, merge-check, land (RFC #2723)"))

        dev_list = dev_sub.add_parser(
            "list", help="List skills in the registry with filtering"
        )
        dev_list.add_argument(
            "--generic", action="store_true", help="Include generic (canonical) skills"
        )
        dev_list.add_argument("--named", action="store_true", help="Include named skills")
        dev_list.add_argument(
            "--description", action="store_true", help="Include skill descriptions"
        )
        dev_list.add_argument("--level", action="store_true", help="Include skill level")
        dev_list.add_argument(
            "--evidence", action="store_true", help="Include evidence count (generic only)"
        )
        dev_list.add_argument(
            "--contributor",
            action="store_true",
            help="Include contributor name (named only)",
        )
        dev_list.add_argument("--json", action="store_true", help="Output in JSON format")
        dev_list.add_argument(
            "--extra", action="append", help="Include extra schema fields in output"
        )

        dev_prefill = dev_sub.add_parser(
            "prefill",
            help="Build a prefilled discovery-packet-v2 for a candidate (embedding-similarity mapping)",
        )
        dev_prefill.add_argument("candidate_id", help="Candidate id (e.g. contributor/slug)")
        dev_prefill.add_argument("--name", required=True, help="Candidate skill name")
        dev_prefill.add_argument(
            "--description", required=True, help="Candidate skill description"
        )
        dev_prefill.add_argument(
            "--url", required=True, help="Canonical source URL of the candidate"
        )
        dev_prefill.add_argument(
            "--source-lane",
            choices=("marketplace", "source-repository", "github-topic"),
            default="source-repository",
            help="Source lane the candidate was discovered in",
        )
        dev_prefill.add_argument(
            "--suite-role",
            choices=("component", "capstone"),
            help="Mark this packet as part of a suite fan-out",
        )
        dev_prefill.add_argument(
            "--suite-id", help="Shared suite id linking a fan-out (required with --suite-role)"
        )
        dev_prefill.add_argument(
            "--component-ids",
            help="Comma-separated component candidate ids (capstone packets)",
        )
        dev_prefill.add_argument(
            "--vector",
            help="Path to precomputed query vector JSON file",
        )
        dev_prefill.add_argument(
            "--allow-stale",
            action="store_true",
            default=False,
            help="Allow using stale embeddings artifact for prefill with visible warning",
        )
        dev_prefill.add_argument(
            "--json", "--stdout", dest="json", action="store_true",
            help="Print the packet to stdout instead of writing to disk",
        )

        dev_assess = dev_sub.add_parser(
            "assess",
            help="Evaluate a discovery packet against curation principles and produce an advisory receipt",
        )
        dev_assess.add_argument(
            "packet_path", help="Path to the discovery packet JSON file"
        )
        dev_assess.add_argument(
            "--output",
            help="Output path for assessment receipt (default: generated-output/curation/<candidate>.assessment.json)",
        )
        dev_assess.add_argument(
            "--jev",
            choices=("off", "offline", "live"),
            default="off",
            help="Use Jev or not: live = use Jev; off (default) = normal route; offline = cached answers only",
        )
        dev_assess.add_argument(
            "--state-dir",
            default=".gaia/jev",
            help="State directory for Jev cache, lock, and usage ledger (default: .gaia/jev)",
        )

        dev_ratify = dev_sub.add_parser(
            "ratify",
            help="L4 ratification — append l4Resolution to a deferred+mapped packet",
        )
        dev_ratify.add_argument(
            "packet_path", help="Path to the discovery packet JSON file"
        )
        dev_ratify.add_argument(
            "--decision",
            choices=("MAP", "NEW_GENERIC"),
            required=True,
            help="Ratification decision: MAP to existing generic or NEW_GENERIC",
        )
        dev_ratify.add_argument(
            "--generic-id",
            required=True,
            help="Vendor-neutral generic skill id (kebab-case)",
        )
        dev_ratify.add_argument(
            "--generic-name",
            required=False,
            default=None,
            help="Generic skill name (optional for MAP, resolved from live registry node; required for NEW_GENERIC)",
        )
        dev_ratify.add_argument(
            "--generic-description",
            required=False,
            default=None,
            help="Generic skill description (optional for MAP, resolved from live registry node; required for NEW_GENERIC)",
        )
        dev_ratify.add_argument(
            "--generic-type",
            choices=("basic", "fusion"),
            required=False,
            default=None,
            help="Generic skill type (optional for MAP, resolved from live registry node; required for NEW_GENERIC)",
        )
        dev_ratify.add_argument(
            "--prereqs",
            help="Comma-separated prerequisites (fusion skills only; resolved from live node for MAP if omitted)",
        )
        dev_ratify.add_argument(
            "--contributor",
            required=True,
            help="Named skill contributor handle; must be lowercase; mixed-case input is rejected",
        )
        dev_ratify.add_argument(
            "--skill-name",
            required=True,
            help="Named skill name (kebab-case)",
        )
        dev_ratify.add_argument(
            "--skill-file-url",
            required=False,
            default=None,
            help="GitHub blob URL to the upstream SKILL.md (defaults to packet source canonicalUrl)",
        )
        dev_ratify.add_argument(
            "--assessment",
            required=True,
            help="Path to principles assessment receipt JSON",
        )
        dev_ratify.add_argument(
            "--reviewed-by",
            required=True,
            help="Identifier or handle of the human reviewer",
        )
        dev_ratify.add_argument(
            "--approval-ref",
            required=True,
            help="Approval reference (issue, PR URL, or decision reference)",
        )
        dev_ratify.add_argument(
            "--reason",
            required=True,
            help="Rationale for ratification",
        )
        dev_ratify.add_argument(
            "--authorization-envelope", metavar="PATH",
            help="External authorization carrier; never trusted without independent verification (currently pending protected human ceremony)",
        )
        dev_ratify.add_argument(
            "--acknowledge-human-review",
            action="store_true",
            default=False,
            help="Explicitly acknowledge that a human reviewed the candidate and assessment",
        )

        dev_embed = dev_sub.add_parser(
            "embed",
            help="Generate skill embeddings into registry/embeddings.json",
        )
        dev_embed.add_argument(
            "--model",
            help="Retrieval model identifier or alias",
        )
        dev_embed.add_argument(
            "--force",
            action="store_true",
            default=False,
            help="Force regeneration of embeddings even if artifact is fresh",
        )
        dev_embed.add_argument(
            "--check",
            action="store_true",
            default=False,
            help="Check freshness and validity of embeddings artifact without regenerating",
        )
        dev_embed.add_argument(
            "--output",
            help="Custom output file path for embeddings JSON",
        )

        dev_evidence_seed = dev_sub.add_parser(
            "evidence-seed",
            help=(
                "Emit the evidence-seed for an L4-approved skill: a per-type "
                "artifact under evidence/seeds/ + collector rows (RFC2 Gap C)"
            ),
        )
        dev_evidence_seed.add_argument(
            "skill_id", help="Skill id the seed rows belong to"
        )
        dev_evidence_seed.add_argument(
            "--source",
            action="append",
            default=[],
            dest="sources",
            metavar="URL:TYPE[:SCOPE]",
            help=(
                "Raw source, repeatable. Format 'url::type' or 'url::type::scope' "
                "(:: separator; scope one of standalone|suite-component|suite-wide). "
                "type is a meta.json evidence type id (repo-own, benchmark-result, "
                "arxiv, peer-review, social-signal, ...). NO star/grade/tier."
            ),
        )
        dev_evidence_seed.add_argument(
            "--scope",
            choices=("standalone", "suite-component", "suite-wide"),
            default="standalone",
            help="Default attribution scope for sources without an explicit scope",
        )
        dev_evidence_seed.add_argument(
            "--no-collectors",
            action="store_true",
            help="Write only the standalone seed artifact; skip the collector dual-write",
        )

        dev_provenance = dev_sub.add_parser(
            "provenance",
            help=(
                "Write the provenance sidecar ledger for an ingested skill: "
                "registry/provenance/<skill-id>.json back-linking the node to "
                "its discovery packet / intake batch / intake issue / crawler "
                "origin / evidence seed (RFC3 §3.1)"
            ),
        )
        dev_provenance.add_argument(
            "skill_id", help="Skill id the ledger belongs to"
        )
        dev_provenance.add_argument(
            "--from-packet",
            dest="from_packet",
            help=(
                "Path to the discovery packet; its source block is lifted into "
                "crawlerOrigin and its path into discoveryPacket (unless overridden)"
            ),
        )
        dev_provenance.add_argument(
            "--generic-ref",
            dest="generic_ref",
            help="Generic skill id this named skill points at (genericSkillRef)",
        )
        dev_provenance.add_argument(
            "--discovery-packet",
            dest="discovery_packet",
            help="Repo-relative path to the discovery packet",
        )
        dev_provenance.add_argument(
            "--intake-batch",
            dest="intake_batch",
            help="Repo-relative path to the intake batch",
        )
        dev_provenance.add_argument(
            "--intake-issue",
            dest="intake_issue",
            help="URL of the GitHub intake issue",
        )
        dev_provenance.add_argument(
            "--evidence-seed",
            dest="evidence_seed",
            help="Path to the RFC2 evidence-seed artifact",
        )
        dev_provenance.add_argument(
            "--ingested-at",
            dest="ingested_at",
            help="ISO 8601 date-time the skill was ingested",
        )
        dev_provenance.add_argument(
            "--status",
            default="ingested",
            choices=(
                "discovered",
                "review-ready",
                "intake-open",
                "evidence-seeded",
                "in-appraisal",
                "ingested",
                "deferred",
                "rejected",
            ),
            help="Pipeline-position status (RFC3 §3.4 ladder). Defaults to ingested.",
        )
        dev_provenance.add_argument(
            "--stage-event",
            dest="stage_event",
            choices=("discovered", "intake_opened"),
            help=(
                "Append a pre-ingest stage event to the ledger timeline (RFC3 "
                "§3.2). gaia dev timeline cannot target pre-ingest stages (no "
                "node/tree yet), so the ledger event log is the sanctioned home."
            ),
        )
        dev_provenance.add_argument(
            "--notes",
            help="Human-readable context for the stage event",
        )
        dev_provenance.add_argument(
            "--timestamp",
            help="ISO 8601 date-time for the stage event (defaults to now)",
        )

        from gaia_cli.commands.dev.supportCmd import addSupportParser
        addSupportParser(dev_sub)

        dev_arbor = dev_sub.add_parser(
            "arbor",
            help="Import, validate, and replay declaration-first Arbor sidecar records",
        )
        arbor_sub = dev_arbor.add_subparsers(dest="arbor_command")
        arbor_import = arbor_sub.add_parser(
            "import",
            help=(
                "Validate and immutably import an Arbor declaration, observation, "
                "interpretation, or HH provenance record"
            ),
        )
        arbor_import.add_argument("input", help="Path to a declaration or receipt JSON file")
        arbor_check = arbor_sub.add_parser(
            "check", help="Validate one record or the complete Arbor source/profile store"
        )
        arbor_check.add_argument(
            "input", nargs="?", help="Optional record path; omit to check the complete store"
        )
        arbor_check.add_argument(
            "--require-history",
            action="store_true",
            help="Fail unless every historical pin can be re-derived from full git history (CI)",
        )
        arbor_sub.add_parser(
            "replay", help="Recompute generated Arbor profiles from immutable sources"
        )
        arbor_pin = arbor_sub.add_parser(
            "pin",
            help=(
                "Publish the behavioural identity pin for a subject's current canonical "
                "bytes, or for a verified historical blob (--from-git)"
            ),
        )
        arbor_pin.add_argument("skill_id")
        arbor_pin.add_argument(
            "--content-sha256", help="Require the pinned bytes to hash to this value"
        )
        arbor_pin.add_argument(
            "--from-git", metavar="REV", help="Read the canonical record from this git revision"
        )
        arbor_observe = arbor_sub.add_parser(
            "observe-instruction",
            help=(
                "Fetch and record the baseline upstream instruction bytes a subject's "
                "declarations were read from (network)"
            ),
        )
        arbor_observe.add_argument("skill_id")
        arbor_observe.add_argument("--content-sha256", required=True)
        arbor_observe.add_argument("--commit", required=True, help="Exact upstream commit read")
        arbor_observe.add_argument(
            "--expect-sha256",
            required=True,
            help="The sha256 a claim cites for these bytes; the fetch must match it",
        )
        arbor_upstream = arbor_sub.add_parser(
            "upstream-check",
            help=(
                "Compare each observed baseline with what its mutable link serves now "
                "(network; report-only unless --record)"
            ),
        )
        arbor_upstream.add_argument(
            "--record",
            action="store_true",
            help="Record drift as immutable observations (makes the subject inapplicable)",
        )
        arbor_status = arbor_sub.add_parser(
            "status",
            help="Read-only summary of what the Arbor ledger knows (not operator-gated)",
        )
        arbor_status.add_argument("--json", action="store_true", help="Print one JSON object")
        arbor_status.add_argument(
            "--subject", help="Limit the sections to one skill id and list everything known about it"
        )
        arbor_lint = arbor_sub.add_parser(
            "lint",
            help="Read-only contract check plus advisory warnings for one record (never writes)",
        )
        arbor_lint.add_argument("input", help="Path to a record JSON file")
        arbor_lint.add_argument("--json", action="store_true", help="Print one JSON object")
        arbor_lint.add_argument(
            "--strict", action="store_true", help="Exit 1 when there are warnings, not only errors"
        )

        dev_merge = dev_sub.add_parser(
            "merge", help="Merge one or more skills into a target skill"
        )
        dev_merge.add_argument("target", help="Target skill ID to merge into")
        dev_merge.add_argument("sources", nargs="+", help="Source skill IDs to merge from")
        dev_merge.add_argument(
            "--named",
            action="store_true",
            help="Also merge named implementation references",
        )
        dev_merge.add_argument(
            "--yes", "-y", "--y", action="store_true", help="Skip confirmation prompt"
        )
        _add_build_flags(dev_merge, "merging")

        dev_split = dev_sub.add_parser(
            "split", help="Split a skill into multiple new skills"
        )
        dev_split.add_argument("source", help="Source skill ID to split")
        dev_split.add_argument("targets", nargs="+", help="Target skill IDs to create")
        dev_split.add_argument(
            "--yes", "-y", "--y", action="store_true", help="Skip confirmation prompt"
        )
        _add_build_flags(dev_split, "splitting")

        dev_rename = dev_sub.add_parser(
            "rename", help="Rename a skill and update all references"
        )
        dev_rename.add_argument("old_id", help="Original skill ID")
        dev_rename.add_argument("new_id", help="New skill ID")
        dev_rename.add_argument(
            "--notes",
            help="Rationale written into the rename timeline event",
        )
        dev_rename.add_argument(
            "--keep-name",
            action="store_true",
            help="Named skills: keep the existing name/title even when the slug changes",
        )
        dev_rename.add_argument(
            "--with-suite",
            action="store_true",
            help=(
                "Named suite capstones: also move every same-namespace suite component to the new "
                "contributor (each keeps its slug), with the suite manifest"
            ),
        )
        _add_build_flags(dev_rename, "renaming")

        dev_verify = dev_sub.add_parser(
            "verify", help="Verify or dispute a skill's evidence"
        )
        dev_verify.add_argument("skill_id", help="Skill ID to verify")
        dev_verify.add_argument(
            "--index", type=int, required=True, help="Index of the evidence entry to verify"
        )
        dev_verify.add_argument(
            "--dispute",
            action="store_true",
            help="Mark evidence as disputed instead of verified",
        )
        dev_verify.add_argument(
            "--notes", help="Optional notes about the verification/dispute"
        )
        dev_verify.add_argument("--source", help="URL to the verification discussion or PR")
        _add_build_flags(dev_verify, "verification")

        dev_verify_tier = dev_sub.add_parser(
            "verify-tier",
            help="Recompute and persist a skill's verification tier (community/benchmark/security/enterprise)",
        )
        dev_verify_tier.add_argument(
            "skill_id", help="Skill ID (generic ref or contributor/named) to evaluate"
        )

        dev_calibrate = dev_sub.add_parser("calibrate", help="Update the level of a skill")
        dev_calibrate.add_argument("skill_id", help="Skill ID to calibrate")
        dev_calibrate.add_argument("level", help="New level (e.g. 3★)")
        _add_build_flags(dev_calibrate, "calibrating")

        dev_calibrate_ev = dev_sub.add_parser(
            "calibrate-evidence-grades",
            help="Backfill per-row evidence grade fields from per-type artifact_score thresholds (Issue #761)",
        )
        dev_calibrate_ev.add_argument(
            "--dry-run", action="store_true", help="Show what would change without writing"
        )
        dev_calibrate_ev.add_argument(
            "--skill", help="Only process this skill ID (generic ref or contributor/name)"
        )
        dev_calibrate_ev.add_argument(
            "--scope",
            choices=("all", "generic", "named"),
            default="all",
            help="Limit scope to generic nodes, named .md files, or both (default: all)",
        )
        _add_build_flags(dev_calibrate_ev, "backfill")
        dev_calibrate_ev.add_argument(
            "--yes", "-y", action="store_true", help="Skip confirmation prompt"
        )

        dev_calibrate_tm = dev_sub.add_parser(
            "calibrate-trust-magnitude",
            help="Refresh cached trustMagnitude/overallTrustGrade/trustMagnitudeInputHash "
                 "frontmatter fields from the canonical computeTrustMagnitude pipeline (Issue #1600)",
        )
        dev_calibrate_tm.add_argument(
            "--skill", action="append", metavar="CONTRIBUTOR/SKILL-ID",
            help="Named skill to refresh (repeatable, e.g. --skill mattpocock/skills --skill mattpocock/engineering)",
        )
        dev_calibrate_tm.add_argument(
            "--all", action="store_true",
            help="Refresh every named skill in the registry (mutually exclusive with --skill)",
        )
        dev_calibrate_tm.add_argument(
            "--dry-run", action="store_true", help="Show old -> new TM/grade without writing"
        )
        dev_calibrate_tm.add_argument(
            "--refresh-apex", action="store_true",
            help="Also recompute and write the cached apexGateStatus frontmatter "
                 "(same predicate logic as the named-index generator); logged to the timeline",
        )
        dev_calibrate_tm.add_argument(
            "--recomputation-only", action="store_true", dest="recomputation_only",
            help="Refresh only stamps that already exist and only where the computed grade still "
                 "agrees with the stored star level (a pure recomputation, #1642). Skills whose grade "
                 "disagrees with their level are HELD and left unchanged; no star level is ever written. "
                 "Use with --all as the periodic backstop for stale stamps.",
        )
        _add_build_flags(dev_calibrate_tm, "recalibrating")
        dev_calibrate_tm.add_argument(
            "--yes", "-y", action="store_true", help="Skip confirmation prompt"
        )

        dev_add = dev_sub.add_parser("add", help="Add a new skill to the registry")
        dev_add.add_argument("name", help="Human-readable name of the skill")
        dev_add.add_argument(
            "--id", help="Explicit ID for the skill (defaults to slugified name)"
        )
        dev_add.add_argument(
            "--type",
            choices=("basic", "fusion"),
            default="basic",
            help="Structural type of the starless node: 'basic' (0 prerequisites) "
                 "or 'fusion' (>=1 prerequisite). Default: basic. (Yggdrasil II)",
        )
        dev_add.add_argument("--description", help="Skill description")
        dev_add.add_argument(
            "--named", action="store_true", help="Add as a named skill instead of generic"
        )
        dev_add.add_argument(
            "--contributor", help="Lowercase contributor handle for named skill (default: gaiabot); mixed-case input is rejected"
        )
        dev_add.add_argument(
            "--generic-ref", help="Generic skill reference for named skill"
        )
        dev_add.add_argument(
            "--status",
            help="Initial status (default: named for named skills, provisional for generic)",
        )
        dev_add.add_argument("--title", help="Display title (lore title) for named skills")
        dev_add.add_argument(
            "--level", help="Initial level (default: 2★ for named, 1★ for generic)"
        )
        dev_add.add_argument(
            "--extra-fields", help="JSON string of additional schema fields"
        )
        _add_build_flags(dev_add, "adding")

        dev_rm = dev_sub.add_parser(
            "rm",
            help="Remove a skill from the registry (generic node, or named "
                 "skill given a contributor/slug ID)",
        )
        dev_rm.add_argument("skill_id", help="Skill ID to remove")
        dev_rm.add_argument(
            "--reason",
            help="Named-skill removal only: human-readable reason logged to "
                 "the parent suite's timeline (e.g. upstream CHANGELOG note).",
        )
        _add_build_flags(dev_rm, "removing")
        dev_rm.add_argument(
            "--yes", "-y", "--y", action="store_true", help="Skip confirmation prompt"
        )
        dev_rm.add_argument(
            "--with-support",
            action="store_true",
            help="Named-skill removal only: also remove support pieces whose only "
                 "supported skill is this one (otherwise the removal is refused)",
        )

        dev_link = dev_sub.add_parser("link", help="Link skills by adding prerequisites")
        dev_link.add_argument(
            "target", help="Target skill ID that receives the prerequisites"
        )
        dev_link.add_argument(
            "prereqs", help="Comma-separated list of prerequisite skill IDs"
        )
        dev_link.add_argument(
            "--reset",
            action="store_true",
            help="Overwrite existing prerequisites instead of appending",
        )
        _add_build_flags(dev_link, "linking")

        dev_reclassify = dev_sub.add_parser(
            "reclassify", help="Change the type of a generic skill"
        )
        dev_reclassify.add_argument("skill_id", help="Generic skill ID to reclassify")
        dev_reclassify.add_argument(
            "new_type",
            choices=("basic", "fusion"),
            help="New structural type: 'basic' (0 prerequisites) or 'fusion' "
                 "(>=1 prerequisite). (Yggdrasil II)",
        )
        _add_build_flags(dev_reclassify, "reclassifying")

        dev_update_named = dev_sub.add_parser(
            "update-named", help="Update frontmatter properties of a named skill"
        )
        dev_update_named.add_argument("skill_id", help="Named skill ID (e.g. author/skill)")
        dev_update_named.add_argument("--status", help="New status (e.g. awakened, named)")
        dev_update_named.add_argument("--description", help="New named skill description (at least 10 characters)")
        dev_update_named.add_argument(
            "--name",
            help="Human-readable name of the skill (frontmatter 'name' field)",
        )
        dev_update_named.add_argument(
            "--title",
            help="Display title (lore title) for the named skill — required by schema when status=named",
        )
        dev_update_named.add_argument(
            "--catalog-ref",
            help="Catalog reference slug — alternative to --title for satisfying the named-skill identity requirement",
        )
        dev_update_named.add_argument("--generic-ref", help="New generic skill reference")
        dev_update_named.add_argument(
            "--suite-components", help="Comma-separated list of suite components"
        )
        dev_update_named.add_argument(
            "--suite-ref",
            help="Suite capstone ID this skill belongs to. Sets suiteRef in frontmatter.",
        )
        dev_update_named.add_argument(
            "--installation-file",
            metavar="PATH",
            help="Path to a markdown file whose content replaces the '## Installation' section in the capstone skill.",
        )
        dev_update_named.add_argument(
            "--origin",
            choices=["true", "false"],
            help="Retired: Origin is automatic (highest merit per bucket, META.md §4.1). Refuses with a pointer.",
        )
        dev_update_named.add_argument(
            "--notes",
            help="Rationale appended to timeline events logged by this update",
        )
        dev_update_named.add_argument(
            "--github-link",
            help="New GitHub URL link for the named skill (must be a blob link for 3★+)",
        )
        dev_update_named.add_argument(
            "--docs-link",
            help="Documentation or landing page URL written to links.docs (https only; provenance, "
                 "never read by the installer). Pass '' to clear it",
        )
        dev_update_named.add_argument(
            "--installable",
            choices=["true", "false"],
            help="Set the installable flag to true or false",
        )
        _add_build_flags(dev_update_named, "updating")
        from gaia_cli.commands.dev.repairNamedMetadata import configureRepairNamedMetadata
        configureRepairNamedMetadata(dev_sub)
        from gaia_cli.commands.dev.nestedSuite import configureNestedSuiteMembers
        configureNestedSuiteMembers(dev_sub)

        dev_timeline = dev_sub.add_parser(
            "timeline",
            help="Append a standalone event to a skill's or user tree's timeline",
        )
        dev_timeline.add_argument(
            "skill_id",
            help="Skill ID to append the event to (generic, named, or user-tree)",
        )
        dev_timeline.add_argument(
            "--action",
            required=True,
            choices=(
                "propose",
                "rank_up",
                "demote",
                "verified",
                "disputed",
                "type_change",
                "suite_ref_set",
                "note",
                "apex_pr_signed",
            ),
            help="The type of event action",
        )
        dev_timeline.add_argument("--notes", required=True, help="Description of the event")
        dev_timeline.add_argument(
            "--user",
            help="Write to skill-trees/<user>/skill-tree.json instead of the registry node",
        )
        dev_timeline.add_argument(
            "--timestamp",
            help="ISO 8601 timestamp for the event; defaults to now. Use for historical backfills.",
        )
        dev_timeline.add_argument(
            "--previous-value",
            help="Previous level (e.g. 1★). Only meaningful with --user and action rank_up/demote.",
        )
        dev_timeline.add_argument(
            "--new-value",
            help="New level (e.g. 3★). With --user and action rank_up/demote, also updates the "
                 "user tree's unlockedSkills level/levelHistory so the Transparency Gate sees the change.",
        )
        _add_build_flags(dev_timeline, "appending event")

        dev_timeline_resort = dev_sub.add_parser(
            "timeline-resort",
            help="Re-sort a named skill's frontmatter timeline into chronological order (no events added or changed)",
        )
        dev_timeline_resort.add_argument(
            "skill_id",
            help="Named skill ID (contributor/slug) whose timeline to re-sort",
        )
        dev_timeline_resort.add_argument(
            "--dry-run",
            action="store_true",
            help="Print the current and proposed order and write nothing",
        )
        _add_build_flags(dev_timeline_resort, "re-sorting timeline")

        dev_evidence = dev_sub.add_parser("evidence", help="Add evidence to a skill")
        dev_evidence.add_argument("skill_id", help="Skill ID to add evidence to")
        dev_evidence.add_argument("source", help="URL to the evidence source")
        dev_evidence.add_argument(
            "--index",
            type=int,
            metavar="N",
            help=(
                "Re-grade the existing evidence entry at this index in place "
                "(0-based) instead of appending a new one. Sets --type/--trust/"
                "--notes on that entry while preserving its other fields (e.g. "
                "the deprecated class). Used by the class→grade backfill."
            ),
        )
        dev_evidence.add_argument(
            "--type",
            dest="evidence_type",
            metavar="TYPE",
            help="Evidence type. Validated against meta.json evidence.types.",
        )
        dev_evidence.add_argument(
            "--trust",
            type=float,
            metavar="NUMBER",
            help=(
                "Backward-compatible fallback row trustNumber input when no typed "
                "artifact_score is available. Aggregate grade floors: S≥250, "
                "A≥100, B≥50, C≥20; <20=ungraded."
            ),
        )
        dev_evidence.add_argument("--evaluator", help="GitHub username of the evaluator")
        dev_evidence.add_argument("--date", help="Date of evaluation (ISO 8601)")
        dev_evidence.add_argument("--notes", help="Optional notes about the evaluation")
        dev_evidence.add_argument(
            "--stars",
            type=int,
            metavar="N",
            help="GitHub star count",
        )
        dev_evidence.add_argument(
            "--views",
            type=int,
            metavar="N",
            help="View count",
        )
        dev_evidence.add_argument(
            "--downloads",
            type=int,
            metavar="N",
            help="Weekly npm download count. Only valid with --type npm-downloads.",
        )
        dev_evidence.add_argument(
            "--likes",
            type=int,
            metavar="N",
            help="Like count. Valid with --type social-signal or --type engagement.",
        )
        dev_evidence.add_argument(
            "--comments",
            type=int,
            metavar="N",
            help="Comment/reply count. Valid with --type social-signal or --type engagement.",
        )
        dev_evidence.add_argument(
            "--creator",
            help="Creator or channel handle for social-signal/engagement plateau grouping",
        )
        dev_evidence.add_argument(
            "--creator-relation",
            dest="creator_relation",
            choices=("first-party", "third-party"),
            help="Provenance relation for social-signal evidence (#2473)",
        )
        dev_evidence.add_argument(
            "--relevance-note",
            dest="relevance_note",
            help="Verification note detailing substantive skill demonstration (#2473)",
        )
        dev_evidence.add_argument(
            "--external-stars",
            dest="external_stars",
            type=int,
            metavar="N",
            help="External repository star count. Only valid with --type proxy-containment.",
        )
        dev_evidence.add_argument(
            "--citations",
            type=int,
            metavar="N",
            help="Citation count",
        )
        dev_evidence.add_argument(
            "--reviewers",
            type=int,
            metavar="N",
            help="Number of peer reviewers",
        )
        dev_evidence.add_argument(
            "--commits",
            type=int,
            metavar="N",
            help="Commit count",
        )
        dev_evidence.add_argument(
            "--contributors",
            type=int,
            metavar="N",
            help="Contributor count",
        )
        dev_evidence.add_argument(
            "--skill-count-in-repo",
            dest="skill_count_in_repo",
            type=int,
            metavar="N",
            help="Number of skills in the repo",
        )
        dev_evidence.add_argument(
            "--percentile",
            type=int,
            metavar="N",
            help="Benchmark result percentile (0-100). Optional for --type benchmark-result; Trust Magnitude uses it before normalized --score when present.",
        )
        # #1419 benchmark-result lanes. Common fields are required for all new
        # benchmark rows; verified rows additionally require reproducibility
        # fields, while reported rows only require an attestor/source.
        dev_evidence.add_argument(
            "--benchmark-id",
            dest="benchmark_id",
            metavar="ID",
            help="Semver-ish benchmark spec id (e.g. humaneval@v1.0, swe-bench_verified@1.0). See registry/schema/evidence/benchmark-result.schema.json.",
        )
        dev_evidence.add_argument(
            "--score",
            type=float,
            metavar="NUMBER",
            help="Raw benchmark score in the units named by --unit (pass@1 is 0..1, pct is 0..100, elo is unbounded).",
        )
        dev_evidence.add_argument(
            "--unit",
            choices=["pct", "pass@1", "pass@10", "bleu", "f1", "accuracy", "elo", "raw"],
            help="Frozen benchmark score unit enum. Extending this list is a major schema bump.",
        )
        dev_evidence.add_argument(
            "--run-at",
            dest="run_at",
            metavar="ISO8601",
            help="ISO 8601 date-time with timezone the harness was executed (e.g. 2026-07-05T12:00:00Z). Feeds freshness half-life.",
        )
        dev_evidence.add_argument(
            "--provenance",
            choices=["verified", "reported", "rejected", "verifier-attested", "ci-reproduced", "mirrored", "pending"],
            help=(
                "Benchmark lane/provenance. verified=2x, reported=1x, rejected=0x. "
                "Legacy aliases ci-reproduced/verifier-attested, mirrored, and pending are accepted; "
                "self-attested is FOREVER rejected."
            ),
        )
        dev_evidence.add_argument(
            "--attestor",
            metavar="HANDLE_OR_URL",
            help="Verifier handle, workflow-run-URL@commit-sha, public claim URL, or upstream leaderboard URL (per --provenance).",
        )
        dev_evidence.add_argument(
            "--dataset-hash",
            dest="dataset_hash",
            metavar="SHA256",
            help="SHA-256 (64 lowercase hex chars) of the raw dataset used.",
        )
        dev_evidence.add_argument(
            "--benchmark-input-hash",
            dest="benchmark_input_hash",
            metavar="SHA256",
            help="SHA-256 (64 lowercase hex chars) of (dataset + prompt template + harness config). Reproducibility fingerprint distinct from --dataset-hash.",
        )
        dev_evidence.add_argument(
            "--harness-url",
            dest="harness_url",
            metavar="URL",
            help="Optional URL to the exact harness code that produced the score (typically a pinned-commit permalink into scripts/benchmarks/<benchmark>/run.py).",
        )
        dev_evidence.add_argument(
            "--source-started-at",
            dest="source_started_at",
            metavar="YYYY-MM-DD",
            help="ISO date the source content first existed",
        )
        _add_build_flags(dev_evidence, "adding evidence")
        _add_restamp_flag(dev_evidence)

        dev_rm_evidence = dev_sub.add_parser(
            "rm-evidence",
            help="Remove an evidence entry (by --index or --source) from a skill"
        )
        dev_rm_evidence.add_argument(
            "skill_id",
            help="Skill ID to remove evidence from",
        )
        dev_rm_evidence.add_argument(
            "--index", type=int, help="Index of the evidence entry to remove"
        )
        dev_rm_evidence.add_argument(
            "--source",
            help="Remove all evidence entries whose source URL matches this exactly",
        )
        _add_build_flags(dev_rm_evidence, "removing evidence")
        _add_restamp_flag(dev_rm_evidence)
        dev_rm_evidence.add_argument(
            "--yes", "-y", "--y", action="store_true", help="Skip confirmation prompt"
        )

        dev_build = dev_sub.add_parser(
            "build", help="Regenerate registry and documentation site"
        )

        dev_audit = dev_sub.add_parser("audit", help="Run registry maintenance linter")
        dev_audit.add_argument("--level", type=int, help="Filter audit by level threshold")

        dev_diff = dev_sub.add_parser(
            "diff",
            help="Show substantive registry additions in a branch vs main (strips generated noise)",
        )
        dev_diff.add_argument(
            "ref",
            nargs="?",
            help="Branch or ref to compare. Short names are auto-prefixed with origin/.",
        )
        dev_diff.add_argument(
            "--base",
            default="origin/main",
            help="Base ref to compare against",
        )

        dev_validate = dev_sub.add_parser(
            "validate", help="Validate the registry"
        )
        dev_validate.add_argument(
            "--intake",
            action="store_true",
            help="Validate intake batches instead of canonical graph",
        )
        dev_validate.add_argument(
            "--meta-sync",
            action="store_true",
            help="Verify meta.json is in sync with gaia.json",
        )
        dev_validate.add_argument(
            "--allow-missing-index",
            action="store_true",
            help="Skip the generated named-index cross-check when no index is built (default: fail closed)",
        )

        dev_release = dev_sub.add_parser(
            "release", help="Bump version, commit, tag, and push to trigger GitHub Release"
        )
        dev_release.add_argument("release_type", choices=("patch", "minor", "major"))
        dev_release.add_argument(
            "--sync",
            action="store_true",
            help="Force sync versions if they disagree before bump",
        )
        dev_release.add_argument(
            "--no-push",
            action="store_true",
            help="Skip git push",
        )

        dev_test = dev_sub.add_parser(
            "test", help="Run self-verification tests"
        )
        dev_test.add_argument("suite", choices=("meta", "all"), help="Test suite to run")

        dev_docs = dev_sub.add_parser(
            "docs", help="Regenerate generated documentation regions"
        )
        dev_docs.add_argument(
            "--check", action="store_true", help="Fail if docs are stale without writing"
        )

        dev_fuse = dev_sub.add_parser(
            "fuse",
            help="Registry-level: upsert a generic fusion node + optional suite manifest",
        )
        dev_fuse.add_argument(
            "generic_id",
            help="Starless generic skill id (e.g. 'get-shit-done'). Created if it doesn't exist.",
        )
        dev_fuse.add_argument(
            "--name",
            help="Human-readable name for the generic fusion node (required if creating).",
        )
        dev_fuse.add_argument(
            "--description",
            help="Description for the generic fusion node (>=10 chars; required if creating).",
        )
        dev_fuse.add_argument(
            "--prereqs",
            help="Comma-separated prerequisite generic skill ids for the fusion node.",
        )
        dev_fuse.add_argument(
            "--named-capstone",
            help="Existing named capstone id (contributor/slug) to link to this fusion.",
        )
        dev_fuse.add_argument(
            "--suite-components",
            help="Comma-separated named skill ids to record as suite members "
                 "(persists to registry/suites/<contributor>/<slug>.json).",
        )
        _add_build_flags(dev_fuse, "fusing")

        # Standalone `@gaia-research/mcp` was decommissioned on 2026-08-19;
        # summon now ships bundled inside the Skill Heaven plugin.
        dev_sub.add_parser(
            "mcp",
            help="Show install instructions for the Skill Heaven plugin and bundled summon MCP server",
        )

        dev_hook = dev_sub.add_parser(
            "hook", help="Internal command invoked by Claude Code hook"
        )
        dev_hook.add_argument("--event", default="file_edit", help="Hook event type")

        # --- upstream-watcher verbs (PR 5/7) ---
        dev_sync_upstream = dev_sub.add_parser(
            "sync-upstream",
            help="Write/update the upstream: frontmatter block and append upstream_synced timeline event",
        )
        dev_sync_upstream.add_argument(
            "skill_id",
            help="Named skill ID (e.g. mattpocock/skills)",
        )
        dev_sync_upstream.add_argument(
            "--tag",
            required=True,
            dest="tag",
            help="Release tag (must match ^v?\\d+\\.\\d+\\.\\d+.*$, e.g. v1.2.3)",
        )
        dev_sync_upstream.add_argument(
            "--source-url",
            required=True,
            dest="source_url",
            help="GitHub releases URL: https://github.com/<owner>/<repo>/releases/tag/<tag>",
        )
        dev_sync_upstream.add_argument(
            "--repo",
            dest="repo",
            default=None,
            help="Explicitly repoint upstream.repo to <owner>/<repo> (must match --source-url)",
        )
        dev_sync_upstream.add_argument(
            "--bootstrap",
            action="store_true",
            default=False,
            help="First-time write; refuses if upstream: block already exists",
        )
        dev_sync_upstream.add_argument(
            "--released-at",
            dest="released_at",
            default=None,
            help="ISO 8601 timestamp of the upstream release (published_at from GitHub). Defaults to now.",
        )
        dev_sync_upstream.add_argument(
            "--mode",
            default="components",
            choices=["components", "version-only"],
            help="Upstream tracking mode (default: components)",
        )
        dev_sync_upstream.add_argument(
            "--dry-run",
            action="store_true",
            default=False,
            dest="dry_run",
            help="Print intended changes without writing",
        )
        dev_sync_upstream.add_argument(
            "--user",
            default=None,
            help="Contributor handle attributed to the timeline event (defaults to whoami actor)",
        )

        dev_freeze = dev_sub.add_parser(
            "freeze",
            help="Freeze any named node (a suite freezes its components): lock TM/grade, set installable: false, log upstream_deprecated",
        )
        dev_freeze.add_argument(
            "skill_id",
            help="Named skill or suite capstone ID to freeze (e.g. mattpocock/old-skill, mattpocock/personal)",
        )
        dev_freeze.add_argument(
            "--reason",
            required=True,
            help="Human-readable explanation (≤500 chars)",
        )
        dev_freeze.add_argument(
            "--dry-run",
            action="store_true",
            default=False,
            dest="dry_run",
            help="Print intended changes without writing",
        )
        dev_freeze.add_argument(
            "--user",
            default=None,
            help="Contributor handle attributed to the timeline event (defaults to whoami actor)",
        )

    def execute(self, args: argparse.Namespace) -> int | None:
        dev_cmd = getattr(args, "dev_command", None)
        MUTATING_DEV_COMMANDS = {
            "add",
            "merge",
            "split",
            "rename",
            "calibrate",
            "calibrate-evidence-grades",
            "calibrate-trust-magnitude",
            "evidence",
            "rm-evidence",
            "link",
            "reclassify",
            "update-named",
            "repair-named-metadata",
            "add-nested-suite-members",
            "remove-nested-suite-members",
            "timeline",
            "timeline-resort",
            "rm",
            "verify",
            "verify-tier",
            "build",
            "release",
            "fuse",
            "sync-upstream",
            "freeze",
            "ratify",
            "embed",
            "provenance",
            "evidence-seed",
            "lineage",
            "challenge",
        }
        # `embed --check` only reads the embeddings artifact and reports freshness: it
        # writes nothing, so it is never gated and takes no canonical writer lock.
        readOnlyCheck = dev_cmd == "embed" and bool(getattr(args, "check", False))
        if not readOnlyCheck and (
            dev_cmd in MUTATING_DEV_COMMANDS
            or (
                dev_cmd == "arbor"
                and (
                    getattr(args, "arbor_command", None)
                    in {"import", "replay", "pin", "observe-instruction"}
                    or (
                        getattr(args, "arbor_command", None) == "upstream-check"
                        and getattr(args, "record", False)
                    )
                )
            )
            or (
                dev_cmd == "support"
                and getattr(args, "support_command", None) in {"migrate", "add", "rm"}
            )
        ):
            from gaia_cli.authz import require_operator
            operation = (
                f"dev arbor {args.arbor_command}" if dev_cmd == "arbor"
                else f"dev support {args.support_command}" if dev_cmd == "support"
                else f"dev {dev_cmd}"
            )
            require_operator(operation, args.registry)
            # This command takes its own lock only on apply; dry runs must not
            # create the canonical lock state on the selected checkout.
            if dev_cmd in {"add-nested-suite-members", "remove-nested-suite-members"}:
                return self._guardedDispatch(args)
            from gaia_cli.canonicalTransaction import canonicalTransactionLock, TransactionError
            try:
                with canonicalTransactionLock(args.registry):
                    return self._guardedDispatch(args)
            except TransactionError as exc:
                print(f"Canonical writer refused: {exc}", file=__import__("sys").stderr)
                return 1
        return self._guardedDispatch(args)

    def _guardedDispatch(self, args):
        """Report a pre-flight refusal raised outside ``_run_dev_preflights`` cleanly.

        Most verbs run their checks through ``_run_dev_preflights``; a check
        reached directly (for example frozen custody, #2608) would otherwise
        surface as a traceback instead of the standard Error/Fix refusal.
        """
        from gaia_cli.commands.dev.helpers import DevPreflightError, _format_dev_preflight_error
        from gaia_cli.frozen import FrozenCustodyError

        try:
            return self._dispatch(args)
        except (DevPreflightError, FrozenCustodyError) as error:
            if isinstance(error, FrozenCustodyError):
                error = DevPreflightError(str(error), error.fix)
            print(_format_dev_preflight_error(error), file=__import__("sys").stderr)
            return 1

    def _dispatch(self, args):
        dev_cmd = getattr(args, "dev_command", None)
        if dev_cmd == "canonical":
            from gaia_cli.commands.dev.canonicalCmd import canonicalCommand
            return canonicalCommand(args)
        if dev_cmd == "challenge":
            from gaia_cli.commands.dev.challengeCmd import challengeCommand
            return challengeCommand(args)
        if dev_cmd == "frontier":
            from gaia_cli.commands.dev.frontierCmd import frontierCommand
            return frontierCommand(args)
        if dev_cmd == "lineage":
            from gaia_cli.commands.dev.lineageCmd import lineageCommand
            return lineageCommand(args)
        if dev_cmd == "oneshot":
            from gaia_cli.commands.dev.oneshotCmd import oneshotCommand
            return oneshotCommand(args)
        if dev_cmd == "list":
            from gaia_cli.commands.dev.list import meta_list_command
            meta_list_command(args)
        elif dev_cmd == "prefill":
            from gaia_cli.prefill import prefillCommand
            return prefillCommand(args)
        elif dev_cmd == "evidence-seed":
            from gaia_cli.commands.dev.evidenceSeedCmd import evidenceSeedCommand
            return evidenceSeedCommand(args)
        elif dev_cmd == "provenance":
            from gaia_cli.commands.dev.provenanceCmd import provenanceCommand
            return provenanceCommand(args)
        elif dev_cmd == "arbor":
            from gaia_cli.commands.dev.arborCmd import arborCommand
            return arborCommand(args)
        elif dev_cmd == "support":
            from gaia_cli.commands.dev.supportCmd import supportCommand
            return supportCommand(args)
        elif dev_cmd == "merge":
            from gaia_cli.commands.dev.merge import meta_merge_command
            meta_merge_command(args)
        elif dev_cmd == "split":
            from gaia_cli.commands.dev.merge import meta_split_command
            meta_split_command(args)
        elif dev_cmd == "rename":
            from gaia_cli.commands.dev.rename import meta_rename_command
            meta_rename_command(args)
        elif dev_cmd == "verify":
            from gaia_cli.commands.dev.verify import meta_verify_command
            meta_verify_command(args)
        elif dev_cmd == "verify-tier":
            from gaia_cli.commands.dev.verify import meta_verify_tier_command
            meta_verify_tier_command(args)
        elif dev_cmd == "calibrate":
            from gaia_cli.commands.dev.calibrate import meta_calibrate_command
            meta_calibrate_command(args)
        elif dev_cmd == "calibrate-evidence-grades":
            from gaia_cli.commands.dev.calibrate import calibrate_evidence_grades_command
            calibrate_evidence_grades_command(args)
        elif dev_cmd == "calibrate-trust-magnitude":
            from gaia_cli.commands.dev.calibrate import calibrate_trust_magnitude_command
            calibrate_trust_magnitude_command(args)
        elif dev_cmd == "add":
            from gaia_cli.commands.dev.build import meta_add_command
            meta_add_command(args)
        elif dev_cmd == "rm":
            from gaia_cli.commands.dev.build import meta_remove_command
            meta_remove_command(args)
        elif dev_cmd == "link":
            from gaia_cli.commands.dev.build import meta_link_command
            meta_link_command(args)
        elif dev_cmd == "reclassify":
            from gaia_cli.commands.dev.build import meta_reclassify_command
            meta_reclassify_command(args)
        elif dev_cmd == "update-named":
            from gaia_cli.commands.dev.named import meta_update_named_command
            meta_update_named_command(args)
        elif dev_cmd == "repair-named-metadata":
            from gaia_cli.commands.dev.repairNamedMetadata import repairNamedMetadataCommand
            return repairNamedMetadataCommand(args)
        elif dev_cmd == "add-nested-suite-members":
            from gaia_cli.commands.dev.nestedSuite import addNestedSuiteMembersCommand
            return addNestedSuiteMembersCommand(args)
        elif dev_cmd == "remove-nested-suite-members":
            from gaia_cli.commands.dev.nestedSuite import removeNestedSuiteMembersCommand
            return removeNestedSuiteMembersCommand(args)
        elif dev_cmd == "timeline":
            from gaia_cli.commands.dev.timeline import meta_timeline_command
            meta_timeline_command(args)
        elif dev_cmd == "timeline-resort":
            from gaia_cli.commands.dev.timelineResortCmd import timelineResortCommand
            timelineResortCommand(args)
        elif dev_cmd == "evidence":
            from gaia_cli.commands.dev.evidence import meta_evidence_command
            meta_evidence_command(args)
        elif dev_cmd == "rm-evidence":
            from gaia_cli.commands.dev.evidence import meta_rm_evidence_command
            meta_rm_evidence_command(args)
        elif dev_cmd == "build":
            from gaia_cli.commands.dev.build import meta_build_command
            meta_build_command(args)
        elif dev_cmd == "audit":
            from gaia_cli.commands.dev.audit import meta_audit_command
            meta_audit_command(args)
        elif dev_cmd == "diff":
            from gaia_cli.commands.dev.audit import meta_diff_command
            meta_diff_command(args)
        elif dev_cmd == "validate":
            from gaia_cli.impl import validate_command
            validate_command(args)
        elif dev_cmd == "release":
            from gaia_cli.impl import release_command
            release_command(args)
        elif dev_cmd == "test":
            from gaia_cli.impl import test_command
            test_command(args)
        elif dev_cmd == "docs":
            from gaia_cli.impl import docs_command
            docs_command(args)
        elif dev_cmd == "mcp":
            from gaia_cli.commands.mcp_cmd import execute_dev_mcp
            execute_dev_mcp(args)
        elif dev_cmd == "fuse":
            from gaia_cli.commands.dev.fuse import meta_dev_fuse_command
            meta_dev_fuse_command(args)
        elif dev_cmd == "hook":
            from gaia_cli.impl import hook_command
            hook_command(args)
        elif dev_cmd == "sync-upstream":
            from gaia_cli.commands.dev.sync_upstream import sync_upstream_command
            sync_upstream_command(args)
        elif dev_cmd == "freeze":
            from gaia_cli.commands.dev.freeze import freeze_command
            freeze_command(args)
        elif dev_cmd == "assess":
            from gaia_cli.curation.assessment import assessCommand
            return assessCommand(args)
        elif dev_cmd == "embed":
            from gaia_cli.impl import embed_command
            return embed_command(args)
        elif dev_cmd == "ratify":
            from gaia_cli.commands.dev.ratify import ratifyCommand
            return ratifyCommand(args)
        else:
            from gaia_cli.main import get_parser
            parser, subparsers = get_parser()
            if subparsers and "dev" in subparsers.choices:
                subparsers.choices["dev"].print_help()
            else:
                parser.print_help()
            return 1
        return 0

COMMAND = DevCommand()

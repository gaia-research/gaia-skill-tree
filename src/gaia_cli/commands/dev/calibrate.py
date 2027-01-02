import os
import json
import sys
import datetime
from pathlib import Path
from types import SimpleNamespace

from gaia_cli.registry import named_skills_dir, registry_nodes_dir
from gaia_cli.timeline import append_skill_event
from gaia_cli.commands.dev.helpers import (
    _find_named_file,
    _parse_md,
    _write_md,
    _get_contributor,
    _run_docs_build,
    _confirm_destructive,
    _run_dev_preflights,
    _preflight_starbar_blob_link,
    _preflight_calibrate_status,
    _preflight_star_gate,
    _fail_dev_preflight,
    preflightNamedSkillMutable,
    namedFrozenIds,
)


STAMP_FIELDS = ("trustMagnitude", "overallTrustGrade", "trustMagnitudeInputHash")


def _needsFirstStamp(skill_data: dict) -> bool:
    """A Named record with no part of a Trust Magnitude stamp, which `gaia dev validate` rejects (#2744).

    A partial or stale stamp is not a first stamp: it keeps its governed authority (#1642).
    """
    return skill_data.get("status") == "named" and all(
        skill_data.get(name) is None for name in STAMP_FIELDS
    )


def _hasRankHistory(skill_data: dict) -> bool:
    """Whether the timeline already records a star level change."""
    return any(
        isinstance(event, dict) and event.get("action") in ("rank_up", "demote")
        for event in skill_data.get("timeline") or []
    )


def _firstStamp(registry_path, skill_id: str, *, dry_run: bool) -> None:
    """Write (or, dry-run, only prove computable) the first stamp, through the one stamp writer."""
    calibrate_trust_magnitude_command(SimpleNamespace(
        registry=registry_path, skill=[skill_id], all=False, dry_run=dry_run,
        yes=True, no_build=True, refresh_apex=False, recomputation_only=False,
    ))


def meta_calibrate_command(args):
    registry_path = args.registry
    skill_id = args.skill_id.lstrip("/")
    level = args.level

    # Stars live only on named skills now. Calibrate operates on a named
    # implementation (contributor/skill), not a rank-less generic ref.
    ALLOWED_LEVELS = ["1★", "2★", "3★", "4★", "5★", "6★"]
    if level not in ALLOWED_LEVELS:
        print(f"Error: Named skill level must be one of: {', '.join(ALLOWED_LEVELS)}")
        sys.exit(1)

    if "/" not in skill_id:
        print(
            f"Error: '{skill_id}' is a generic skill reference, which is rank-less. "
            f"Calibrate a named implementation instead, e.g. "
            f"'gaia dev calibrate contributor/{skill_id} {level}'."
        )
        sys.exit(1)

    named_dir = Path(named_skills_dir(registry_path))
    node_file = _find_named_file(named_dir, skill_id)
    if not node_file:
        print(f"Error: Named skill '{skill_id}' not found.")
        sys.exit(1)

    skill_data, body = _parse_md(node_file)
    _run_dev_preflights([
        lambda: preflightNamedSkillMutable(registry_path, skill_id),
        lambda: _preflight_starbar_blob_link(skill_id, skill_data, level),
        lambda: _preflight_calibrate_status(skill_id, skill_data, level),
        lambda: _preflight_star_gate(skill_id, skill_data, level, registry_path),
    ])
    needs_first_stamp = _needsFirstStamp(skill_data)
    # Without a stamp or a rank event the record was never published, so its level is only the
    # `gaia dev add` placeholder (#2745): going below it is not a demotion.
    is_placeholder_level = needs_first_stamp and not _hasRankHistory(skill_data)
    if needs_first_stamp:
        # Before the level is written: an unauthorized or uncomputable stamp stops the
        # command here, so it cannot leave a level behind without its stamp.
        print(f"'{skill_id}' has no Trust Magnitude stamp yet; checking that one can be computed...")
        _firstStamp(registry_path, skill_id, dry_run=True)

    old_level = skill_data.get("level", "2★")
    skill_data["level"] = level
    skill_data["updatedAt"] = datetime.date.today().isoformat()
    _write_md(node_file, skill_data, body)

    level_num = ALLOWED_LEVELS.index(level)
    old_level_num = (
        ALLOWED_LEVELS.index(old_level) if old_level in ALLOWED_LEVELS else 0
    )
    if level_num != old_level_num:
        action = "rank_up" if level_num > old_level_num else "demote"
        details = f"Calibrated level from {old_level} to {level}"
        if action == "demote" and is_placeholder_level:
            action = "note"
            details = f"First calibration: level set to {level} (unpublished placeholder was {old_level})"

        append_skill_event(
            skill_id,
            action,
            _get_contributor(),
            details,
            registry_path=registry_path,
        )

    if needs_first_stamp:
        _firstStamp(registry_path, skill_id, dry_run=False)

    if not getattr(args, "no_build", False):
        print("Regenerating registry and documentation...")
        _run_docs_build(args.registry)
    else:
        print("Skipping documentation rebuild as requested (--no-build).")
    print(f"Successfully calibrated '{skill_id}' to {level}.")


def calibrate_evidence_grades_command(args):
    """Backfill per-row grade fields using per-type artifact_score thresholds.

    Iterates all generic node JSON files and named skill .md frontmatter,
    computing each evidence row's artifact_score and writing the correct grade.
    Auto-derived rows (_autoDerived: True) are skipped.
    """
    import yaml  # lazy: the `gaia dev` help surface must import without third-party packages
    from gaia_cli.grading import load_per_row_grade_thresholds, derive_row_grade
    from gaia_cli.trustMagnitude import computeRowArtifactScores, computeArtifactScoreOrNone

    registry_path = args.registry
    dry_run = getattr(args, "dry_run", False)
    target_skill = getattr(args, "skill", None)
    scope = getattr(args, "scope", "all")

    per_row_thresholds = load_per_row_grade_thresholds(registry_path)
    if not per_row_thresholds:
        print("Error: perRowGradeThresholds not found in meta.json. Cannot proceed.", file=sys.stderr)
        sys.exit(1)

    def _preflight_target_skill_exists() -> None:
        if not target_skill:
            return
        nodes_dir_check = Path(registry_nodes_dir(registry_path))
        for node_file in nodes_dir_check.rglob("*.json"):
            try:
                with open(node_file, "r", encoding="utf-8") as f:
                    skill = json.load(f)
            except (OSError, ValueError):
                continue
            if skill.get("id") == target_skill:
                return
        named_dir_check = Path(named_skills_dir(registry_path))
        if named_dir_check.exists():
            for md_file in named_dir_check.rglob("*.md"):
                try:
                    meta_fm, _ = _parse_md(md_file)
                except (OSError, ValueError, yaml.YAMLError):
                    continue
                if meta_fm.get("id") == target_skill or meta_fm.get("genericSkillRef") == target_skill:
                    return
        _fail_dev_preflight(
            f"--skill target '{target_skill}' was not found in generic or named registry data.",
            fix="Pass an existing generic ref or named skill ID, or omit --skill to process the selected scope.",
        )

    _run_dev_preflights([_preflight_target_skill_exists])

    if not dry_run:
        _confirm_destructive(
            f"Backfill evidence grades across all {scope} skills? This rewrites grade fields in-place.",
            args,
        )

    meta_path = os.path.join(registry_path, "registry", "schema", "meta.json")
    try:
        with open(meta_path, "r", encoding="utf-8") as f:
            meta_json = json.load(f)
    except Exception as e:
        print(f"Error: cannot read meta.json: {e}", file=sys.stderr)
        sys.exit(1)
    grade_ceiling_map = {}
    for ev_type in meta_json.get("evidence", {}).get("types", []):
        if isinstance(ev_type, dict) and "id" in ev_type and "gradeCeiling" in ev_type:
            grade_ceiling_map[ev_type["id"]] = ev_type["gradeCeiling"]

    nodes_dir = Path(registry_nodes_dir(registry_path))
    generic_skill_map = {}
    if nodes_dir.exists():
        for node_file in nodes_dir.rglob("*.json"):
            try:
                with open(node_file, "r", encoding="utf-8") as f:
                    skill = json.load(f)
                sid = skill.get("id")
                if sid:
                    generic_skill_map[sid] = skill
            except (OSError, ValueError, AttributeError):
                pass

    named_dir = Path(named_skills_dir(registry_path))
    frozen_named_ids = namedFrozenIds(registry_path)

    total_updated = 0
    total_skipped = 0
    total_errors = 0

    def _process_evidence_list(ev_list, skill_dict, label):
        nonlocal total_updated, total_skipped, total_errors
        changed = False
        rows_with_scores = computeRowArtifactScores(skill_dict, generic_skill_map)
        score_map = {}
        for row, score in rows_with_scores:
            if row.get("_autoDerived"):
                continue
            key = (row.get("type"), row.get("source"))
            score_map[key] = score

        for row in ev_list:
            if row.get("_autoDerived"):
                total_skipped += 1
                continue
            ev_type_raw = row.get("type")
            if not ev_type_raw:
                total_skipped += 1
                continue
            # Normalize legacy aliases: "repo" → "repo-own", "github-stars" → "github-stars-own"
            _ALIASES = {"repo": "repo-own", "github-stars": "github-stars-own"}
            ev_type = _ALIASES.get(ev_type_raw, ev_type_raw)
            source = row.get("source")
            score = score_map.get((ev_type_raw, source))
            if score is None:
                score_raw = computeArtifactScoreOrNone(row, generic_skill_map)
                score = 0.0 if score_raw is None else score_raw
            # Fallback: if magnitude drivers absent but trustNumber was supplied,
            # use trustNumber directly as the artifact_score proxy so existing
            # rows aren't left permanently ungraded (backward compat, Issue #761).
            # NOTE: trustNumber may be stale from before formula changes; prefer
            # adding metric fields (stars/citations/commits) to retire it.
            if score == 0.0 and row.get("trustNumber"):
                score = float(row["trustNumber"])
            ceiling = grade_ceiling_map.get(ev_type)
            new_grade = derive_row_grade(score, ev_type, per_row_thresholds, ceiling)
            old_grade = row.get("grade")
            if new_grade != old_grade:
                if not dry_run:
                    if new_grade is None:
                        row.pop("grade", None)
                    else:
                        row["grade"] = new_grade
                old_str = old_grade or "—"
                new_str = new_grade or "—"
                print(f"  {label} [{ev_type}] {source}: {old_str} → {new_str}")
                total_updated += 1
                changed = True
            else:
                total_skipped += 1
        return changed

    if scope in ("all", "generic") and nodes_dir.exists():
        for node_file in nodes_dir.rglob("*.json"):
            try:
                with open(node_file, "r", encoding="utf-8") as f:
                    skill = json.load(f)
                sid = skill.get("id")
                if target_skill and sid != target_skill:
                    continue
                ev_list = skill.get("evidence") or []
                if not ev_list:
                    continue
                changed = _process_evidence_list(ev_list, skill, sid or str(node_file.stem))
                if changed and not dry_run:
                    skill["updatedAt"] = datetime.date.today().isoformat()
                    with open(node_file, "w", encoding="utf-8") as f:
                        json.dump(skill, f, indent=2, ensure_ascii=False)
                        f.write("\n")
            except Exception as e:
                print(f"  Error processing {node_file}: {e}", file=sys.stderr)
                total_errors += 1

    if scope in ("all", "named"):
        if named_dir.exists():
            for md_file in named_dir.rglob("*.md"):
                try:
                    meta_fm, body = _parse_md(md_file)
                    named_id = meta_fm.get("id") or ""
                    if named_id in frozen_named_ids:
                        print(f"  {named_id}: skipped (frozen)")
                        total_skipped += 1
                        continue
                    skill_id_nm = meta_fm.get("genericSkillRef") or named_id
                    if target_skill:
                        if named_id != target_skill and skill_id_nm != target_skill:
                            continue
                    ev_list = meta_fm.get("evidence") or []
                    if not ev_list:
                        continue
                    parent_skill = generic_skill_map.get(skill_id_nm, {}) if skill_id_nm else {}
                    merged = dict(parent_skill)
                    merged["evidence"] = ev_list
                    changed = _process_evidence_list(ev_list, merged, str(md_file.stem))
                    if changed and not dry_run:
                        meta_fm["updatedAt"] = datetime.date.today().isoformat()
                        _write_md(md_file, meta_fm, body)
                except Exception as e:
                    print(f"  Error processing {md_file}: {e}", file=sys.stderr)
                    total_errors += 1

    mode = "[DRY RUN] " if dry_run else ""
    print(f"\n{mode}calibrate-evidence-grades complete: "
          f"{total_updated} updated, {total_skipped} unchanged, {total_errors} errors")

    if not dry_run and not getattr(args, "no_build", False):
        print("Regenerating registry and documentation...")
        _run_docs_build(registry_path)
    elif getattr(args, "no_build", False):
        print("Skipping documentation rebuild as requested (--no-build).")


APEX_ATTRIBUTION_KEYS = ("apexPromotionPrSignedBy", "apexPromotionPrSignedAt")


def keepApexAttribution(oldStatus, newStatus):
    """Carry the historical apex sign-off attribution into a refreshed apexGateStatus.

    ``passesSuiteApexGate`` returns predicates only. ``apexPromotionPrSignedBy``
    and ``apexPromotionPrSignedAt`` are historical attribution (namedSkill schema),
    not predicates, so a refresh must not drop them (#2272 item 1). They are kept
    right after ``apexPromotionPrSigned``, where they sit in the records that carry
    them. A value the new status already holds wins.
    """
    if not isinstance(oldStatus, dict) or not isinstance(newStatus, dict):
        return newStatus
    carried = {key: oldStatus[key] for key in APEX_ATTRIBUTION_KEYS
               if key in oldStatus and key not in newStatus}
    if not carried:
        return newStatus
    merged = {}
    for key, value in newStatus.items():
        merged[key] = value
        if key == "apexPromotionPrSigned":
            merged.update(carried)
    merged.update({key: value for key, value in carried.items() if key not in merged})
    return merged


def calibrate_trust_magnitude_command(args):
    """CLI entry point. The writer authorizes and locks itself; this adds no bypass."""
    return _calibrateTrustMagnitudeLocked(args)


def _calibrateTrustMagnitudeLocked(args):
    """Refresh cached trustMagnitude/overallTrustGrade/trustMagnitudeInputHash
    frontmatter fields from the canonical computeTrustMagnitude pipeline (Issue #1600).

    These three fields are a disposable cache — see
    `gaia_cli.trustMagnitude.computeTrustMagnitudeInputHash` — written once by
    the now-archived `scripts/archive/migrateTrustMagnitude.py` big-bang
    migration and never re-stamped since. `scripts/generateNamedIndex.py`
    already recomputes the live value whenever a suite/evidence edit
    invalidates the stored hash, so the generated docs stay correct, but the
    frontmatter itself is left frozen until an operator explicitly refreshes
    it. This verb is that refresh — closing the "CLI gap" every prior
    migration timeline entry for these fields has flagged.
    """
    # The authorization and the canonical lock live INSIDE this function, not in a wrapper:
    # nothing outside it (no decorator, no __wrapped__) can reach the write without them. The CLI
    # dispatcher already did both; the lock is re-entrant, so repeating them is free.
    from gaia_cli.authz import require_operator
    from gaia_cli.canonicalTransaction import canonicalTransactionLock

    require_operator("dev calibrate-trust-magnitude", args.registry)
    with canonicalTransactionLock(args.registry):
        from gaia_cli.registryMaps import buildMergedSkillMap
        from gaia_cli.trustMagnitude import (
            computeOverallTrustGradeFromSkill,
            computeTrustMagnitude,
            computeTrustMagnitudeInputHash,
        )

        registry_path = args.registry
        dry_run = getattr(args, "dry_run", False)
        refresh_apex = getattr(args, "refresh_apex", False)
        skill_ids = list(getattr(args, "skill", None) or [])
        refresh_all = getattr(args, "all", False)
        # Founder ruling 2026-11-06 (#1642, 8A): a restamp that is gated on
        # recomputationOnly refreshes only a stamp that already exists and only when
        # the computed grade still agrees with the stored star level. Anything else
        # is held (never written) so it keeps its governed authority.
        recomputation_only = getattr(args, "recomputation_only", False)
        restamp_trigger = getattr(args, "restamp_trigger", None)

        if not skill_ids and not refresh_all:
            print("Error: pass --skill CONTRIBUTOR/ID (repeatable) or --all.", file=sys.stderr)
            sys.exit(1)
        if skill_ids and refresh_all:
            print("Error: --skill and --all are mutually exclusive.", file=sys.stderr)
            sys.exit(1)

        named_dir = Path(named_skills_dir(registry_path))
        # Refuses on any unreadable record, before anything is read or written.
        frozen_ids: set[str] = set()
        _run_dev_preflights([lambda: frozen_ids.update(namedFrozenIds(registry_path))])
        all_metas = []
        for md_file in sorted(named_dir.rglob("*.md")):
            meta, _ = _parse_md(md_file)
            if meta.get("id"):
                all_metas.append(meta)

        if refresh_all:
            skill_ids = []
            for meta in all_metas:
                if meta.get("status") == "named" and meta.get("id"):
                    if meta["id"] in frozen_ids:
                        print(f"  {meta['id']}: skipped (frozen)")
                        continue
                    skill_ids.append(meta["id"])

        missing = []
        resolved = {}
        for skill_id in skill_ids:
            node_file = _find_named_file(named_dir, skill_id)
            if not node_file:
                missing.append(skill_id)
            else:
                resolved[skill_id] = node_file

        def _preflight_targets_exist():
            if missing:
                _fail_dev_preflight(
                    f"Named skill(s) not found: {', '.join(missing)}.",
                    fix="Pass an existing contributor/skill-id, e.g. "
                        "`gaia dev calibrate-trust-magnitude --skill mattpocock/skills`.",
                )

        _run_dev_preflights([
            _preflight_targets_exist,
            *([] if refresh_all else [lambda: preflightNamedSkillMutable(registry_path, skill_id) for skill_id in skill_ids]),
        ])

        if not dry_run:
            _confirm_destructive(
                f"Recompute and write trustMagnitude/overallTrustGrade/trustMagnitudeInputHash "
                f"for {len(resolved)} skill(s)"
                + (" (and refresh apexGateStatus)?" if refresh_apex else "?"),
                args,
            )

        merged_map = buildMergedSkillMap(registry_path)

        # Apex maps mirror scripts/generateNamedIndex.py::_inject_trust_grades:
        # generic nodes on one side, status=named skills on the other.
        generic_map, named_map = {}, {}
        if refresh_apex:
            for key, value in merged_map.items():
                if value.get("status") == "named" and value.get("contributor"):
                    named_map[key] = value
                else:
                    generic_map[key] = value

        changed = 0
        unchanged = 0
        changed_ids: list[str] = []
        unchanged_ids: list[str] = []
        held: list[dict] = []
        for skill_id in skill_ids:
            node_file = resolved[skill_id]
            skill_data, body = _parse_md(node_file)

            if recomputation_only and not any(
                skill_data.get(name) is not None
                for name in ("trustMagnitude", "overallTrustGrade", "trustMagnitudeInputHash")
            ):
                print(f"  {skill_id}: skipped (no stamp to refresh; --recomputation-only never creates one)")
                unchanged += 1
                unchanged_ids.append(skill_id)
                continue

            if not skill_data.get("evidence") and not skill_data.get("suiteComponents"):
                print(f"  {skill_id}: warning -- no evidence[] and no suiteComponents, TM is trivially 0")

            new_tm = round(computeTrustMagnitude(skill_data, merged_map), 2)
            new_grade = computeOverallTrustGradeFromSkill(skill_data, merged_map)
            new_hash = computeTrustMagnitudeInputHash(skill_data)

            if recomputation_only:
                from gaia_cli.trustRestamp import holdReasons

                reasons = holdReasons(skill_data.get("level"), new_grade, skill_data.get("overallTrustGrade"))
                if reasons:
                    print(
                        f"  {skill_id}: HELD ({', '.join(reasons)}; computed grade {new_grade}, stored level "
                        f"{skill_data.get('level')}, stored grade {skill_data.get('overallTrustGrade')}; "
                        "not a recomputation, stamp left unchanged)"
                    )
                    held.append({
                        "skillId": skill_id,
                        "storedLevel": skill_data.get("level"),
                        "storedGrade": skill_data.get("overallTrustGrade"),
                        "computedGrade": new_grade,
                        "holdReasons": reasons,
                        "reason": f"not a pure recomputation ({', '.join(reasons)}): a governed trust question",
                    })
                    continue

            old_tm = skill_data.get("trustMagnitude")
            old_grade = skill_data.get("overallTrustGrade")
            old_hash = skill_data.get("trustMagnitudeInputHash")

            new_apex = None
            old_apex = skill_data.get("apexGateStatus")
            if refresh_apex:
                from gaia_cli.evidence import inherited_evidence
                from gaia_cli.trustMagnitude import passesSuiteApexGate

                # Use the freshly computed cache fields, as the generator does.
                fresh = {
                    **skill_data,
                    "trustMagnitude": new_tm,
                    "overallTrustGrade": new_grade,
                    "trustMagnitudeInputHash": new_hash,
                }
                named_map[skill_id] = fresh
                generic_node = generic_map.get(fresh.get("genericSkillRef"))
                withEffective = {**fresh, "evidence": inherited_evidence(fresh, generic_node)}
                new_apex = keepApexAttribution(old_apex, passesSuiteApexGate(
                    withEffective,
                    {"genericSkillMap": generic_map, "namedSkillMap": named_map},
                ))
            apex_same = (not refresh_apex) or old_apex == new_apex

            same_tm = old_tm is not None and abs(float(old_tm) - new_tm) < 0.005
            if same_tm and old_grade == new_grade and old_hash == new_hash and apex_same:
                suffix = ", apex status current" if refresh_apex else ""
                print(f"  {skill_id}: no change (TM already {new_tm}, hash valid{suffix})")
                unchanged += 1
                unchanged_ids.append(skill_id)
                continue

            old_tm_str = old_tm if old_tm is not None else "(none)"
            old_grade_str = old_grade if old_grade is not None else "(none)"
            apex_note = ""
            if refresh_apex and not apex_same:
                apex_note = f", apexGateStatus {old_apex if old_apex is not None else '(none)'} -> {new_apex}"
            print(f"  {skill_id}: TM {old_tm_str} -> {new_tm}, grade {old_grade_str} -> {new_grade}{apex_note}")
            changed += 1
            changed_ids.append(skill_id)

            if dry_run:
                continue

            skill_data["trustMagnitude"] = new_tm
            skill_data["overallTrustGrade"] = new_grade
            skill_data["trustMagnitudeInputHash"] = new_hash
            if refresh_apex:
                skill_data["apexGateStatus"] = new_apex
            skill_data["updatedAt"] = datetime.date.today().isoformat()
            _write_md(node_file, skill_data, body)

            append_skill_event(
                skill_id,
                "recalibrate_trust_magnitude",
                _get_contributor(),
                f"TM {old_tm_str} -> {new_tm}, grade {old_grade_str} -> {new_grade}{apex_note} "
                f"(gaia dev calibrate-trust-magnitude; Issue #1600"
                + (f"; event-driven restamp after {restamp_trigger}, recomputation only, star level unchanged; Issue #1642" if restamp_trigger else "")
                + ")",
                registry_path=registry_path,
            )

        mode = "[DRY RUN] " if dry_run else ""
        held_note = f", {len(held)} held for a governed decision" if held else ""
        print(f"\n{mode}calibrate-trust-magnitude complete: {changed} updated, {unchanged} unchanged{held_note}")

        if not dry_run and not getattr(args, "no_build", False):
            print("Regenerating registry and documentation...")
            _run_docs_build(registry_path)
        elif getattr(args, "no_build", False):
            print("Skipping documentation rebuild as requested (--no-build).")
        return {"changed": changed_ids, "unchanged": unchanged_ids, "held": held}

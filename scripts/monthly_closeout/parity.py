"""Public-surface and projection parity verification for monthly closeout."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .schema import parse_utc_timestamp

_DATE_ONLY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _resolved_stored_stars(row: dict[str, Any], fallback_key: str) -> Any:
    """Return ``storedStars`` when present, falling back to ``fallback_key`` only if absent."""
    stored = row.get("storedStars")
    return stored if stored is not None else row.get(fallback_key)


def _load_json_surface(
    repo_root: Path,
    rel_path: str,
    mismatches: list[dict[str, Any]],
) -> dict[str, Any] | None:
    target = repo_root / rel_path
    if not target.is_file():
        mismatches.append(
            {
                "surface": rel_path,
                "kind": "missing-surface",
                "detail": f"Required projection file not found: {rel_path}",
            }
        )
        return None
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        mismatches.append(
            {
                "surface": rel_path,
                "kind": "invalid-json",
                "detail": f"Failed to parse JSON in {rel_path}: {exc}",
            }
        )
        return None
    if not isinstance(data, dict):
        mismatches.append(
            {
                "surface": rel_path,
                "kind": "invalid-shape",
                "detail": f"Expected JSON object in {rel_path}",
            }
        )
        return None
    return data


def _check_generated_at(
    surface_name: str,
    data: dict[str, Any],
    now_utc: datetime,
    mismatches: list[dict[str, Any]],
    *,
    allow_date_only: bool = False,
) -> None:
    raw = data.get("generatedAt")
    if not isinstance(raw, str) or not raw.strip():
        mismatches.append(
            {
                "surface": surface_name,
                "kind": "missing-generated-at",
                "detail": "Missing generatedAt timestamp",
            }
        )
        return

    raw = raw.strip()
    try:
        if allow_date_only and _DATE_ONLY_RE.fullmatch(raw):
            ts = datetime.strptime(raw, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        else:
            ts = parse_utc_timestamp(raw)
    except ValueError as exc:
        mismatches.append(
            {
                "surface": surface_name,
                "kind": "invalid-generated-at",
                "detail": f"Invalid generatedAt {raw!r}: {exc}",
            }
        )
        return

    if ts > now_utc:
        mismatches.append(
            {
                "surface": surface_name,
                "kind": "future-generated-at",
                "detail": f"generatedAt {raw!r} is in the future relative to run time",
            }
        )


def _index_ledger_rows(
    ledger_rows: Any,
    mismatches: list[dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    by_id: dict[str, dict[str, Any]] = {}
    if not isinstance(ledger_rows, list):
        mismatches.append(
            {
                "surface": "docs/graph/ledger/data.json",
                "kind": "invalid-rows",
                "detail": "ledger rows must be a list",
            }
        )
        return by_id

    for idx, row in enumerate(ledger_rows):
        if not isinstance(row, dict):
            mismatches.append(
                {
                    "surface": "docs/graph/ledger/data.json",
                    "kind": "invalid-row",
                    "detail": f"ledger row[{idx}] is not an object",
                }
            )
            continue
        skill_id = row.get("skillId")
        if not isinstance(skill_id, str) or not skill_id:
            mismatches.append(
                {
                    "surface": "docs/graph/ledger/data.json",
                    "kind": "missing-skill-id",
                    "detail": f"ledger row[{idx}] missing skillId",
                }
            )
            continue
        if skill_id in by_id:
            mismatches.append(
                {
                    "surface": "docs/graph/ledger/data.json",
                    "kind": "duplicate-skill-id",
                    "skillId": skill_id,
                    "detail": f"Duplicate skillId {skill_id!r} in ledger rows",
                }
            )
        by_id[skill_id] = row
    return by_id


def check_source_projection_parity(
    repo_root: Path,
    coverage_manifest: dict[str, Any],
    now_utc: datetime,
) -> dict[str, Any]:
    """Verify parity across canonical named records, ledger, leaderboard, and named index."""
    if not isinstance(now_utc, datetime) or now_utc.tzinfo is None:
        raise ValueError("now_utc must be a timezone-aware datetime")
    run_utc = now_utc.astimezone(timezone.utc)

    root = Path(repo_root)
    checked_surfaces = [
        "docs/graph/ledger/data.json",
        "docs/api/v1/leaderboard.json",
        "docs/graph/named/index.json",
    ]
    mismatches: list[dict[str, Any]] = []

    ledger = _load_json_surface(root, "docs/graph/ledger/data.json", mismatches)
    leaderboard = _load_json_surface(root, "docs/api/v1/leaderboard.json", mismatches)
    named_index = _load_json_surface(root, "docs/graph/named/index.json", mismatches)

    if ledger is not None:
        _check_generated_at("docs/graph/ledger/data.json", ledger, run_utc, mismatches)
    if leaderboard is not None:
        _check_generated_at("docs/api/v1/leaderboard.json", leaderboard, run_utc, mismatches)
    if named_index is not None:
        _check_generated_at(
            "docs/graph/named/index.json",
            named_index,
            run_utc,
            mismatches,
            allow_date_only=True,
        )

    canonical_named: dict[str, dict[str, Any]] = {
        rec["id"]: rec
        for rec in coverage_manifest.get("records", [])
        if rec.get("kind") == "named" and rec.get("disposition") != "missing-coverage"
    }

    ledger_by_id: dict[str, dict[str, Any]] = {}
    if ledger is not None:
        ledger_by_id = _index_ledger_rows(ledger.get("rows"), mismatches)

    lb_rows_checked = 0
    if leaderboard is not None:
        lb_rows = leaderboard.get("rows")
        if not isinstance(lb_rows, list):
            mismatches.append(
                {
                    "surface": "docs/api/v1/leaderboard.json",
                    "kind": "invalid-rows",
                    "detail": "leaderboard rows must be a list",
                }
            )
        else:
            seen_ids: set[str] = set()
            prev_tm: float | None = None
            grade_counts = {"S": 0, "A": 0, "B": 0, "C": 0, "ungraded": 0}
            non_redacted_count = 0

            for idx, row in enumerate(lb_rows):
                if not isinstance(row, dict):
                    mismatches.append(
                        {
                            "surface": "docs/api/v1/leaderboard.json",
                            "kind": "invalid-row",
                            "detail": f"leaderboard row[{idx}] is not an object",
                        }
                    )
                    continue
                if row.get("redacted") is True:
                    continue

                non_redacted_count += 1
                skill_id = row.get("id")
                if not isinstance(skill_id, str) or not skill_id:
                    mismatches.append(
                        {
                            "surface": "docs/api/v1/leaderboard.json",
                            "kind": "missing-id",
                            "detail": f"leaderboard row[{idx}] missing id",
                        }
                    )
                    continue

                if skill_id in seen_ids:
                    mismatches.append(
                        {
                            "surface": "docs/api/v1/leaderboard.json",
                            "kind": "duplicate-id",
                            "skillId": skill_id,
                            "detail": f"Duplicate id {skill_id!r} in leaderboard",
                        }
                    )
                seen_ids.add(skill_id)
                lb_rows_checked += 1

                tm_val = row.get("trustMagnitude")
                if not isinstance(tm_val, (int, float)) or isinstance(tm_val, bool):
                    mismatches.append(
                        {
                            "surface": "docs/api/v1/leaderboard.json",
                            "kind": "invalid-tm",
                            "skillId": skill_id,
                            "detail": f"Non-numeric trustMagnitude {tm_val!r}",
                        }
                    )
                else:
                    tm_float = float(tm_val)
                    if prev_tm is not None and tm_float > prev_tm + 1e-9:
                        mismatches.append(
                            {
                                "surface": "docs/api/v1/leaderboard.json",
                                "kind": "unsorted-leaderboard",
                                "skillId": skill_id,
                                "detail": (
                                    f"Leaderboard not sorted descending at {skill_id!r}: "
                                    f"{tm_float} > previous {prev_tm}"
                                ),
                            }
                        )
                    prev_tm = tm_float

                grade = row.get("grade")
                if grade in grade_counts:
                    grade_counts[grade] += 1

                if ledger is not None:
                    ld_row = ledger_by_id.get(skill_id)
                    if ld_row is None:
                        mismatches.append(
                            {
                                "surface": "docs/api/v1/leaderboard.json",
                                "kind": "missing-in-ledger",
                                "skillId": skill_id,
                                "detail": f"{skill_id!r} present in leaderboard but missing from ledger",
                            }
                        )
                    else:
                        ld_tm = ld_row.get("tm")
                        if (
                            isinstance(tm_val, (int, float))
                            and not isinstance(tm_val, bool)
                            and isinstance(ld_tm, (int, float))
                            and not isinstance(ld_tm, bool)
                        ):
                            if abs(float(tm_val) - float(ld_tm)) > 0.02:
                                mismatches.append(
                                    {
                                        "surface": "leaderboard<->ledger",
                                        "kind": "tm-mismatch",
                                        "skillId": skill_id,
                                        "detail": f"TM mismatch for {skill_id}: leaderboard={tm_val}, ledger={ld_tm}",
                                    }
                                )
                        else:
                            mismatches.append(
                                {
                                    "surface": "leaderboard<->ledger",
                                    "kind": "tm-mismatch",
                                    "skillId": skill_id,
                                    "detail": f"Invalid TM comparison for {skill_id}: leaderboard={tm_val!r}, ledger={ld_tm!r}",
                                }
                            )

                        if row.get("grade") != ld_row.get("grade"):
                            mismatches.append(
                                {
                                    "surface": "leaderboard<->ledger",
                                    "kind": "grade-mismatch",
                                    "skillId": skill_id,
                                    "detail": f"Grade mismatch for {skill_id}: leaderboard={row.get('grade')!r}, ledger={ld_row.get('grade')!r}",
                                }
                            )

                        lb_level = row.get("level")
                        ld_current = ld_row.get("currentStars")
                        if lb_level is not None and ld_current is not None and lb_level != ld_current:
                            mismatches.append(
                                {
                                    "surface": "leaderboard<->ledger",
                                    "kind": "stars-mismatch",
                                    "skillId": skill_id,
                                    "detail": (
                                        f"Effective stars mismatch for {skill_id}: "
                                        f"leaderboard.level={lb_level!r}, ledger.currentStars={ld_current!r}"
                                    ),
                                }
                            )

                        lb_stored = _resolved_stored_stars(row, "level")
                        ld_stored = _resolved_stored_stars(ld_row, "currentStars")
                        if lb_stored != ld_stored:
                            mismatches.append(
                                {
                                    "surface": "leaderboard<->ledger",
                                    "kind": "stars-mismatch",
                                    "skillId": skill_id,
                                    "detail": (
                                        f"Stored stars mismatch for {skill_id}: "
                                        f"leaderboard={lb_stored!r}, ledger={ld_stored!r}"
                                    ),
                                }
                            )

                        if bool(row.get("origin")) != bool(ld_row.get("origin")):
                            mismatches.append(
                                {
                                    "surface": "leaderboard<->ledger",
                                    "kind": "origin-mismatch",
                                    "skillId": skill_id,
                                    "detail": f"Origin mismatch for {skill_id}: leaderboard={row.get('origin')!r}, ledger={ld_row.get('origin')!r}",
                                }
                            )

                canonical = canonical_named.get(skill_id)
                if canonical is not None:
                    lb_stored = _resolved_stored_stars(row, "level")
                    if canonical.get("level") != lb_stored:
                        mismatches.append(
                            {
                                "surface": "canonical<->leaderboard",
                                "kind": "canonical-level-mismatch",
                                "skillId": skill_id,
                                "detail": f"Level mismatch for {skill_id}: canonical={canonical.get('level')!r}, leaderboard={lb_stored!r}",
                            }
                        )

            dist = leaderboard.get("distribution")
            if isinstance(dist, dict):
                if "total" in dist and dist["total"] != non_redacted_count:
                    mismatches.append(
                        {
                            "surface": "docs/api/v1/leaderboard.json",
                            "kind": "distribution-mismatch",
                            "detail": f"distribution.total={dist['total']} != row count {non_redacted_count}",
                        }
                    )
                for grade_key in ("S", "A", "B", "C", "ungraded"):
                    if grade_key in dist and dist[grade_key] != grade_counts[grade_key]:
                        mismatches.append(
                            {
                                "surface": "docs/api/v1/leaderboard.json",
                                "kind": "distribution-mismatch",
                                "detail": (
                                    f"distribution[{grade_key!r}]={dist[grade_key]} != "
                                    f"actual {grade_counts[grade_key]}"
                                ),
                            }
                        )

    if ledger is not None:
        for skill_id, ld_row in ledger_by_id.items():
            canonical = canonical_named.get(skill_id)
            if canonical is not None:
                ld_stored = _resolved_stored_stars(ld_row, "currentStars")
                if canonical.get("level") != ld_stored:
                    mismatches.append(
                        {
                            "surface": "canonical<->ledger",
                            "kind": "canonical-level-mismatch",
                            "skillId": skill_id,
                            "detail": f"Level mismatch for {skill_id}: canonical={canonical.get('level')!r}, ledger={ld_stored!r}",
                        }
                    )

    origin_entries_checked = 0
    if named_index is not None:
        origin_standings = named_index.get("originStandings")
        if not isinstance(origin_standings, dict):
            mismatches.append(
                {
                    "surface": "docs/graph/named/index.json",
                    "kind": "invalid-origin-standings",
                    "detail": "originStandings must be an object mapping genericId -> entries",
                }
            )
        else:
            for generic_id, entries in origin_standings.items():
                if not isinstance(entries, list):
                    mismatches.append(
                        {
                            "surface": "docs/graph/named/index.json",
                            "kind": "invalid-origin-standings-bucket",
                            "detail": f"originStandings[{generic_id!r}] must be a list",
                        }
                    )
                    continue
                for entry in entries:
                    if not isinstance(entry, dict):
                        mismatches.append(
                            {
                                "surface": "docs/graph/named/index.json",
                                "kind": "invalid-origin-entry",
                                "detail": f"Non-object entry in originStandings[{generic_id!r}]",
                            }
                        )
                        continue
                    origin_entries_checked += 1
                    if entry.get("redacted") is True:
                        continue
                    skill_id = entry.get("id")
                    if not isinstance(skill_id, str) or not skill_id:
                        mismatches.append(
                            {
                                "surface": "docs/graph/named/index.json",
                                "kind": "missing-origin-entry-id",
                                "detail": f"Non-redacted originStandings entry in {generic_id!r} missing id",
                            }
                        )
                        continue
                    canonical = canonical_named.get(skill_id)
                    if canonical is None:
                        mismatches.append(
                            {
                                "surface": "docs/graph/named/index.json",
                                "kind": "stale-origin-entry",
                                "skillId": skill_id,
                                "detail": f"originStandings references unknown/unreviewed named skill {skill_id!r}",
                            }
                        )
                        continue
                    if entry.get("level") != canonical.get("level"):
                        mismatches.append(
                            {
                                "surface": "docs/graph/named/index.json",
                                "kind": "origin-level-mismatch",
                                "skillId": skill_id,
                                "detail": (
                                    f"originStandings level for {skill_id!r} is {entry.get('level')!r}, "
                                    f"canonical is {canonical.get('level')!r}"
                                ),
                            }
                        )
                    if canonical.get("status") is not None and entry.get("status") != canonical.get("status"):
                        mismatches.append(
                            {
                                "surface": "docs/graph/named/index.json",
                                "kind": "origin-status-mismatch",
                                "skillId": skill_id,
                                "detail": (
                                    f"originStandings status for {skill_id!r} is {entry.get('status')!r}, "
                                    f"canonical is {canonical.get('status')!r}"
                                ),
                            }
                        )

    return {
        "passed": len(mismatches) == 0,
        "mismatches": mismatches,
        "checkedSurfaces": checked_surfaces,
        "summary": {
            "mismatchCount": len(mismatches),
            "leaderboardRowsChecked": lb_rows_checked,
            "ledgerRowsChecked": len(ledger_by_id),
            "originStandingsEntriesChecked": origin_entries_checked,
        },
    }

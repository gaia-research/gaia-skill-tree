"""Read-only inspection verbs for the Arbor ledger: `status` and `lint`.

Neither verb writes anything and neither takes the store lock. `status` reads the
immutable sources, pins and instruction observations through the existing
loaders and reports what the ledger knows. `lint` runs the existing contract
validation on one record file and then adds advisory checks that the contracts
deliberately do not make.

The status report is a CLI report, not a ledger contract; no schema file backs it.
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

from gaia_cli.arbor import (
    DECLARATION_SCHEMA,
    EDGE_DECLARATION_SCHEMA,
    EDGE_INTERPRETATION_SCHEMA,
    EDGE_OBSERVATION_SCHEMA,
    INTERPRETATION_SCHEMA,
    RECEIPT_SCHEMA,
    SOURCE_DIRECTORIES,
    ArborError,
    allSourceRecords,
    arborRoot,
    buildEdgeIndex,
    buildProfiles,
    contentDigest,
    identityState,
    readJson,
    sourcePath,
    sourceSubjects,
    subjectApplicability,
    validateRecord,
)

statusReport = "gaia.arbor-status/v1"
lintReport = "gaia.arbor-lint/v1"

# Whole words and phrases that read as a conclusion. A conclusion-free record
# (receipt, edge observation) states what was run and measured, and leaves the
# reading to a governed interpretation. One list, used by lint rule (d).
conclusionWords = (
    "confirms",
    "confirmed",
    "proves",
    "proved",
    "shows that",
    "demonstrates",
    "better",
    "worse",
    "superior",
    "inferior",
    "outperforms",
    "improves",
    "improved",
    "significant",
    "significantly",
    "effective",
    "ineffective",
    "wins",
    "fails to",
)
conclusionPattern = re.compile(
    r"(?<![A-Za-z0-9])("
    + "|".join(r"\s+".join(map(re.escape, word.split())) for word in conclusionWords)
    + r")(?![A-Za-z0-9])",
    re.IGNORECASE,
)

# Same citation grammar the baseline check in arbor.py reads from authority.basis.
basisPattern = re.compile(
    r"([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)@([a-f0-9]{40}):(\S+?) \(sha256 ([a-f0-9]{64})"
)

agentTokens = frozenset(
    {
        "agent", "subagent", "assistant", "bot", "model", "llm", "ai", "claude",
        "sonnet", "opus", "haiku", "fable", "gpt", "chatgpt", "codex", "gemini",
        "copilot", "jules", "hermes", "terra", "orchestrator",
    }
)
personTokens = frozenset({"human", "person", "owner", "founder", "maintainer"})

observationSchemas = {RECEIPT_SCHEMA, EDGE_OBSERVATION_SCHEMA}
declarationSchemas = {DECLARATION_SCHEMA, EDGE_DECLARATION_SCHEMA}
interpretationSchemas = {INTERPRETATION_SCHEMA, EDGE_INTERPRETATION_SCHEMA}


def tally(values) -> dict:
    counts: dict = {}
    for value in values:
        counts[value] = counts.get(value, 0) + 1
    return dict(sorted(counts.items()))


def subjectKey(subject: dict) -> tuple[str, str]:
    return (subject["id"], subject["contentSha256"])


def inapplicableReason(applicability: dict) -> str:
    if applicability["canonical"] != "behavior-equivalent":
        return applicability["canonical"]
    return applicability["instruction"]["status"]


def buildStatus(registryRoot, subject: str | None = None) -> dict:
    """Return the `gaia.arbor-status/v1` report. Reads only; writes nothing."""

    sources = allSourceRecords(registryRoot)
    state = identityState(registryRoot, sources)
    pins = state["pins"]
    profiles = buildProfiles(
        sources[DECLARATION_SCHEMA],
        sources[RECEIPT_SCHEMA],
        sources[INTERPRETATION_SCHEMA],
        registryRoot,
    )
    edgeIndex = buildEdgeIndex(registryRoot, sources, state)

    keys = sorted(set(pins) | sourceSubjects(sources))
    applicability = {
        key: subjectApplicability({"id": key[0], "contentSha256": key[1]}, state, registryRoot)
        for key in keys
    }
    inapplicable = [
        {
            "id": key[0],
            "contentSha256": key[1],
            "canonical": applicability[key]["canonical"],
            "instructionStatus": applicability[key]["instruction"]["status"],
            "reason": inapplicableReason(applicability[key]),
        }
        for key in keys
        if not applicability[key]["applicable"]
    ]

    claims = []
    for profile in sorted(profiles.values(), key=lambda item: subjectKey(item["skill"])):
        for claim in profile["claims"]:
            claims.append(
                {
                    "kind": "claim",
                    "subject": profile["skill"],
                    "claimId": claim["id"],
                    "facet": claim["facet"],
                    "support": claim["support"],
                    "declarationSource": claim["declarationSource"],
                    "observationSources": sorted(claim["benchmarkSources"]),
                    "interpretationSource": claim["interpretationSource"],
                }
            )
    edgeObservations = sources[EDGE_OBSERVATION_SCHEMA]
    edges = []
    for entry in edgeIndex["edges"]:
        # The index lists an active interpretation's observations only; the report
        # counts every observation that targets the claim.
        edges.append(
            {
                "kind": "edge",
                "edgeKey": entry["edgeKey"],
                "pair": entry["pair"],
                "relation": entry["relation"],
                "claimId": entry["target"]["claimId"],
                "support": entry["support"],
                "declarationSource": entry["declarationSource"],
                "observationSources": sorted(
                    digest
                    for digest, observation in edgeObservations.items()
                    if observation["target"] == entry["target"]
                ),
                "interpretationSource": entry["interpretationSource"],
                "pairApplicable": entry["pairApplicable"],
            }
        )

    def itemSubjects(item: dict) -> list[dict]:
        if item["kind"] == "claim":
            return [item["subject"]]
        return [item["pair"]["from"], item["pair"]["to"]]

    def inapplicableSubjects(item: dict) -> list[dict]:
        found = []
        for endpoint in itemSubjects(item):
            key = subjectKey(endpoint)
            if key in applicability and not applicability[key]["applicable"]:
                found.append(
                    {
                        "id": endpoint["id"],
                        "contentSha256": endpoint["contentSha256"],
                        "reason": inapplicableReason(applicability[key]),
                    }
                )
            elif key not in applicability:
                found.append(
                    {"id": endpoint["id"], "contentSha256": endpoint["contentSha256"], "reason": "unpinned"}
                )
        return found

    def selected(item: dict) -> bool:
        return subject is None or any(endpoint["id"] == subject for endpoint in itemSubjects(item))

    scoped = [item for item in claims + edges if selected(item)]
    if subject is not None and not scoped and not any(key[0] == subject for key in keys):
        raise ArborError(f"no Arbor records for subject {subject}")

    def brief(item: dict) -> dict:
        shown = {
            name: item[name]
            for name in (
                "kind", "subject", "edgeKey", "pair", "relation", "claimId",
                "support", "declarationSource", "observationSources", "interpretationSource",
            )
            if name in item
        }
        return shown

    awaiting = [
        brief(item)
        for item in scoped
        if item["observationSources"] and item["interpretationSource"] is None
    ]
    backlog = [brief(item) for item in scoped if not item["observationSources"]]
    withObservations = []
    withoutObservations = []
    for item in scoped:
        reasons = inapplicableSubjects(item)
        if not reasons:
            continue
        entry = brief(item)
        entry["inapplicableSubjects"] = reasons
        (withObservations if item["observationSources"] else withoutObservations).append(entry)

    report = {
        "report": statusReport,
        "scope": {"subject": subject},
        "subjects": {
            "pinned": len(pins),
            "evaluated": len(keys),
            "applicable": len(keys) - len(inapplicable),
            "inapplicable": inapplicable,
        },
        "declarations": {
            "count": len(sources[DECLARATION_SCHEMA]),
            "claims": len(claims),
            "claimsByFacet": tally(item["facet"] for item in claims),
            "claimsBySupport": tally(item["support"] for item in claims),
        },
        "receipts": len(sources[RECEIPT_SCHEMA]),
        "interpretations": len(sources[INTERPRETATION_SCHEMA]),
        "edges": {
            "declarations": len(sources[EDGE_DECLARATION_SCHEMA]),
            "claims": len(edges),
            "byRelation": tally(item["relation"] for item in edges),
            "bySupport": tally(item["support"] for item in edges),
            "observations": len(edgeObservations),
            "interpretations": len(sources[EDGE_INTERPRETATION_SCHEMA]),
            "pairsEvaluated": edgeIndex["coverage"]["pairsEvaluated"],
        },
        "awaitingCurator": awaiting,
        "researchBacklog": {"count": len(backlog), "items": backlog},
        "staleOrInapplicable": {
            "withObservations": withObservations,
            "withoutObservations": withoutObservations,
        },
    }
    if subject is not None:
        report["subject"] = {
            "id": subject,
            "pins": [
                {
                    "contentSha256": key[1],
                    "behavioralSha256": pins[key]["identity"]["behavioralSha256"] if key in pins else None,
                    "instruction": pins[key]["instruction"] if key in pins else None,
                    "applicability": applicability[key],
                }
                for key in keys
                if key[0] == subject
            ],
            "claims": [item for item in claims if item["subject"]["id"] == subject],
            "edges": [
                item
                for item in edges
                if subject in (item["pair"]["from"]["id"], item["pair"]["to"]["id"])
            ],
        }
    return report


def short(digest: str | None) -> str:
    return "none" if digest is None else digest[:12]


def itemLabel(item: dict) -> str:
    if item["kind"] == "claim":
        return f"claim {item['subject']['id']}#{item['claimId']}"
    pair = item["pair"]
    return f"edge {pair['from']['id']} -> {pair['to']['id']} {item['relation']} #{item['claimId']}"


def renderStatus(report: dict) -> str:
    lines = []
    scope = report["scope"]["subject"]
    lines.append("Arbor status" + (f" (subject {scope})" if scope else ""))
    subjects = report["subjects"]
    lines.append(
        f"subjects      pinned {subjects['pinned']}, applicable {subjects['applicable']} "
        f"of {subjects['evaluated']}, not applicable {len(subjects['inapplicable'])}"
    )
    for entry in subjects["inapplicable"]:
        lines.append(
            f"  not applicable  {entry['id']}@{short(entry['contentSha256'])}  "
            f"{entry['instructionStatus']} (canonical {entry['canonical']})"
        )
    declarations = report["declarations"]
    facets = ", ".join(f"{name} {count}" for name, count in declarations["claimsByFacet"].items())
    lines.append(
        f"declarations  {declarations['count']} declarations, {declarations['claims']} claims"
        + (f" ({facets})" if facets else "")
    )
    support = ", ".join(f"{name} {count}" for name, count in declarations["claimsBySupport"].items())
    lines.append(f"claim support {support or 'none'}")
    lines.append(f"receipts      {report['receipts']}")
    lines.append(f"interpretations {report['interpretations']}")
    edges = report["edges"]
    lines.append(
        f"edges         {edges['declarations']} declarations, {edges['claims']} claims, "
        f"{edges['observations']} observations, {edges['interpretations']} interpretations, "
        f"pairsEvaluated {edges['pairsEvaluated']}"
    )
    lines.append(
        "  by relation "
        + (", ".join(f"{name} {count}" for name, count in edges["byRelation"].items()) or "none")
    )
    lines.append(
        "  by support  "
        + (", ".join(f"{name} {count}" for name, count in edges["bySupport"].items()) or "none")
    )
    awaiting = report["awaitingCurator"]
    lines.append(f"awaiting a curator: {len(awaiting)} (observed, no active interpretation)")
    for item in awaiting:
        digests = ", ".join(short(digest) for digest in item["observationSources"])
        lines.append(f"  {itemLabel(item)}  observations {digests}")
    backlog = report["researchBacklog"]
    lines.append(f"research backlog: {backlog['count']} (no observations)")
    if scope:
        for item in backlog["items"]:
            lines.append(f"  {itemLabel(item)}  support {item['support']}")
    stale = report["staleOrInapplicable"]
    lines.append(
        f"stale or inapplicable: {len(stale['withObservations'])} with observations "
        f"(retest or new declaration warranted), {len(stale['withoutObservations'])} without"
    )
    for item in stale["withObservations"]:
        reasons = "; ".join(f"{entry['id']}: {entry['reason']}" for entry in item["inapplicableSubjects"])
        lines.append(f"  {itemLabel(item)}  {reasons}")
    withoutReasons = tally(
        f"{entry['id']}: {entry['reason']}"
        for item in stale["withoutObservations"]
        for entry in item["inapplicableSubjects"]
    )
    for reason, count in withoutReasons.items():
        lines.append(f"  without observations  {reason} ({count})")
    detail = report.get("subject")
    if detail is not None:
        lines.append(f"subject {detail['id']}")
        for pin in detail["pins"]:
            applicable = pin["applicability"]
            lines.append(
                f"  pin {short(pin['contentSha256'])}  applicable {applicable['applicable']}  "
                f"canonical {applicable['canonical']}  instruction {applicable['instruction']['status']}"
            )
        for item in detail["claims"]:
            lines.append(
                f"  {itemLabel(item)}  {item['support']}  declaration {short(item['declarationSource'])}  "
                f"observations {', '.join(short(d) for d in item['observationSources']) or 'none'}  "
                f"interpretation {short(item['interpretationSource'])}"
            )
        for item in detail["edges"]:
            lines.append(
                f"  {itemLabel(item)}  {item['support']}  pairApplicable {item['pairApplicable']}  "
                f"observations {', '.join(short(d) for d in item['observationSources']) or 'none'}"
            )
    return "\n".join(lines)


def parseTime(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def splitContractError(message: str) -> list[dict]:
    """Turn a validateRecord message into one error per field path."""

    prefix = "invalid Arbor record: "
    if not message.startswith(prefix):
        return [{"path": "$", "message": message}]
    errors = []
    for part in message[len(prefix):].split("; "):
        path, separator, text = part.partition(": ")
        errors.append({"path": path, "message": text} if separator else {"path": "$", "message": part})
    return errors


def lintRecord(inputPath, registryRoot) -> dict:
    """Validate one record file and add advisory findings. Reads only; writes nothing."""

    report = {
        "report": lintReport,
        "record": str(inputPath),
        "schema": None,
        "digest": None,
        "errors": [],
        "warnings": [],
        "notes": [],
    }
    errors, warnings, notes = report["errors"], report["warnings"], report["notes"]
    try:
        record = readJson(Path(inputPath))
        report["schema"] = record.get("schema")
        schemaId = validateRecord(record, registryRoot)
    except ArborError as exc:
        errors.extend(splitContractError(str(exc)))
        return report
    report["digest"] = contentDigest(record)

    def warn(rule: str, path: str, message: str) -> None:
        warnings.append({"rule": rule, "path": path, "message": message})

    if schemaId in observationSchemas:
        for index, measurement in enumerate(record["measurements"]):
            base = f"$.measurements[{index}]"
            control, treatment = measurement["control"], measurement["treatment"]
            if "difference" in measurement:
                expected = treatment["value"] - control["value"]
                if abs(measurement["difference"] - expected) > 1e-9:
                    warn(
                        "a",
                        f"{base}.difference",
                        f"difference {measurement['difference']} does not equal treatment.value minus "
                        f"control.value ({treatment['value']} - {control['value']} = {expected})",
                    )
            if ("count" in control) != ("count" in treatment):
                armName = "control" if "count" in control else "treatment"
                warn("b", base, f"count is present on the {armName} arm only")

        sources = None
        try:
            sources = allSourceRecords(registryRoot)
        except ArborError as exc:
            notes.append({"path": "$", "message": f"store could not be read for rule (c): {exc}"})
        if sources is not None:
            declarationSchema = DECLARATION_SCHEMA if schemaId == RECEIPT_SCHEMA else EDGE_DECLARATION_SCHEMA
            target = sources[declarationSchema].get(record["target"]["declarationSha256"])
            if target is None:
                notes.append({"path": "$.target.declarationSha256", "message": "target declaration not in the store"})
            elif parseTime(record["provenance"]["observedAt"]) < parseTime(target["declaredAt"]):
                warn(
                    "c",
                    "$.provenance.observedAt",
                    f"observedAt {record['provenance']['observedAt']} is earlier than the target "
                    f"declaration's declaredAt {target['declaredAt']} (declaration-first in record time)",
                )

        scanned = [
            ("$.benchmark.id", record["benchmark"]["id"]),
            ("$.benchmark.version", record["benchmark"]["version"]),
            ("$.control.definition", record["control"]["definition"]),
            ("$.treatment.definition", record["treatment"]["definition"]),
        ]
        scanned += [
            (f"$.measurements[{index}].unit", measurement["unit"])
            for index, measurement in enumerate(record["measurements"])
        ]
        scanned += [
            (f"$.provenance.artifacts[{index}].uri", artifact["uri"])
            for index, artifact in enumerate(record["provenance"]["artifacts"])
        ]
        for path, text in scanned:
            for match in conclusionPattern.finditer(text):
                warn(
                    "d",
                    path,
                    f"conclusion-style wording {match.group(1)!r} in a conclusion-free record",
                )

        for field in ("uri", "sha256"):
            seen: dict[str, int] = {}
            for index, artifact in enumerate(record["provenance"]["artifacts"]):
                if artifact[field] in seen:
                    warn(
                        "e",
                        f"$.provenance.artifacts[{index}].{field}",
                        f"duplicate artifact {field} (same as artifacts[{seen[artifact[field]]}])",
                    )
                else:
                    seen[artifact[field]] = index

    if schemaId in declarationSchemas:
        for index, claim in enumerate(record["claims"]):
            if not basisPattern.search(claim["authority"]["basis"]):
                warn(
                    "f",
                    f"$.claims[{index}].authority.basis",
                    "cites no `<owner>/<repo>@<40-hex>:<path> (sha256 <64-hex>)` source; "
                    "a later `observe-instruction` baseline needs one",
                )

    if schemaId in interpretationSchemas:
        actor = record["authority"]["actor"]
        tokens = set(re.split(r"[^a-z0-9]+", actor.lower()))
        if tokens & agentTokens and not tokens & personTokens:
            warn(
                "g",
                "$.authority.actor",
                f"an interpretation is a curator act; this actor reads as an agent: {actor!r}",
            )

    if schemaId in SOURCE_DIRECTORIES:
        try:
            stored = sourcePath(arborRoot(registryRoot), schemaId, report["digest"])
            if stored.is_file():
                notes.append({"path": "$", "message": f"identical bytes are already stored (sha256:{report['digest']})"})
        except ArborError as exc:
            notes.append({"path": "$", "message": f"store path could not be checked: {exc}"})
    return report


def lintExitCode(report: dict, strict: bool) -> int:
    if report["errors"]:
        return 1
    return 1 if strict and report["warnings"] else 0


def renderLint(report: dict, strict: bool = False) -> str:
    lines = [f"Arbor lint {report['record']}"]
    if report["schema"]:
        lines.append(f"schema {report['schema']}" + (f"  sha256:{report['digest']}" if report["digest"] else ""))
    for entry in report["errors"]:
        lines.append(f"error    {entry['path']}  {entry['message']}")
    for entry in report["warnings"]:
        lines.append(f"warning  ({entry['rule']}) {entry['path']}  {entry['message']}")
    for entry in report["notes"]:
        lines.append(f"note     {entry['path']}  {entry['message']}")
    lines.append(
        f"{len(report['errors'])} error(s), {len(report['warnings'])} warning(s), "
        f"{len(report['notes'])} note(s)" + ("; strict" if strict else "")
    )
    return "\n".join(lines)


def toJson(report: dict) -> str:
    return json.dumps(report, indent=2, sort_keys=True)

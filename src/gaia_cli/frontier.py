"""Read-only validation and handoff helpers for Frontier challenger leads.

A lead is untrusted discovery input. This module deliberately has no verifier,
approval, registry mutation, trust, rank, or challenge-admission API.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import uuid
from typing import Any
from urllib.parse import urlsplit, urlunsplit

from jsonschema import Draft202012Validator, FormatChecker

DATA = Path(__file__).parent / "data" / "frontier"
SCHEMA = DATA / "challenger-lead-v1.1.schema.json"
REQUEST_SCHEMA = DATA / "frontier-verification-request-v1.schema.json"
EXPERIMENT_SCHEMA = DATA / "experiment-receipt-v1.schema.json"
EXPERIMENT_SCHEMA_V11 = DATA / "experiment-receipt-v1.1.schema.json"
META_VERIFICATION_SCHEMA = DATA / "meta-verification-v1.schema.json"
PROTOCOL_SCHEMA = DATA / "frontier-protocol-v1.schema.json"
DEFAULT_ARTIFACT_ROOT = "generated-output/frontier"
COMMITTED_ARTIFACT_ROOT = re.compile(r"evidence/frontier-challenges/[A-Za-z0-9][A-Za-z0-9._-]*/artifacts")
EXPERIMENT_RESULTS = ("supported", "contradicted", "inconclusive", "execution_failed")
UNIVERSAL_ARTIFACT_KEYS = ("experiment", "executionCheck", "requestId", "fixtureDigest", "protocolDigest")
VERSION_MISMATCH_RESULTS = {"inconclusive", "execution_failed"}
# Declaration for the pre-generic git-log-L protocol file, which stays byte-identical
# (its digest is bound into existing requests/receipts) and so declares nothing itself.
LEGACY_EXPERIMENTS = {
    "git-log-L-vs-graft-v1": {
        "id": "git-log-L-vs-graft-v1", "toolName": "Git", "runnerLabel": "Fixed Git fixture runner",
        "expectedArtifactKeys": list(UNIVERSAL_ARTIFACT_KEYS) + ["gitVersion", "output", "outputDigest"],
        "outputField": "output", "outputDigestField": "outputDigest",
        "versionProbe": {"field": "gitVersion", "pattern": r"git version (\S+)(?: .*)?", "label": "git --version", "crossCheckField": "executedVersion"},
        "outputNormalization": [[r"\b[0-9a-f]{40}\b", "<commit-id>"]],
        "resultRule": {"statement": "Legacy git-log-L rule: comparative results need native and target artifacts; a version mismatch permits only inconclusive or execution_failed.", "allowedResults": list(EXPERIMENT_RESULTS)},
    }
}
FORBIDDEN_AUTHORITY_FIELDS = {"verified", "verifiedBy", "approvedBy", "verificationReceipt", "confidence", "publicChallengeId", "challengeStatus", "verifierId", "actor", "signature", "admission"}


# A Meta verification record is a claim, so it may not carry any field that would read as an
# approval, admission, authentication or numeric/rank outcome. Matched case-insensitively at any depth.
POSITIVE_OUTCOMES = {"substantiated", "narrowed"}
META_VERIFICATION_V11 = "frontier-meta-verification-v1.1"
META_FORBIDDEN_FIELDS = {name.casefold() for name in FORBIDDEN_AUTHORITY_FIELDS} | {
    "approval", "approved", "admitted", "admittedby", "isverified", "verifiedflag", "authenticated", "trusted",
    "independent", "independentverified", "challengeadmitted", "contested", "resolved", "tm", "trustmagnitude",
    "stars", "level", "origin", "grade", "decision", "reviewer", "reviewedby", "issuer", "receiptissuer",
}


def canonical_source_url(value: str) -> str:
    """Normalize only safe HTTPS source URLs; reject credentials and fragments."""
    parts = urlsplit(value)
    if parts.scheme != "https" or not parts.hostname or parts.username or parts.password:
        raise ValueError("source URL must be credential-free HTTPS")
    path = re.sub(r"/{2,}", "/", parts.path).rstrip("/")
    return urlunsplit(("https", parts.netloc.lower(), path, parts.query, ""))


def validate_lead(data: dict[str, Any]) -> list[str]:
    """Return schema errors and reject caller-supplied authority assertions."""
    if not isinstance(data, dict):
        return ["lead must be a JSON object"]
    forged = sorted(FORBIDDEN_AUTHORITY_FIELDS.intersection(data))
    errors = [f"forbidden authority field: {key}" for key in forged]
    validator = Draft202012Validator(json.loads(SCHEMA.read_text(encoding="utf-8")), format_checker=FormatChecker())
    errors.extend(f"{'.'.join(map(str, error.absolute_path)) or '$'}: {error.message}" for error in validator.iter_errors(data))
    if isinstance(data.get("source"), dict):
        try:
            canonical_source_url(data["source"].get("url", ""))
        except (TypeError, ValueError) as exc:
            errors.append(f"source.url: {exc}")
    return sorted(errors)


def dedupe_key(data: dict[str, Any]) -> str:
    """Stable semantic key; observation timestamps do not make repeats unique."""
    identity = data["identity"]["name"].strip().casefold()
    version = str(data["identity"]["version"]).casefold()
    url = canonical_source_url(data["source"]["url"])
    task = " ".join(data["capability"]["task"].casefold().split())
    target = data["target"]["skillId"].casefold()
    target_revision = data["target"]["revision"].lower()
    return hashlib.sha256("\0".join((identity, version, url, task, target, target_revision, data["target"]["contentDigest"])).encode()).hexdigest()


def _canonical(data: Any) -> bytes:
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _sha(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def _validated_file(root: Path, relative: str) -> tuple[Path, bytes]:
    path = (root / relative).resolve()
    if not path.is_relative_to(root.resolve()) or not path.is_file():
        raise ValueError(f"required pinned file missing or outside checkout: {relative}")
    return path, path.read_bytes()


def create_verification_request(data: dict[str, Any], *, repo_root: str | Path, lead_path: str, protocol_path: str, fixture_path: str) -> dict[str, Any]:
    """Bind lead, captured source, actual canonical target, reviewed protocol and fixture."""
    errors = validate_lead(data)
    if errors:
        raise ValueError("invalid challenger lead: " + "; ".join(errors))
    root = Path(repo_root).resolve()
    target = data["target"]
    ref = target["skillId"]
    if target["kind"] == "named":
        parts = ref.split("/")
        if len(parts) != 2 or any(part in {".", ".."} or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", part) for part in parts):
            raise ValueError("named target identity is not a safe owner/slug")
        owner, slug = parts
        relative = f"registry/named/{owner}/{slug}.md"
        generic_id = _read_named_generic(root / relative)
        if generic_id != target.get("genericSkillId"):
            raise ValueError("target genericSkillId does not match named skill frontmatter")
        paths = [relative]
        generic_path = _find_generic(root, generic_id)
        paths.append(generic_path)
    else:
        paths = [_find_generic(root, ref)]
        generic_id = ref
    protocol_revision = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    revision = target["revision"]
    try:
        resolved = subprocess.check_output(["git", "-C", str(root), "rev-parse", "--verify", f"{revision}^{{commit}}"], text=True, stderr=subprocess.DEVNULL).strip()
    except subprocess.CalledProcessError:
        raise ValueError("lead target revision does not resolve to a commit in this repository") from None
    if resolved != revision:
        raise ValueError("lead target revision must be the full immutable commit id it resolves to")
    target_bytes = []
    for path in paths:
        _validated_file(root, path)
        pinned = subprocess.check_output(["git", "-C", str(root), "show", f"{revision}:{path}"])
        target_bytes.append(pinned)
    if target["kind"] == "named" and _read_named_generic_bytes(target_bytes[0], paths[0]) != generic_id:
        raise ValueError("pinned named target genericSkillRef does not match its lead")
    target_digest = _sha(_canonical({"paths": paths, "digests": [_sha(b) for b in target_bytes]}))
    if target.get("contentDigest") != _sha(target_bytes[0]):
        raise ValueError("lead target content digest does not match exact repository bytes")
    source_path, source_bytes = _validated_file(root, data["source"]["capturedBytesPath"])
    if _sha(source_bytes) != data["source"]["contentDigest"]:
        raise ValueError("captured source bytes digest mismatch")
    protocol, protocol_bytes = _validated_file(root, protocol_path)
    fixture, fixture_bytes = _validated_file(root, fixture_path)
    for relative, current in ((protocol_path, protocol_bytes), (fixture_path, fixture_bytes)):
        pinned = subprocess.check_output(["git", "-C", str(root), "show", f"{protocol_revision}:{relative}"])
        if current != pinned: raise ValueError(f"working experiment input differs from pinned revision: {relative}")
    lead_file, lead_bytes = _validated_file(root, lead_path)
    if json.loads(lead_bytes) != data:
        raise ValueError("lead file content does not match request input")
    claim_digest = _sha(_canonical({"claimId": data["claimId"], "claim": data["capability"], "comparison": data["comparison"]}))
    binding = {
        "schemaVersion": "frontier-verification-request-v1", "campaignId": data["campaignId"], "leadId": data["leadId"],
        "leadDigest": _sha(_canonical(data)), "claimId": data["claimId"], "claimDigest": claim_digest,
        "native": {"name": data["identity"]["name"], "version": data["identity"]["version"], "provider": data["source"]["provider"]},
        "source": {"url": data["source"]["url"], "contentDigest": _sha(source_bytes), "capturedBytesPath": data["source"]["capturedBytesPath"]},
        "target": {"kind": target["kind"], "skillId": ref, "genericSkillId": generic_id, "revision": revision, "contentDigest": target_digest, "path": paths[0]},
        "historyRef": f"git:{revision}",
        "protocol": {"path": protocol_path, "revision": protocol_revision, "contentDigest": _sha(protocol_bytes)},
        "fixture": {"path": fixture_path, "contentDigest": _sha(fixture_bytes)},
        "conditions": data["capability"]["conditions"],
    }
    request_id = _sha(_canonical(binding))
    result = {"schemaVersion": binding["schemaVersion"], "requestId": request_id, **{k:v for k,v in binding.items() if k != "schemaVersion"}, "createdAtUTC": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")}
    errors = _validate_schema(result, REQUEST_SCHEMA)
    if errors: raise ValueError("invalid verification request: " + "; ".join(errors))
    return result


def _read_named_generic(path: Path) -> str:
    return _read_named_generic_bytes(path.read_bytes(), f"{path.parent.name}/{path.stem}")


def _read_named_generic_bytes(raw: bytes, identity_path: str) -> str:
    import yaml

    from gaia_cli.frontmatter import splitRecordFences
    text = raw.decode("utf-8")
    if not text.startswith("---\n"): raise ValueError("named target has no frontmatter")
    meta = yaml.safe_load(splitRecordFences(text)[0])
    expected_id = identity_path.removeprefix("registry/named/").removesuffix(".md")
    if not isinstance(meta, dict) or not meta.get("id") or not meta.get("genericSkillRef"):
        raise ValueError("named target lacks canonical identity/reference")
    if meta["id"] != expected_id: raise ValueError("named target identity mismatch")
    return meta["genericSkillRef"]


def _find_generic(root: Path, skill_id: str) -> str:
    for path in (root / "registry/nodes").rglob("*.json"):
        try: node = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError): continue
        if node.get("id") == skill_id: return path.relative_to(root).as_posix()
    raise ValueError(f"target generic skill does not exist: {skill_id}")


def _validate_schema(data: dict[str, Any], schema_path: Path) -> list[str]:
    validator = Draft202012Validator(json.loads(schema_path.read_text(encoding="utf-8")), format_checker=FormatChecker())
    return sorted(f"{'.'.join(map(str,e.absolute_path)) or '$'}: {e.message}" for e in validator.iter_errors(data))


def validate_request(request: dict[str, Any]) -> list[str]:
    errors = _validate_schema(request, REQUEST_SCHEMA)
    if errors: return errors
    binding = {k:v for k,v in request.items() if k not in {"requestId", "createdAtUTC"}}
    if request["requestId"] != _sha(_canonical(binding)):
        errors.append("requestId does not match immutable request content")
    return errors


def validate_experiment_receipt(receipt: dict[str, Any], request: dict[str, Any], *, repo_root: str | Path | None = None, artifact_root: str = DEFAULT_ARTIFACT_ROOT) -> list[str]:
    """Check binding and output-file integrity; result remains untrusted and never means admission.

    `artifact_root` names the repo-relative directory every output must live under:
    `generated-output/frontier` (default) or a committed bundle's
    `evidence/frontier-challenges/<id>/artifacts`, so archived bundles re-validate.
    """
    is_v11 = isinstance(receipt, dict) and receipt.get("schemaVersion") == "frontier-experiment-receipt-v1.1"
    errors = _validate_schema(receipt, EXPERIMENT_SCHEMA_V11 if is_v11 else EXPERIMENT_SCHEMA)
    request_errors = validate_request(request)
    errors.extend(f"request: {error}" for error in request_errors)
    if not isinstance(receipt, dict) or request_errors:
        return sorted(set(errors))
    links = {"campaignId": request["campaignId"], "nativeVersion": request["native"]["version"], "requestId": request["requestId"], "leadDigest": request["leadDigest"], "claimDigest": request["claimDigest"], "sourceDigest": request["source"]["contentDigest"], "targetDigest": request["target"]["contentDigest"], "targetRevision": request["target"]["revision"], "historyRef": request["historyRef"], "protocolDigest": request["protocol"]["contentDigest"], "fixtureDigest": request["fixture"]["contentDigest"]}
    if is_v11:
        # nativeVersion reports what actually ran; the request's version is claim provenance only.
        links["nativeVersion"] = receipt.get("executedVersion")
        links["documentedVersion"] = request["native"]["version"]
    errors.extend(f"cross-binding mismatch: {key}" for key, value in links.items() if receipt.get(key) != value)
    if is_v11 and receipt.get("documentedVersion") != receipt.get("executedVersion"):
        if receipt.get("result") not in VERSION_MISMATCH_RESULTS:
            errors.append("documented and executed versions differ: only inconclusive or execution_failed is permitted")
        if not any(isinstance(x, str) and "differs from documented version" in x for x in receipt.get("limitations", [])):
            errors.append("documented and executed versions differ: limitation entry required")
    outputs = receipt.get("outputs", [])
    labels = {item.get("label") for item in outputs if isinstance(item, dict)}
    if receipt.get("result") in {"supported", "contradicted"}:
        if not {"native", "target"}.issubset(labels):
            errors.append("comparative outcome requires actual native and target output artifacts")
        if repo_root is None:
            errors.append("comparative outcome requires local output integrity verification")
    if outputs and repo_root is None:
        errors.append("output artifacts require local integrity verification")
    if receipt.get("traces") and repo_root is None:
        errors.append("trace artifacts require local integrity verification")
    if repo_root is not None:
        root = Path(repo_root).resolve()
        resolved_outputs = []
        for item in outputs:
            try:
                relative = item["path"]
                if Path(relative).as_posix() != relative:
                    errors.append(f"output artifact path is not normalized: {relative}")
                path = resolve_artifact(root, relative, artifact_root)
                _, raw = _validated_file(root, relative)
                resolved_outputs.append(path)
                if _sha(raw) != item.get("contentDigest"):
                    errors.append(f"output artifact digest mismatch: {item.get('label')}")
            except (KeyError, TypeError, ValueError) as exc:
                if "descendant" in str(exc):
                    errors.append(f"output artifact is outside {artifact_root}")
                else:
                    errors.append(f"invalid output artifact: {exc}")
        if len(set(resolved_outputs)) != len(resolved_outputs):
            errors.append("output artifacts alias each other")
        errors.extend(_check_receipt_traces(receipt, root, artifact_root, set(resolved_outputs)))
        try:
            pinned = pinned_declaration(root, request)
            if receipt.get("result") not in pinned["resultRule"]["allowedResults"]:
                errors.append("result is not permitted by the pinned protocol result rule")
            if "experimentId" in receipt and receipt["experimentId"] != pinned["id"]:
                errors.append("experimentId does not match the pinned protocol")
        except ValueError as exc:
            errors.append(f"pinned protocol check failed: {exc}")
    return sorted(set(errors))


def _check_receipt_traces(receipt: dict[str, Any], root: Path, artifact_root: str, output_paths: set[Path]) -> list[str]:
    """Trace artifacts a receipt binds are integrity-checked like outputs; their content stays declared, not authenticated."""
    errors: list[str] = []
    seen: set[Path] = set()
    labels: set[Any] = set()
    for item in receipt.get("traces", []) or []:
        label = item.get("label") if isinstance(item, dict) else None
        if label in labels:
            errors.append(f"duplicate trace label: {label}")
        labels.add(label)
        try:
            relative = item["path"]
            if Path(relative).as_posix() != relative:
                errors.append(f"trace artifact path is not normalized: {relative}")
            path = resolve_artifact(root, relative, artifact_root)
            _, raw = _validated_file(root, relative)
            if _sha(raw) != item.get("contentDigest"):
                errors.append(f"trace artifact digest mismatch: {label}")
            if path in output_paths or path in seen:
                errors.append(f"trace artifact aliases another artifact: {label}")
            seen.add(path)
        except (KeyError, TypeError, ValueError) as exc:
            errors.append(f"invalid trace artifact: {exc}")
    return errors


def _artifact_base(root: Path, artifact_root: str) -> Path:
    """Resolve a permitted artifact root; refuse unknown roots and symlinked components."""
    if artifact_root != DEFAULT_ARTIFACT_ROOT and not COMMITTED_ARTIFACT_ROOT.fullmatch(str(artifact_root)):
        raise ValueError("artifact_root must be generated-output/frontier or evidence/frontier-challenges/<id>/artifacts")
    current = root
    for part in Path(artifact_root).parts:
        current = current / part
        if current.is_symlink():
            raise ValueError("artifact_root must not contain symlinks")
    resolved = current.resolve()
    if not resolved.is_relative_to(root.resolve()):
        raise ValueError("artifact_root is outside checkout")
    return resolved


def resolve_artifact(root: str | Path, relative: str, artifact_root: str = DEFAULT_ARTIFACT_ROOT) -> Path:
    """Confine reads/writes to real descendants of the artifact root; never follow symlinks."""
    root = Path(root).resolve()
    _artifact_base(root, artifact_root)
    rel, prefix = Path(relative), Path(artifact_root).parts
    if rel.is_absolute() or ".." in rel.parts or rel.parts[:len(prefix)] != prefix or len(rel.parts) <= len(prefix):
        raise ValueError(f"artifact must be a relative {artifact_root} descendant")
    current = root
    for part in rel.parts:
        current = current / part
        if current.is_symlink():
            raise ValueError("artifact paths must not contain symlinks")
    if not current.resolve().is_relative_to(root):
        raise ValueError("artifact is outside checkout")
    return current


def validate_protocol(protocol: Any) -> list[str]:
    """Schema-check a `frontier-protocol-v1` document, including its version-probe regex."""
    if not isinstance(protocol, dict):
        return ["protocol must be a JSON object"]
    errors = _validate_schema(protocol, PROTOCOL_SCHEMA)
    if not errors:
        try:
            probe = protocol["experiment"]["versionProbe"]["pattern"]
            if re.compile(probe).groups != 1:
                errors.append("experiment.versionProbe.pattern: must have exactly one capture group (the executed version)")
        except re.error as exc:
            errors.append(f"experiment.versionProbe.pattern: invalid regex: {exc}")
        for index, (pattern, _) in enumerate(protocol["experiment"].get("outputNormalization", [])):
            try:
                re.compile(pattern)
            except re.error as exc:
                errors.append(f"experiment.outputNormalization[{index}]: invalid regex: {exc}")
    return errors


def experiment_declaration(protocol: Any) -> dict[str, Any]:
    """Return the experiment contract a protocol declares (explicitly, or the legacy git-log-L one)."""
    if isinstance(protocol, dict) and protocol.get("schemaVersion") == "frontier-protocol-v1":
        errors = validate_protocol(protocol)
        if errors:
            raise ValueError("invalid protocol: " + "; ".join(errors))
        return protocol["experiment"]
    if isinstance(protocol, dict) and protocol.get("protocolId") in LEGACY_EXPERIMENTS:
        return LEGACY_EXPERIMENTS[protocol["protocolId"]]
    raise ValueError("protocol declares no experiment contract (expected schemaVersion frontier-protocol-v1)")


def pinned_declaration(root: Path, request: dict[str, Any], protocol: str | None = None) -> dict[str, Any]:
    """Experiment contract declared by the protocol file the request pins; digest-checked, never caller-supplied."""
    pinned = request["protocol"]["path"]
    if protocol is not None and str(protocol) != pinned:
        raise ValueError("protocol path does not match the request's pinned protocol")
    _, raw = _validated_file(root, pinned)
    if _sha(raw) != request["protocol"]["contentDigest"]:
        raise ValueError("checkout protocol bytes differ from the request")
    try:
        document = json.loads(raw)
    except ValueError as exc:
        raise ValueError(f"protocol is not valid JSON: {exc}") from None
    return experiment_declaration(document)


MAX_COMPARED_OUTPUT = 1_048_576


def normalize_output(declaration: dict[str, Any], text: str) -> str:
    """Apply the declaration's outputNormalization pairs in order (default: none, i.e. exact comparison)."""
    if len(text) > MAX_COMPARED_OUTPUT:
        raise ValueError("runner output is too large to compare")
    for pattern, replacement in declaration.get("outputNormalization", []):
        text = re.sub(pattern, replacement, text)
    return text


def check_execution_artifact(declaration: dict[str, Any], execution: Any, request: dict[str, Any]) -> str:
    """Validate a runner artifact against a declared contract and its request; return the executed version."""
    if not isinstance(execution, dict) or execution.get("experiment") != declaration["id"] or execution.get("executionCheck") != "passed":
        raise ValueError("fixed runner output did not match expected reviewed protocol")
    probe = declaration["versionProbe"]
    required = list(dict.fromkeys([*declaration["expectedArtifactKeys"], *UNIVERSAL_ARTIFACT_KEYS, probe["field"], declaration["outputField"], declaration["outputDigestField"]]))
    missing = [key for key in required if key not in execution]
    if missing:
        raise ValueError("native artifact is missing expected keys: " + ", ".join(missing))
    probed = str(execution.get(probe["field"], "")).strip()
    match = re.fullmatch(probe["pattern"], probed) if len(probed) <= 200 else None
    if not match or not match.group(1):
        raise ValueError(f"native artifact lacks a recognizable {probe['label']} string")
    executed = match.group(1)
    cross = probe.get("crossCheckField")
    if cross and cross in execution and execution[cross] != executed:
        raise ValueError(f"native artifact {cross} does not match its recorded {probe['label']}")
    for key, expected in (("requestId", request["requestId"]), ("fixtureDigest", request["fixture"]["contentDigest"]), ("protocolDigest", request["protocol"]["contentDigest"])):
        if execution.get(key) != expected:
            raise ValueError(f"native artifact {key} does not match the request")
    output = execution.get(declaration["outputField"])
    if not isinstance(output, str) or execution.get(declaration["outputDigestField"]) != _sha(output.encode("utf-8")):
        raise ValueError("native recorded output digest mismatch")
    return executed


def build_experiment_receipt(*, root: str | Path, request: dict[str, Any], execution_path: str, protocol: str | None = None,
                             target_path: str | None = None, result: str = "inconclusive",
                             artifact_root: str = DEFAULT_ARTIFACT_ROOT, run_id: str | None = None,
                             recorded_at: str | None = None, trace_paths: list[tuple[str, str]] | None = None) -> dict[str, Any]:
    """Bind a runner artifact to a request under the contract its pinned protocol declares.

    The experiment contract is always read from the protocol file the request pins (checked
    against the request's digest); `protocol`, if given, must name that same path. The result
    is an untrusted experiment record, never a verifier authentication or admission.

    `trace_paths` is an optional list of `(label, repo-relative path)` raw-stream trace artifacts
    (argv, tool versions, stdout/stderr digests) whose digests the receipt binds under `traces`.
    The trace content is declared by the runner, not authenticated by this binding.
    """
    root = Path(root).resolve()
    if result not in EXPERIMENT_RESULTS:
        raise ValueError("invalid experimental result")
    request_errors = validate_request(request)
    if request_errors:
        raise ValueError("request integrity check failed")
    declaration = pinned_declaration(root, request, protocol)
    if result not in declaration["resultRule"]["allowedResults"]:
        raise ValueError(f"result {result} is not permitted by the protocol result rule")
    native_file = resolve_artifact(root, execution_path, artifact_root)
    native_raw = native_file.read_bytes()
    execution = json.loads(native_raw)
    executed = check_execution_artifact(declaration, execution, request)
    documented = request["native"]["version"]
    if executed != documented and result not in VERSION_MISMATCH_RESULTS:
        raise ValueError(f"executed {declaration['toolName']} {executed} differs from documented {documented}: only inconclusive or execution_failed may be recorded")
    recorded = execution.get("result")
    if recorded is not None and recorded != result and not (recorded == "inconclusive" and target_path is not None):
        raise ValueError(f"result {result} contradicts the runner artifact's recorded result {recorded}; only a paired target artifact may move an inconclusive runner result")
    # Also bind to the fixture bytes this checkout holds, not only the request's claim.
    _, fixture_raw = _validated_file(root, request["fixture"]["path"])
    if _sha(fixture_raw) != request["fixture"]["contentDigest"]:
        raise ValueError("checkout fixture bytes differ from the request")
    outputs = [{"label": "native", "contentDigest": _sha(native_raw), "path": execution_path}]
    limitations = ["This is an untrusted experiment record, not verifier authentication or public challenge admission."]
    if executed != documented:
        limitations.append(f"Executed {declaration['toolName']} version {executed} differs from documented version {documented}; the documented tag is claim provenance only, so only inconclusive or execution_failed is permitted.")
    if target_path is not None:
        target_file = resolve_artifact(root, target_path, artifact_root)
        target_raw = target_file.read_bytes()
        if not target_raw.strip():
            raise ValueError("target output artifact is empty")
        if native_file == target_file:
            raise ValueError("native and target outputs must be distinct artifacts")
        if hashlib.sha256(target_raw).digest() == hashlib.sha256(native_raw).digest():
            raise ValueError("native and target outputs must have distinct content")
        outputs.append({"label": "target", "contentDigest": _sha(target_raw), "path": target_path})
        limitations.append("Paired artifacts alone establish neither comparable performance, superiority nor independent verification; Meta must assess protocol execution and counterevidence.")
    else:
        limitations.append(f"{declaration['runnerLabel']} executed; no target comparison output is attached.")
    traces = []
    for label, trace_path in trace_paths or []:
        try:
            trace_raw = resolve_artifact(root, trace_path, artifact_root).read_bytes()
        except OSError as exc:
            raise ValueError(f"trace artifact {label} is missing or not a readable file: {trace_path}") from exc
        if not trace_raw.strip():
            raise ValueError(f"trace artifact is empty: {label}")
        traces.append({"label": label, "contentDigest": _sha(trace_raw), "path": trace_path})
    receipt = {
        "schemaVersion": "frontier-experiment-receipt-v1.1", "experimentRunId": run_id or "run-" + uuid.uuid4().hex,
        "campaignId": request["campaignId"], "nativeVersion": executed,
        "documentedVersion": documented, "executedVersion": executed,
        "requestId": request["requestId"], "leadDigest": request["leadDigest"], "claimDigest": request["claimDigest"],
        "sourceDigest": request["source"]["contentDigest"], "targetDigest": request["target"]["contentDigest"],
        "targetRevision": request["target"]["revision"], "historyRef": request["historyRef"],
        "protocolDigest": request["protocol"]["contentDigest"], "fixtureDigest": request["fixture"]["contentDigest"],
        "result": result, "outputs": outputs, "limitations": limitations,
        "recordedAtUTC": recorded_at or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
    }
    if declaration is not LEGACY_EXPERIMENTS.get(declaration["id"]):
        receipt["experimentId"] = declaration["id"]
    if traces:
        receipt["traces"] = traces
    errors = validate_experiment_receipt(receipt, request, repo_root=root, artifact_root=artifact_root)
    if errors:
        raise ValueError("receipt invalid: " + "; ".join(errors))
    return receipt


def receipt_digest(receipt: dict[str, Any]) -> str:
    """Digest a Meta verification record uses to name the receipt it assessed."""
    return _sha(_canonical(receipt))


def _forbidden_paths(value: Any, path: str = "$") -> list[str]:
    found: list[str] = []
    if isinstance(value, dict):
        for key, child in value.items():
            if str(key).casefold() in META_FORBIDDEN_FIELDS:
                found.append(f"{path}.{key}")
            found.extend(_forbidden_paths(child, f"{path}.{key}"))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            found.extend(_forbidden_paths(child, f"{path}[{index}]"))
    return found


def _checked_artifact_path(root: Path, relative: Any, artifact_root: str) -> Path:
    if not isinstance(relative, str) or Path(relative).as_posix() != relative:
        raise ValueError(f"path is not normalized: {relative}")
    return resolve_artifact(root, relative, artifact_root)


CLOCK_SKEW = timedelta(seconds=120)


STRICT_UTC = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,9})?(?:Z|\+00:00)")


def _parse_utc(value: Any) -> datetime | None:
    """Strict RFC3339 UTC: an uppercase `Z` or `+00:00` offset is required; naive, lowercase-z and other offsets give None."""
    if not isinstance(value, str) or not STRICT_UTC.fullmatch(value):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _malformed(name: str, value: Any) -> str:
    return f"malformed UTC timestamp (strict RFC3339 with uppercase Z or +00:00 required): {name} {value!r}"


def _git(root: Path, *args: str) -> str | None:
    try:
        done = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout.strip() if done.returncode == 0 else None


def committer_time(root: str | Path, path: str | Path) -> tuple[datetime | None, str]:
    """Committer time of the last commit touching `path` in a git checkout, with the reason when unknown.

    Returns `(None, reason)` when there is no git context, the path is untracked, or it has
    uncommitted edits (an uncommitted file cannot postdate a commit it is not in). In a
    shallow repository the time is returned with a non-empty caveat: history is truncated, so
    the last commit seen for the file can be later than its true committing commit and the
    check can only be more lenient, never stricter.
    """
    root = Path(root).resolve()
    if _git(root, "rev-parse", "--is-inside-work-tree") != "true":
        return None, "no git checkout"
    target = str(Path(path).resolve())
    if _git(root, "ls-files", "--error-unmatch", "--", target) is None:
        return None, "file is not tracked by git"
    if _git(root, "status", "--porcelain", "--", target):
        return None, "file has uncommitted changes"
    stamp = _git(root, "log", "-1", "--format=%ct", "--", target)
    if not stamp or not stamp.isdigit():
        return None, "file has no commit"
    note = ""
    if _git(root, "rev-parse", "--is-shallow-repository") == "true":
        note = "shallow repository: the last commit touching the file may be the shallow boundary, so the commit-time check is inconclusive and lenient"
    return datetime.fromtimestamp(int(stamp), tz=timezone.utc), note


def check_timestamps(stamps: dict[str, Any], *, repo_root: str | Path | None = None, committed_path: str | Path | None = None,
                     now: datetime | None = None, warnings: list[str] | None = None) -> list[str]:
    """Reject future timestamps and, in a git checkout, timestamps later than the committing commit.

    A local +08:00 time mislabelled `Z` reads as 8 hours in the future and is caught by both
    rules. The commit rule needs a git context; without one it is warn-only, and in a shallow
    clone it is inconclusive and lenient (warned). Both rules allow `CLOCK_SKEW` of slack. Any
    non-empty value that is not strict RFC3339 UTC (uppercase `Z` or `+00:00`) is an error, so
    naive, lowercase-z or garbage values cannot skip the checks. Timestamps stay
    author-asserted: passing proves nothing about when anything ran.
    """
    errors: list[str] = []
    now = now or datetime.now(timezone.utc)
    limit, reason = None, "no committed path supplied"
    if repo_root is not None and committed_path is not None:
        limit, reason = committer_time(repo_root, committed_path)
    if warnings is not None and committed_path is not None:
        if limit is None:
            warnings.append(f"timestamps not checked against a committing commit: {reason}")
        elif reason:
            warnings.append(f"timestamps checked against a committing commit with a caveat: {reason}")
    for name, value in stamps.items():
        if value is None or value == "":
            continue
        parsed = _parse_utc(value)
        if parsed is None:
            errors.append(_malformed(name, value))
            continue
        if parsed > now + CLOCK_SKEW:
            errors.append(f"timestamp is in the future: {name} {value}")
        if limit is not None and parsed > limit + CLOCK_SKEW:
            errors.append(f"timestamp is later than the committing commit's committer time ({limit.isoformat().replace('+00:00', 'Z')}): {name} {value}")
    return errors


def validate_lead_timestamps(data: Any, *, repo_root: str | Path | None = None, lead_path: str | Path | None = None,
                             now: datetime | None = None, warnings: list[str] | None = None) -> list[str]:
    """Timestamp sanity for a lead's `source.observedAtUTC` and `dedupe.checkedAtUTC` (see `check_timestamps`)."""
    if not isinstance(data, dict):
        return []
    stamps = {}
    for block, field in (("source", "observedAtUTC"), ("dedupe", "checkedAtUTC")):
        value = data.get(block, {}).get(field) if isinstance(data.get(block), dict) else None
        if value not in (None, ""):
            stamps[f"{block}.{field}"] = value
    return check_timestamps(stamps, repo_root=repo_root, committed_path=lead_path, now=now, warnings=warnings)


EVENTS_FILE = "events.jsonl"
EVENT_TYPE = re.compile(r"[a-z0-9][a-z0-9._-]{1,63}")


def _line_hash(line: bytes) -> str:
    return _sha(line.rstrip(b"\n"))


def append_event(case_dir: str | Path, event_type: str, note: str, *, extra: dict[str, Any] | None = None, now: datetime | None = None) -> dict[str, Any]:
    """Append one event to `<case_dir>/events.jsonl` at the moment it happens.

    O_APPEND write under an exclusive lock; refuses a symlinked case directory or log. Each entry
    carries `seq` (1-based line number) and `prevHash` (sha256 of the previous line's bytes, null
    for the first), so editing, reordering or deleting lines in the middle is detectable.
    Pre-existing unchained lines count toward `seq` and are hashed as they stand. This is
    tamper-evidence, not authentication: whoever can rewrite the whole file can rebuild the chain,
    and truncating the tail (dropping the newest lines) is undetectable from the file alone.
    Git history is the anchor: commit the log, and compare against earlier committed copies.
    """
    case = Path(case_dir)
    if case.is_symlink() or not case.is_dir():
        raise ValueError("case directory must be a real directory (symlinks are refused)")
    if not isinstance(event_type, str) or not EVENT_TYPE.fullmatch(event_type):
        raise ValueError("event type must be 2-64 characters of a-z 0-9 . _ - starting with a letter or digit")
    if not isinstance(note, str) or not note.strip() or len(note) > 2000:
        raise ValueError("note must be non-empty text of at most 2000 characters")
    fields: dict[str, Any] = {}
    for key, value in (extra or {}).items():
        if key in {"seq", "atUTC", "event", "note", "prevHash"} or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,40}", str(key)) \
                or not isinstance(value, (str, int, float, bool)) or (isinstance(value, float) and not math.isfinite(value)):
            raise ValueError(f"invalid extra event field: {key}")
        fields[key] = value
    path = case / EVENTS_FILE
    if path.is_symlink():
        raise ValueError("events.jsonl must not be a symlink")
    flags = os.O_RDWR | os.O_APPEND | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    fd = os.open(path, flags, 0o644)
    try:
        try:
            import fcntl
            fcntl.flock(fd, fcntl.LOCK_EX)
        except ImportError:  # platforms without flock keep O_APPEND atomicity only
            pass
        os.lseek(fd, 0, os.SEEK_SET)  # os.pread is unavailable on Windows; O_APPEND still sends writes to the end
        chunks = []
        while True:
            chunk = os.read(fd, 1 << 20)
            if not chunk:
                break
            chunks.append(chunk)
        existing = b"".join(chunks)
        lines = existing.splitlines(keepends=True)
        if existing and not existing.endswith(b"\n"):
            raise ValueError("existing events.jsonl does not end with a newline; refusing to append to a damaged log")
        if lines:
            try:
                json.loads(lines[-1])
            except ValueError:
                raise ValueError("last line of events.jsonl is not valid JSON; refusing to append") from None
        moment = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
        entry = {"seq": len(lines) + 1, "atUTC": moment.strftime("%Y-%m-%dT%H:%M:%SZ"), "event": event_type, "note": note,
                 **fields, "prevHash": _line_hash(lines[-1]) if lines else None}
        os.write(fd, (json.dumps(entry, ensure_ascii=False) + "\n").encode("utf-8"))
        os.fsync(fd)
    finally:
        os.close(fd)
    return entry


def validate_events(path: str | Path, *, now: datetime | None = None) -> tuple[list[str], list[str]]:
    """Check an events.jsonl log; returns `(errors, warnings)`.

    Errors: malformed lines, missing atUTC/event, decreasing or future timestamps, and a broken
    `seq`/`prevHash` chain on chained entries (older unchained lines are tolerated before the
    first chained one). Warning: every event shares one timestamp, the signature of a log
    written in one batch at results time rather than appended as events happened. Also a
    warning: no chained entries at all (a log not written by `append_event`). Tail truncation is
    undetectable here; git history is the anchor.
    """
    path = Path(path)
    if path.is_symlink():
        return ["events.jsonl must not be a symlink"], []
    try:
        raw = path.read_bytes()
    except OSError as exc:
        return [f"events log unreadable: {exc}"], []
    errors: list[str] = []
    warnings: list[str] = []
    now = now or datetime.now(timezone.utc)
    lines = raw.splitlines(keepends=True)
    stamps: list[datetime] = []
    chained = False
    for index, line in enumerate(lines):
        try:
            entry = json.loads(line)
        except ValueError:
            errors.append(f"line {index + 1}: not valid JSON")
            continue
        if not isinstance(entry, dict) or not isinstance(entry.get("event"), str):
            errors.append(f"line {index + 1}: missing event")
            continue
        moment = _parse_utc(entry.get("atUTC"))
        if moment is None:
            errors.append(f"line {index + 1}: missing or invalid atUTC")
        else:
            if stamps and moment < stamps[-1]:
                errors.append(f"line {index + 1}: atUTC goes backwards")
            if moment > now + CLOCK_SKEW:
                errors.append(f"line {index + 1}: atUTC is in the future")
            stamps.append(moment)
        if "seq" in entry or "prevHash" in entry:
            chained = True
            if entry.get("seq") != index + 1:
                errors.append(f"line {index + 1}: seq {entry.get('seq')} does not match position")
            expected = _line_hash(lines[index - 1]) if index else None
            if entry.get("prevHash") != expected:
                errors.append(f"line {index + 1}: prevHash does not match the previous line")
        elif chained:
            errors.append(f"line {index + 1}: unchained entry after chained entries")
    if lines and not chained:
        warnings.append("log has no chained entries (no seq/prevHash): it was not written by `gaia dev frontier event`, so ordering and deletions are unprotected")
    if len(stamps) >= 2 and len(set(stamps)) == 1:
        warnings.append("all events share one timestamp: the log looks batch-written, not appended as events happened")
    return sorted(set(errors)), warnings


def _trace_errors(trace: Any, label: Any, receipt: dict[str, Any], recorded: Any) -> list[str]:
    """Plausibility of a declared rerun trace against the receipt and record times (still unauthenticated)."""
    errors: list[str] = []
    for key in ("startedAtUTC", "finishedAtUTC"):
        if trace.get(key) not in (None, "") and _parse_utc(trace.get(key)) is None:
            errors.append(_malformed(f"trace[{label}].{key}", trace.get(key)))
    started, finished = _parse_utc(trace.get("startedAtUTC")), _parse_utc(trace.get("finishedAtUTC"))
    if started and finished and finished < started:
        errors.append(f"rerun trace for {label} finishes before it starts")
    receipt_at = _parse_utc(receipt.get("recordedAtUTC"))
    if started and receipt_at and started + CLOCK_SKEW < receipt_at:
        errors.append(f"rerun trace for {label} starts before the receipt it claims to reproduce was recorded")
    if recorded not in (None, "") and _parse_utc(recorded) is None:
        errors.append(_malformed("recordedAtUTC", recorded))
    recorded_at = _parse_utc(recorded)
    if finished and recorded_at and finished > recorded_at + CLOCK_SKEW:
        errors.append(f"rerun trace for {label} finishes after the verification record was recorded")
    return errors


def validate_meta_verification(record: Any, receipt: dict[str, Any], request: dict[str, Any], *,
                               repo_root: str | Path | None = None, artifact_root: str = DEFAULT_ARTIFACT_ROOT,
                               record_path: str | Path | None = None, now: datetime | None = None,
                               warnings: list[str] | None = None) -> list[str]:
    """Check a Meta verification record against the receipt it assesses and the request that pins its protocol.

    Everything checked here is structural. Run ids, digests, `reexecution.performed`, rerun
    traces, session separation and the `independence` declaration are author-asserted and never
    authenticate the verifier; passing this validator is not verification by an independent
    party, approval or admission. Positive outcomes and admission-review recommendations
    additionally require, for every receipt output label, a re-execution artifact that parses
    under the request-pinned protocol, a declared rerun trace (argv, tool versions, start/finish
    UTC, raw stdout/stderr digests), and normalized output equal to the receipt's (identity
    normalization when the protocol declares none). The trace must be backed by a committed raw
    stdout artifact (`stdoutPath`, sha256 = `stdoutDigest`, normalized content equal to the
    receipt output) and a tool version equal to the receipt's executed version. Byte-identical
    output is accepted only with such a trace and only when the protocol declares no
    `outputNormalization` (run-varying content means an honest rerun differs in raw bytes);
    otherwise it cannot be told apart from a copy and no positive outcome is possible.
    Records using positive outcomes, admission recommendations, traces or triage stage must
    declare schemaVersion `frontier-meta-verification-v1.1`; v1 records stay valid for the
    non-positive shape they had.

    Timestamps must not be in the future and, in a git checkout with `record_path` committed,
    not later than the committing commit (warn-only without git; see `check_timestamps`).
    Triage-stage records (`stage: "triage"`) have no receipt: use `validate_triage_record`.
    """
    if not isinstance(record, dict):
        return ["record must be a JSON object"]
    errors = [f"forbidden authority field: {path}" for path in sorted(_forbidden_paths(record))]
    errors.extend(_validate_schema(record, META_VERIFICATION_SCHEMA))
    if record.get("stage") == "triage":
        return sorted(set(errors + ["triage-stage record has no receipt to validate against; use validate_triage_record (CLI: --lead --match --dedupe)"]))
    if not isinstance(receipt, dict):
        return sorted(set(errors + ["receipt must be a JSON object"]))
    if not isinstance(request, dict):
        return sorted(set(errors + ["request is required to validate the receipt"]))
    errors.extend(f"receipt: {error}" for error in validate_experiment_receipt(receipt, request, repo_root=repo_root, artifact_root=artifact_root))
    for key, expected in (("campaignId", receipt.get("campaignId")), ("requestId", receipt.get("requestId")), ("receiptRunId", receipt.get("experimentRunId")), ("receiptDigest", receipt_digest(receipt))):
        if record.get(key) != expected:
            errors.append(f"receipt binding mismatch: {key}")
    if record.get("verifierRunId") == receipt.get("experimentRunId"):
        errors.append("verifierRunId must differ from the receipt's experimentRunId")
    reexec = record.get("reexecution") if isinstance(record.get("reexecution"), dict) else {}
    artifacts = [a for a in reexec.get("artifacts", []) if isinstance(a, dict)] if isinstance(reexec.get("artifacts"), list) else []
    stamps = {"recordedAtUTC": record.get("recordedAtUTC")}
    for item in artifacts:
        trace = item.get("trace")
        if isinstance(trace, dict):
            stamps[f"reexecution[{item.get('label')}].trace.startedAtUTC"] = trace.get("startedAtUTC")
            stamps[f"reexecution[{item.get('label')}].trace.finishedAtUTC"] = trace.get("finishedAtUTC")
            errors.extend(_trace_errors(trace, item.get("label"), receipt, record.get("recordedAtUTC")))
    errors.extend(check_timestamps({k: v for k, v in stamps.items() if v}, repo_root=repo_root, committed_path=record_path, now=now, warnings=warnings))
    outcome, recommend = record.get("outcome"), record.get("recommend")
    admission = isinstance(recommend, dict) and recommend.get("action") == "request-admission-review"
    positive = outcome in POSITIVE_OUTCOMES
    if (positive or admission or any(isinstance(a.get("trace"), dict) for a in artifacts)) and record.get("schemaVersion") != META_VERIFICATION_V11:
        errors.append(f"positive outcomes, admission recommendations and rerun traces require schemaVersion {META_VERIFICATION_V11}")
    if admission and not positive:
        errors.append("request-admission-review may only be recommended for substantiated or narrowed outcomes")
    if positive or admission:
        if reexec.get("performed") is not True or not artifacts:
            errors.append(f"{outcome} / request-admission-review requires verifier re-execution artifacts")
        if receipt.get("result") != "supported":
            errors.append(f"{outcome} requires the receipt result to be supported, not {receipt.get('result')}")
        if receipt.get("documentedVersion") != receipt.get("executedVersion"):
            errors.append(f"{outcome} is not available when the receipt's executed version differs from the documented version")
        receipt_labels = {o.get("label") for o in receipt.get("outputs", []) if isinstance(o, dict)}
        if not receipt_labels.issubset({a.get("label") for a in artifacts}):
            errors.append("re-execution artifacts are required for every receipt output label")
        for item in artifacts:
            if item.get("label") in receipt_labels and not isinstance(item.get("trace"), dict):
                errors.append(f"re-execution artifact {item.get('label')} requires a rerun trace (argv, tool versions, start/finish UTC, stdout/stderr digests)")
        if repo_root is None:
            errors.append("local artifact integrity verification (--repo-root) is required")
    labels = [a.get("label") for a in artifacts]
    if len(set(labels)) != len(labels):
        errors.append("re-execution artifact labels must be unique")
    if artifacts and repo_root is None:
        errors.append("re-execution artifacts require local integrity verification")
    if artifacts and repo_root is not None:
        errors.extend(_check_reexecution(record, receipt, request, artifacts, Path(repo_root).resolve(), artifact_root, positive or admission))
    return sorted(set(errors))


def validate_triage_record(record: Any, lead: Any, matchRaw: bytes, dedupeRaw: bytes, *, repo_root: str | Path | None = None,
                           record_path: str | Path | None = None, now: datetime | None = None, warnings: list[str] | None = None) -> list[str]:
    """Check a triage-stage Meta record: a review of a lead rejected or deferred before any request or receipt existed.

    Binds the lead (canonical digest) and the raw `match` / `dedupe` outputs the reviewer read.
    Like every Meta record it is a declared, unauthenticated claim and never an admission.
    """
    if not isinstance(record, dict):
        return ["record must be a JSON object"]
    errors = [f"forbidden authority field: {path}" for path in sorted(_forbidden_paths(record))]
    errors.extend(_validate_schema(record, META_VERIFICATION_SCHEMA))
    if record.get("stage") != "triage":
        errors.append("record is not a triage-stage record (stage must be 'triage')")
    errors.extend(f"lead: {error}" for error in validate_lead(lead))
    if isinstance(lead, dict) and record.get("leadDigest") != _sha(_canonical(lead)):
        errors.append("lead binding mismatch: leadDigest")
    for key, raw, name in (("matchDigest", matchRaw, "match"), ("dedupeDigest", dedupeRaw, "dedupe")):
        if record.get(key) != _sha(raw):
            errors.append(f"{name} output binding mismatch: {key}")
        try:
            if not isinstance(json.loads(raw), dict):
                errors.append(f"{name} output is not a JSON object")
        except ValueError:
            errors.append(f"{name} output is not valid JSON")
    stamps = {"recordedAtUTC": record["recordedAtUTC"]} if record.get("recordedAtUTC") else {}
    errors.extend(check_timestamps(stamps, repo_root=repo_root, committed_path=record_path, now=now, warnings=warnings))
    return sorted(set(errors))


def _compare_native_outputs(declaration: dict[str, Any], execution: dict[str, Any], receipt: dict[str, Any], request: dict[str, Any],
                            root: Path, artifact_root: str) -> list[str]:
    """The verifier's native output must equal the receipt's native output after the declared normalization (identity when none)."""
    native = next((o for o in receipt.get("outputs", []) if isinstance(o, dict) and o.get("label") == "native"), None)
    if native is None:
        return ["receipt has no native output to compare the re-execution against"]
    try:
        receipt_execution = json.loads(_checked_artifact_path(root, native.get("path"), artifact_root).read_bytes())
        check_execution_artifact(declaration, receipt_execution, request)
        field = declaration["outputField"]
        mine, theirs = execution[field], receipt_execution[field]
        if normalize_output(declaration, mine) != normalize_output(declaration, theirs):
            return ["re-execution native output differs from the receipt's native output after declared normalization"]
    except (OSError, ValueError, TypeError, KeyError) as exc:
        return [f"receipt native artifact does not parse under the pinned protocol: {exc}"]
    return []


def _compare_label_outputs(declaration: dict[str, Any], label: str, raw: bytes, receipt: dict[str, Any], root: Path, artifact_root: str) -> list[str]:
    """A non-native rerun artifact's text must equal the receipt's same-label output after declared normalization."""
    source = next((o for o in receipt.get("outputs", []) if isinstance(o, dict) and o.get("label") == label), None)
    if source is None:
        return []
    try:
        theirs = _checked_artifact_path(root, source.get("path"), artifact_root).read_bytes().decode("utf-8")
        mine = raw.decode("utf-8")
        if normalize_output(declaration, mine) != normalize_output(declaration, theirs):
            return [f"re-execution {label} output differs from the receipt's {label} output after declared normalization"]
    except (OSError, ValueError) as exc:
        return [f"cannot compare re-execution {label} output with the receipt's: {exc}"]
    return []


def _reference_text(declaration: dict[str, Any], label: str, receipt: dict[str, Any], request: dict[str, Any], root: Path, artifact_root: str) -> str:
    """The receipt output text a rerun's stdout must reproduce: the native artifact's output field, or the raw labelled output."""
    source = next((o for o in receipt.get("outputs", []) if isinstance(o, dict) and o.get("label") == label), None)
    if source is None:
        raise ValueError(f"receipt has no {label} output")
    raw = _checked_artifact_path(root, source.get("path"), artifact_root).read_bytes()
    if label == "native":
        document = json.loads(raw)
        check_execution_artifact(declaration, document, request)
        return document[declaration["outputField"]]
    return raw.decode("utf-8")


def _check_trace_evidence(declaration: dict[str, Any], item: dict[str, Any], receipt: dict[str, Any], request: dict[str, Any],
                          root: Path, artifact_root: str, receipt_paths: set[Path], reexec_paths: set[Path]) -> list[str]:
    """A positive rerun's trace must be backed by committed evidence, not just assertions.

    `stdoutDigest` must equal the sha256 of a committed raw stream artifact (`stdoutPath`, confined
    to the artifact root) whose normalized content equals the normalized receipt output, and the
    traced tool version must equal the receipt's executed version. All of it is still declared by
    the record's author and unauthenticated: it makes a lazy or dummy trace fail, nothing more.
    """
    label, trace, errors = item.get("label"), item["trace"], []
    if label not in {o.get("label") for o in receipt.get("outputs", []) if isinstance(o, dict)}:
        return errors
    tool = str(declaration.get("toolName", ""))
    versions = trace.get("toolVersions") if isinstance(trace.get("toolVersions"), dict) else {}
    traced = next((str(v).strip() for k, v in versions.items() if str(k).casefold() == tool.casefold()), None)
    executed = str(receipt.get("executedVersion", receipt.get("nativeVersion", "")))
    if traced is None:
        errors.append(f"rerun trace for {label} has no toolVersions entry for {tool}")
    elif traced != executed and traced.casefold() != f"{tool} version {executed}".casefold():
        errors.append(f"rerun trace for {label} reports {tool} {traced}, which differs from the receipt's executed version {executed}")
    stream = trace.get("stdoutPath")
    if not stream:
        return errors + [f"rerun trace for {label} requires stdoutPath: a committed raw stdout artifact whose sha256 is stdoutDigest"]
    try:
        stream_path = _checked_artifact_path(root, stream, artifact_root)
        stream_raw = stream_path.read_bytes() if stream_path.is_file() else None
    except (OSError, ValueError) as exc:
        return errors + [f"rerun trace stdout artifact for {label} is invalid: {exc}"]
    if stream_raw is None:
        return errors + [f"rerun trace stdout artifact for {label} not found: {stream}"]
    if stream_path in receipt_paths:
        errors.append(f"rerun trace stdout artifact for {label} reuses a receipt output path")
    if stream_path in reexec_paths:
        errors.append(f"rerun trace stdout artifact for {label} reuses a re-execution artifact path")
    if _sha(stream_raw) != trace.get("stdoutDigest"):
        errors.append(f"rerun trace stdoutDigest for {label} does not match the sha256 of {stream}")
    try:
        reference = _reference_text(declaration, str(label), receipt, request, root, artifact_root)
        if normalize_output(declaration, stream_raw.decode("utf-8")) != normalize_output(declaration, reference):
            errors.append(f"rerun trace stdout for {label} differs from the receipt's {label} output after declared normalization")
    except (OSError, ValueError, TypeError, KeyError) as exc:
        errors.append(f"cannot compare rerun trace stdout for {label} with the receipt: {exc}")
    return errors


def _check_reexecution(record: dict[str, Any], receipt: dict[str, Any], request: dict[str, Any], artifacts: list[dict[str, Any]],
                       root: Path, artifact_root: str, positive: bool) -> list[str]:
    errors: list[str] = []
    receipt_paths: set[Path] = set()
    receipt_digests: dict[Any, set[Any]] = {}
    for output in receipt.get("outputs", []):
        if isinstance(output, dict):
            receipt_digests.setdefault(output.get("contentDigest"), set()).add(output.get("label"))
            try:
                receipt_paths.add(_checked_artifact_path(root, output.get("path"), artifact_root))
            except ValueError:
                pass  # the receipt's own validation already reports this
    try:
        declaration = pinned_declaration(root, request)
    except ValueError as exc:
        declaration = None
        errors.append(f"re-execution cannot be parsed: {exc}")
    reexec_paths: set[Path] = set()
    for item in artifacts:
        try:
            reexec_paths.add(_checked_artifact_path(root, item.get("path"), artifact_root))
        except ValueError:
            pass  # reported per artifact below
    seen_paths: set[Path] = set()
    seen_digests: set[str] = set()
    for item in artifacts:
        label = item.get("label")
        try:
            path = _checked_artifact_path(root, item.get("path"), artifact_root)
            raw = path.read_bytes() if path.is_file() else None
        except (OSError, ValueError) as exc:
            errors.append(f"invalid re-execution artifact {label}: {exc}")
            continue
        if raw is None:
            errors.append(f"invalid re-execution artifact {label}: file not found")
            continue
        digest = _sha(raw)
        if digest != item.get("contentDigest"):
            errors.append(f"re-execution artifact digest mismatch: {label}")
        if path in receipt_paths or path in seen_paths:
            errors.append(f"re-execution artifact reuses an existing output path: {label}")
        # Identical bytes are expected of a deterministic rerun, so they are accepted only as the
        # same label's output and only when a declared rerun trace says where they came from.
        # When the protocol declares run-varying content to normalize, an honest rerun differs in raw
        # bytes, so identical bytes are refused even with a trace.
        explained = (isinstance(item.get("trace"), dict) and label in receipt_digests.get(digest, set())
                     and declaration is not None and not declaration.get("outputNormalization"))
        if (digest in receipt_digests and not explained) or digest in seen_digests:
            errors.append(f"re-execution artifact is byte-identical to another output and cannot be told apart from a copy without a rerun trace for the matching label: {label}")
        seen_paths.add(path)
        seen_digests.add(digest)
        if not raw.strip():
            errors.append(f"re-execution artifact is empty: {label}")
        if label == "native" and declaration is not None:
            try:
                execution = json.loads(raw)
                executed = check_execution_artifact(declaration, execution, request)
            except (ValueError, TypeError) as exc:
                errors.append(f"re-execution native artifact does not parse under the pinned protocol: {exc}")
                continue
            if positive:
                if executed != receipt.get("executedVersion"):
                    errors.append(f"re-execution executed version {executed} differs from the receipt's {receipt.get('executedVersion')}")
                errors.extend(_compare_native_outputs(declaration, execution, receipt, request, root, artifact_root))
        elif positive and declaration is not None and isinstance(item.get("trace"), dict):
            errors.extend(_compare_label_outputs(declaration, str(label), raw, receipt, root, artifact_root))
        if positive and declaration is not None and isinstance(item.get("trace"), dict):
            errors.extend(_check_trace_evidence(declaration, item, receipt, request, root, artifact_root, receipt_paths, reexec_paths))
    if positive and not any(a.get("label") == "native" for a in artifacts):
        errors.append("re-execution requires a native artifact that parses under the pinned protocol")
    return errors


def read_only_handoff(data: dict[str, Any], *, packet_path: str, request: dict[str, Any] | None = None) -> dict[str, Any]:
    """Create a work request for existing Meta/audit workflows, never an admission."""
    errors = validate_lead(data)
    if errors:
        raise ValueError("invalid challenger lead: " + "; ".join(errors))
    if request is not None and (not isinstance(request, dict) or request.get("leadId") != data["leadId"] or request.get("leadDigest") != _sha(_canonical(data)) or validate_request(request)):
        raise ValueError("request does not bind the supplied lead or failed request integrity validation")
    matched = request is not None and request.get("target", {}).get("skillId") == data["target"]["skillId"]
    return {
        "schemaVersion": "frontier-meta-handoff-v1",
        "leadId": data["leadId"],
        "packetPath": packet_path,
        "leadDisposition": data["disposition"]["status"] if matched else "deferred",
        "targetSkillId": data["target"]["skillId"],
        "verificationRequestId": request["requestId"] if matched else None,
        "advisoryMatch": "matched-actionable-request" if matched else "unmatched-advisory-deferred",
        "requestedWork": ["gaia-meta-audit triage", "gaia-audit focused independent verification"],
        "verification": "unverified-lead",
        "experimentalResult": "not-executed",
        "publicChallengeAdmission": "not-requested-until-independent-verification",
        "trustedReceiptIssuer": "unavailable-in-this-lane; fail closed",
        "canonicalMutation": "prohibited",
        "createdAtUTC": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
    }

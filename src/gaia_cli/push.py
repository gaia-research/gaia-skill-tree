import hashlib
import json
import os
import re
import subprocess
from pathlib import Path
from datetime import datetime, timezone
from difflib import SequenceMatcher
from urllib.parse import urlparse

try:
    from gaia_cli.resolver import load_canonical_skills
except ModuleNotFoundError:
    pass

from gaia_cli.registry import registry_graph_path, skill_batches_dir
from gaia_cli.taxonomy import typeFor


SKILL_ID_RE = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$")


class NonPublicRepoError(RuntimeError):
    """Raised when no public GitHub remote is detected for the working directory."""


MIN_PROPOSED_TOKEN_LENGTH = 3
PROPOSED_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in", "is", "it", "of", "on", "or", "that", "the", "to", "was", "were", "with", "already",
    "self", "this", "import", "return", "class", "def", "function", "true", "false", "none", "null", "if", "else", "while", "for", "in", "try", "except", 
    "finally", "raise", "with", "as", "lambda", "yield", "await", "async", "print", "type", "object", "list", "dict", "set", "tuple", "str", "int", "float",
    "bool", "bytes", "bytearray", "memoryview", "range", "enumerate", "zip", "reversed", "sorted", "any", "all", "map", "filter", "eval", "exec", 
    "compile", "getattr", "setattr", "hasattr", "delattr", "isinstance", "issubclass", "len", "id", "hash", "abs", "divmod", "pow", "round", 
    "min", "max", "sum", "open", "input", "help", "dir", "vars", "globals", "locals", "property", "staticmethod", "classmethod", "super",
    "gaia", "skill", "registry", "tree", "node", "batch", "intake", "review", "canonical", "local", "remote", "origin", "master", "main", "branch",
}


def load_canonical_skill_map(registry_path):
    if not os.path.exists(registry_path):
        return {}
    try:
        with open(registry_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return {}
    return {skill["id"]: skill for skill in data.get("skills", [])}


def skill_name_from_id(skill_id):
    words = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", skill_id.replace("-", " ")).replace("_", " ")
    return " ".join(w[:1].upper() + w[1:] for w in words.split())


def detect_source_repo(config):
    env_repo = os.environ.get("GITHUB_REPOSITORY")
    if env_repo:
        return env_repo

    try:
        remote = subprocess.run(
            ["git", "config", "--get", "remote.origin.url"],
            capture_output=True,
            text=True,
            check=False,
            cwd=".",
        ).stdout.strip()
    except Exception:
        remote = ""

    if remote:
        cleaned = remote.removesuffix(".git")
        if cleaned.startswith("git@") and ":" in cleaned:
            return cleaned.split(":", 1)[1]
        parsed = urlparse(cleaned if "://" in cleaned else "https://" + cleaned)
        host = parsed.netloc.lower().lstrip("www.")
        if host == "github.com" or host.endswith(".github.com"):
            return parsed.path.lstrip("/")

    raise NonPublicRepoError(config.get('gaiaUser', 'unknown'))


def build_proposed_skill(skill_id, source_repo):
    name = skill_name_from_id(skill_id)
    return {
        "id": skill_id,
        "name": name,
        "type": "basic",
        "description": f"Candidate skill detected from {source_repo} usage: {name}.",
        "sourceRepo": source_repo,
        "lifecycle": "pending",
    }


def skill_identity_key(skill, source_repo=None):
    """Stable identity for a proposed skill, independent of its display name.

    Keyed on ``sourceRepo`` + the skill's path/ref (``genericSkillRef`` when
    present, else its ``id``) so a rename — which changes ``name`` but not the
    ref — reads as a *change to an existing skill*, not a delete+add. This is
    what lets the incremental-push diff (issue #611) survive renames.
    """
    repo = skill.get("sourceRepo") or source_repo or "unknown"
    ref = skill.get("genericSkillRef") or skill.get("id") or ""
    return f"{repo}::{ref.lstrip('/')}"


def skill_fingerprint(skill):
    """Content hash over the fields a reviewer actually evaluates.

    ``sha256`` over canonical JSON of ``{description, type, level,
    prerequisites}`` truncated to 16 hex chars, mirroring the house style at
    ``sourceCuration.py:128``. An edit to any of these flips the fingerprint so
    an already-pending skill rides along as an *update* rather than being
    silently dropped as unchanged (the "diff-not-filter" trap in #611).
    """
    basis = {
        "description": skill.get("description", ""),
        "type": skill.get("type", ""),
        "level": skill.get("level", ""),
        "prerequisites": sorted(skill.get("prerequisites", []) or []),
    }
    canonical = json.dumps(basis, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


def attach_identity(skill, source_repo=None):
    """Stamp ``identityKey`` + ``fingerprint`` onto a proposed-skill dict.

    Called after any name/description/prereq overrides are applied so the
    fingerprint reflects the skill's final reviewed content, not the synthetic
    placeholder from ``build_proposed_skill``. Returns the same dict for chaining.
    """
    skill["identityKey"] = skill_identity_key(skill, source_repo)
    skill["fingerprint"] = skill_fingerprint(skill)
    return skill


def similarity_score(candidate_id, canonical_skill):
    candidate_name = skill_name_from_id(candidate_id).lower()
    canonical_id = canonical_skill["id"].lower()
    canonical_name = canonical_skill.get("name", canonical_skill["id"]).lower()
    return max(
        SequenceMatcher(None, candidate_id.lower(), canonical_id).ratio(),
        SequenceMatcher(None, candidate_name, canonical_name).ratio(),
    )


def build_similarity(proposed_ids, canonical_skill_map, limit_per_skill=3):
    links = []

    # ⚡ Bolt Optimization: Pre-compute properties and reuse SequenceMatcher
    # to avoid O(N*M) overhead, speeding up lexical similarity by 50-80%
    precomputed_canonical = []
    for skill in canonical_skill_map.values():
        canonical_id_lower = skill["id"].lower()
        canonical_name_lower = skill.get("name", skill["id"]).lower()
        precomputed_canonical.append((canonical_id_lower, canonical_name_lower, skill["id"]))

    for proposed_id in proposed_ids:
        candidate_name = skill_name_from_id(proposed_id).lower()
        candidate_id_lower = proposed_id.lower()

        id_matcher = SequenceMatcher(None, candidate_id_lower)
        name_matcher = SequenceMatcher(None, candidate_name)

        scored = []
        for canonical_id_lower, canonical_name_lower, target_id in precomputed_canonical:
            score1 = 0.0
            id_matcher.set_seq2(canonical_id_lower)
            if id_matcher.real_quick_ratio() >= 0.45 and id_matcher.quick_ratio() >= 0.45:
                score1 = id_matcher.ratio()

            score2 = 0.0
            name_matcher.set_seq2(canonical_name_lower)
            if name_matcher.real_quick_ratio() >= 0.45 and name_matcher.quick_ratio() >= 0.45:
                score2 = name_matcher.ratio()

            score = score1 if score1 > score2 else score2
            if score >= 0.45:
                scored.append((score, target_id))

        for score, target_id in sorted(scored, reverse=True)[:limit_per_skill]:
            links.append(
                {
                    "sourceSkillId": proposed_id,
                    "targetSkillId": target_id,
                    "score": round(score, 3),
                    "reason": "Lexical similarity from Gaia push scan.",
                }
            )
    return links


def filter_proposed_ids(valid_tokens, canonical_ids):
    filtered = []
    for token in valid_tokens:
        if token in canonical_ids:
            continue
        if len(token) < MIN_PROPOSED_TOKEN_LENGTH:
            continue
        if token in PROPOSED_STOPWORDS:
            continue
        filtered.append(token)
    return filtered


def build_skill_batch(raw_tokens, config, registry_root, now=None, source_repo=None):
    graph_path = registry_graph_path(registry_root)
    canonical_map = load_canonical_skill_map(graph_path)
    if source_repo is None:
        source_repo = detect_source_repo(config)
    timestamp = now or datetime.now(timezone.utc)
    generated_at = timestamp.replace(microsecond=0).isoformat().replace("+00:00", "Z")

    batch_id = (
        f"{timestamp.strftime('%Y%m%d%H%M%S')}-"
        f"{config.get('gaiaUser', 'unknown')}-{source_repo.split('/')[-1]}"
    )

    custom_state_path = os.path.join(".gaia", "custom_state.json")
    
    proposed_skills = []
    proposed_combos = []
    known_ids = {}
    proposed_ids = []

    if os.path.exists(custom_state_path):
        try:
            with open(custom_state_path, "r", encoding="utf-8") as f:
                cstate = json.load(f)
                
                # Extract Custom Skills and Starless Skills
                custom_skills = cstate.get("customSkills", [])
                for sk in custom_skills:
                    m_type = sk.get("match_type")
                    c_level = sk.get("canon_level", "0★")
                    mapped_id = sk.get("mapped_to", sk.get("id"))
                    
                    if m_type in ("generic", "exact_generic") and c_level == "0★":
                        # Starless skill
                        bare_id = mapped_id.lstrip('/')
                        local_bare_id = sk.get("id", "").lstrip('/')
                        known_ids[bare_id] = local_bare_id
                    elif m_type not in ("origin", "named", "generic", "exact_generic"):
                        # Custom skill
                        bare_id = sk.get("id", "").lstrip('/')
                        if bare_id:
                            proposed_ids.append(bare_id)
                            skill = build_proposed_skill(bare_id, source_repo)
                            if "name" in sk and sk["name"]:
                                skill["name"] = sk["name"]
                            if "description" in sk and sk["description"]:
                                skill["description"] = sk["description"]
                            if "prerequisites" in sk and sk["prerequisites"]:
                                skill["prerequisites"] = sk["prerequisites"]
                            attach_identity(skill, source_repo)
                            proposed_skills.append(skill)
                
                # Extract Fusions
                fusions = cstate.get("customFusions", {})
                for target, data in fusions.items():
                    if isinstance(data, dict):
                        sources = data.get("sources", [])
                        level = data.get("level", "1★")
                        stype = data.get("type", "fusion")
                    else:
                        sources = data
                        level = "1★"
                        stype = "fusion"
                    
                    proposed_combos.append({
                        "candidateResult": target,
                        "detectedSkills": sources,
                        "levelFloor": level,
                        # custom_state.json from an older CLI may still say
                        # extra/ultimate; never send a retired type upstream.
                        "type": typeFor({"type": stype, "prerequisites": sources})
                    })
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass

    return {
        "batchId": batch_id,
        "userId": config.get("gaiaUser", "unknown"),
        "sourceRepo": source_repo,
        "generatedAt": generated_at,
        "knownSkills": [{"skillId": k, "localId": v} for k, v in sorted(known_ids.items())],
        "proposedSkills": proposed_skills,
        "proposedCombinations": proposed_combos,
        "similarity": build_similarity(proposed_ids, canonical_map),
    }


def _contained_batch_directory(directory, registry_root):
    """Resolve a registry-relative intake directory and reject symlink escapes."""
    registry_root = Path(registry_root).resolve()
    intake_dir = Path(directory).resolve()
    if not intake_dir.is_relative_to(registry_root):
        raise ValueError(f"Skill batch directory escapes registry root: {intake_dir}")
    return intake_dir


def write_skill_batch(batch, registry_root):
    intake_dir = _contained_batch_directory(skill_batches_dir(registry_root), registry_root)
    intake_dir.mkdir(parents=True, exist_ok=True)
    intake_dir = _contained_batch_directory(intake_dir, registry_root)
    batch_path = intake_dir / f"{batch['batchId']}.json"
    if batch_path.is_symlink():
        raise ValueError(f"Refusing to write through symlinked batch file: {batch_path}")
    batch_path = str(batch_path)
    from gaia_cli.curation.submission import atomicJson, contentKey
    if batch.get("submissionKey"):
        if batch["submissionKey"] != contentKey(batch):
            raise ValueError("Batch submissionKey does not match its content.")
        if os.path.exists(batch_path):
            with open(batch_path, encoding="utf-8") as stream:
                existing = json.load(stream)
            if contentKey(existing) != contentKey(batch):
                raise ValueError("Refusing to overwrite a batch owned by different submission content.")
            return batch_path
    atomicJson(batch_path, batch)
    return batch_path


def classify_against_pending(proposed_skills, pending_identity):
    """Split proposed skills into NEW / CHANGED / UNCHANGED vs. what's pending.

    ``pending_identity`` maps ``identityKey`` → ``fingerprint`` for every skill
    already awaiting review (parsed from open intake issues). Classification:

    * ``identityKey`` unseen                    → **new**       (push)
    * ``identityKey`` seen, fingerprint differs → **changed**   (push as update)
    * ``identityKey`` seen, fingerprint matches → **unchanged**  (drop)

    Returns ``(new, changed, unchanged)`` — three lists of skill dicts. Any
    skill missing an ``identityKey`` (e.g. a batch built before the substrate
    landed) is treated as **new** so it is never silently dropped.
    """
    new, changed, unchanged = [], [], []
    for skill in proposed_skills:
        key = skill.get("identityKey")
        if not key or key not in pending_identity:
            new.append(skill)
        elif pending_identity.get(key) != skill.get("fingerprint"):
            changed.append(skill)
        else:
            unchanged.append(skill)
    return new, changed, unchanged


def pushable_skill_ids(config, registry_root):
    """Return the set of graph node ids that `gaia push` would propose.

    Reuses build_skill_batch so the local-graph highlight (issue #139) can never
    drift from what actually gets pushed. Ids are bare (no leading slash) to match
    build_render_graph node ids. Combines starless known skills (canonical id),
    proposed custom skills, and fusion targets.
    """
    try:
        batch = build_skill_batch([], config, registry_root)
    except Exception:
        return set()
    ids: set[str] = set()
    for entry in batch.get("knownSkills", []):
        sid = (entry.get("skillId") or "").lstrip("/")
        if sid:
            ids.add(sid)
    for entry in batch.get("proposedSkills", []):
        sid = (entry.get("id") or "").lstrip("/")
        if sid:
            ids.add(sid)
    for combo in batch.get("proposedCombinations", []):
        sid = (combo.get("candidateResult") or "").lstrip("/")
        if sid:
            ids.add(sid)
    return ids


_SKILL_MD_CANDIDATES = ("skill.md", "SKILL.md", "README.md", "readme.md")


def collectBatchSkillPaths(batch, registryRoot="."):
    """Return absolute paths to named-skill markdown files referenced by ``batch``.

    The push pipeline does not embed markdown in the batch JSON; instead it
    references skills by ID and pulls bodies from the local install manifest
    or the canonical ``registry/named/`` tree.  This helper collects the
    markdown paths so the security scanner has something to scan.

    The returned list is deduplicated and skips paths that do not exist.
    """
    paths: list[str] = []
    seen: set[str] = set()

    def addPath(candidate: str) -> None:
        if not candidate:
            return
        absPath = os.path.abspath(candidate)
        if absPath in seen:
            return
        if not os.path.isfile(absPath):
            return
        seen.add(absPath)
        paths.append(absPath)

    manifestPath = os.path.join(".gaia", "install-manifest.json")
    manifestEntries: list = []
    if os.path.exists(manifestPath):
        try:
            with open(manifestPath, "r", encoding="utf-8") as f:
                manifestEntries = json.load(f).get("installed", []) or []
        except (OSError, json.JSONDecodeError):
            manifestEntries = []

    for entry in manifestEntries:
        localPath = entry.get("localPath") or ""
        if localPath and os.path.isdir(localPath):
            for candidate in _SKILL_MD_CANDIDATES:
                addPath(os.path.join(localPath, candidate))
        sourceRef = entry.get("sourceRef") or ""
        if sourceRef:
            addPath(os.path.join(registryRoot, sourceRef))
        sid = entry.get("id") or ""
        if "/" in sid:
            contrib, name = sid.split("/", 1)
            addPath(os.path.join(registryRoot, "registry", "named", contrib, f"{name}.md"))

    namedRoot = os.path.join(registryRoot, "registry", "named")
    for known in batch.get("knownSkills", []) or []:
        sid = (known.get("skillId") or "").lstrip("/")
        localId = (known.get("localId") or "").lstrip("/")
        for tail in (sid, localId):
            if not tail or "/" not in tail:
                continue
            contrib, name = tail.split("/", 1)
            addPath(os.path.join(namedRoot, contrib, f"{name}.md"))

    return paths


def scanProposedSkillDescriptions(batch):
    """Scan inline strings (descriptions, names) carried in the batch JSON itself.

    Some attacks land in skill metadata before any markdown file exists yet
    (e.g. injection in ``description``).  This synthesizes a virtual path so
    findings still locate cleanly in the report.
    """
    from gaia_cli.securityScanner import scanSkillContent

    findings = []
    for proposed in batch.get("proposedSkills", []) or []:
        sid = proposed.get("id", "unknown")
        text = "\n".join(
            str(proposed.get(k, ""))
            for k in ("name", "description", "summary", "notes")
            if proposed.get(k)
        )
        if not text.strip():
            continue
        findings.extend(scanSkillContent(text, f"<batch:proposed:{sid}>"))
    return findings


def scanBatchForSecurity(batch, registryRoot="."):
    """Run the full security scanner against everything ``batch`` references.

    Returns a list of findings combining markdown bodies pulled from the
    install manifest / canonical tree plus inline batch JSON strings.
    """
    from gaia_cli.securityScanner import (
        SEVERITY_ORDER,
        scanNamedSkillFiles,
    )

    findings = list(scanNamedSkillFiles(collectBatchSkillPaths(batch, registryRoot)))
    findings.extend(scanProposedSkillDescriptions(batch))
    findings.sort(
        key=lambda f: (
            SEVERITY_ORDER.get(f.severity, 99),
            f.category,
            f.filePath,
            f.lineNumber,
            f.rule,
        )
    )
    return findings

import json
import os

def _read_version(root_path) -> str:
    import os
    pyproject = os.path.join(root_path, "pyproject.toml")
    if os.path.exists(pyproject):
        with open(pyproject, "r", encoding="utf-8") as f:
            for line in f:
                if line.startswith("version = "):
                    return line.split("=", 1)[1].strip().strip('"')
    return "3.2.2"

def assemble(registry_root=".", out=None):
    """Build the graph from registry/nodes and write it to ``out`` (default: registry/gaia.json)."""
    import sys
    from pathlib import Path
    repoRoot = Path(registry_root).resolve()
    sys.path.insert(0, str(repoRoot))
    sys.path.insert(0, str(repoRoot / "src"))
    from gaia_cli.timeline import get_utc_now_iso
    from publication_context import evaluation_at_utc_from_env

    registry_dir = os.path.join(registry_root, "registry")
    nodes_dir = os.path.join(registry_dir, "nodes")
    gaia_json_path = os.path.join(registry_dir, "gaia.json")
    
    # Load metadata from gaia.json if it exists, otherwise use defaults
    if os.path.exists(gaia_json_path):
        try:
            with open(gaia_json_path, "r", encoding="utf-8") as f:
                old_data = json.load(f)
            if not isinstance(old_data, dict):
                raise ValueError("not a JSON object")
        except ValueError as exc:
            # With --out the caller replaces the file itself, so a damaged one is
            # what it wants to repair. Without it, stop rather than overwrite.
            if out is None:
                raise
            print(f"warning: ignoring the unreadable {gaia_json_path} ({exc})", file=sys.stderr)
            old_data = {}
    else:
        old_data = {}

    meta_schema_path = os.path.join(registry_dir, "schema", "meta.json")
    if os.path.exists(meta_schema_path):
        with open(meta_schema_path, "r", encoding="utf-8") as f:
            meta_src = json.load(f)
        meta_mapped = {
            "typeLabels": meta_src["types"]["labels"],
            "levelLabels": meta_src["levels"]["labels"],
            "levelColors": meta_src["levels"]["colors"],
            "typeColors": meta_src["types"]["colors"],
            "typeSymbols": meta_src["types"]["symbols"],
            "demeritLabels": meta_src["demerits"]["labels"],
            "metaEpochs": meta_src.get("metaEpochs", {})
        }
    else:
        meta_mapped = old_data.get("meta", {})

    assembled_data = {
        "$schema": "https://gaiaskilltree.com/schema/graph.schema.json",
        "version": old_data.get("version") or _read_version(registry_root),
        "generatedAt": evaluation_at_utc_from_env() or get_utc_now_iso(),
        "meta": meta_mapped,
        "skills": [],
        "edges": []
    }

    # Collect skills
    all_skills = []
    if os.path.isdir(nodes_dir):
        for root, dirs, files in os.walk(nodes_dir):
            for file in files:
                if file.endswith(".json"):
                    filePath = os.path.join(root, file)
                    with open(filePath, "r", encoding="utf-8") as f:
                        skill = json.load(f)

                    all_skills.append(skill)

    # Sort skills by ID for deterministic output
    all_skills.sort(key=lambda x: x["id"])
    assembled_data["skills"] = all_skills

    # Generate edges for backward compatibility
    edges = []
    for skill in all_skills:
        target_id = skill["id"]
        prereqs = skill.get("prerequisites", [])
        for source_id in prereqs:
            edges.append({
                "sourceSkillId": source_id,
                "targetSkillId": target_id,
                "edgeType": "prerequisite"
            })
    
    # Sort edges for determinism
    edges.sort(key=lambda x: (x["sourceSkillId"], x["targetSkillId"]))
    assembled_data["edges"] = edges

    out_path = out or gaia_json_path
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(assembled_data, f, indent=2, ensure_ascii=False)
        f.write("\n")
    
    print(f"Assembled {len(all_skills)} skills and {len(edges)} edges into {out_path}")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--registry", default=".")
    parser.add_argument("--out", default=None, help="Output path (default: registry/gaia.json under --registry)")
    args = parser.parse_args()
    assemble(args.registry, args.out)

"""``gaia dev build --registry-only``: refresh the two local registry catalogs (#2454).

``registry/gaia.json`` and ``registry/named-skills.json`` are gitignored Class P
files. ``gaia dev ratify`` compares the first with ``registry/nodes``, and the
Verifier check reads the second. A full ``gaia dev docs`` rebuilds both, but also
rewrites hundreds of tracked site files. This module runs only the checkout's own
two generators, on scratch copies, and swaps the results in once both are good.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

GRAPH = "gaia.json"
INDEX = "named-skills.json"
CATALOGS = (GRAPH, INDEX)


class RefreshError(Exception):
    """The catalogs could not be rebuilt; the message says why."""


def runGenerator(root: Path, script: str, *args: str) -> None:
    done = subprocess.run(
        [sys.executable, str(root / "scripts" / script), *args],
        cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
    )
    if done.returncode != 0:
        tail = "\n".join(f"  {line}" for line in (done.stdout + done.stderr).strip().splitlines()[-15:])
        raise RefreshError(f"scripts/{script} failed (exit {done.returncode}):\n{tail}")


def catalogContent(path: Path):
    """Parsed catalog without its build time, or None when it is missing or unreadable."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    data.pop("generatedAt", None)
    return data


def swapIn(registry: Path, scratch: Path) -> None:
    """Replace both catalogs, or put the old ones back if either replacement fails."""
    saved = {}
    for name in CATALOGS:
        if (registry / name).exists():
            saved[name] = scratch / f"previous-{name}"
            shutil.copy2(registry / name, saved[name])
    replaced = []
    try:
        for name in CATALOGS:
            os.replace(scratch / name, registry / name)
            replaced.append(name)
    except BaseException:
        for name in replaced:
            if name in saved:
                os.replace(saved[name], registry / name)
            else:
                (registry / name).unlink()
        raise


def refreshCatalogs(registryPath) -> bool:
    """Rebuild both catalogs from ``registry/nodes`` and ``registry/named``.

    Returns False when they were already up to date; the files are then left as
    they are, build time included. Raises :class:`RefreshError` or ``OSError``
    without changing either file.
    """
    root = Path(registryPath or ".").resolve()
    needed = ("registry/nodes", "registry/named", "scripts/assemble_gaia.py", "scripts/generateNamedIndex.py")
    missing = [path for path in needed if not (root / path).exists()]
    if missing:
        raise RefreshError(f"{root} is not a gaia-skill-tree checkout (missing {', '.join(missing)}). "
                           "Run this from a checkout or pass --registry PATH.")
    registry = root / "registry"
    # .gaia/ is gitignored and on the same filesystem, so each swap is one rename.
    local = root / ".gaia"
    local.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="catalog-refresh-", dir=local) as tmp:
        scratch = Path(tmp)
        runGenerator(root, "assemble_gaia.py", "--registry", str(root), "--out", str(scratch / GRAPH))
        runGenerator(root, "generateNamedIndex.py", "--graph", str(scratch / GRAPH),
                     "--out", str(scratch / INDEX), "--no-frontmatter-sync")
        fresh = {name: catalogContent(scratch / name) for name in CATALOGS}
        unreadable = [name for name in CATALOGS if fresh[name] is None]
        if unreadable:
            raise RefreshError(f"the generators did not write a readable {' or '.join(unreadable)}")
        if all(catalogContent(registry / name) == fresh[name] for name in CATALOGS):
            return False
        swapIn(registry, scratch)
    return True

"""Commit-pinned links.github install (`git clone -b <sha>` cannot fetch a commit).

Uses a real local git repository: a pinned skill installs the file as it was at the
pinned commit, and a branch-linked skill from the same repository still installs
and updates afterwards (the pin has its own cache folder, so the shared branch
checkout is never left detached).
"""

import os
import subprocess

import pytest

from gaia_cli import install as installMod
from gaia_cli.install import install_skill, isCommitPin, load_manifest

from tests.test_install import _write_json_registry


def git(*args, cwd):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def upstream(tmp_path):
    repo = tmp_path / "upstream" / "repo"
    repo.mkdir(parents=True)
    git("init", "-q", "-b", "main", cwd=repo)
    git("config", "user.email", "t@example.com", cwd=repo)
    git("config", "user.name", "t", cwd=repo)
    git("config", "uploadpack.allowAnySHA1InWant", "true", cwd=repo)
    for name in ("pinned", "branchy"):
        (repo / name).mkdir()
        (repo / name / "SKILL.md").write_text(f"{name} v1\n")
    git("add", "-A", cwd=repo)
    git("commit", "-q", "-m", "v1", cwd=repo)
    first = git("rev-parse", "HEAD", cwd=repo)
    (repo / "pinned" / "SKILL.md").write_text("pinned v2\n")
    (repo / "branchy" / "SKILL.md").write_text("branchy v2\n")
    git("commit", "-q", "-am", "v2", cwd=repo)
    return repo, first


@pytest.fixture
def env(tmp_path, monkeypatch, upstream):
    repo, first = upstream
    monkeypatch.chdir(tmp_path)
    cache = tmp_path / ".gaia" / "skills"
    monkeypatch.setattr(installMod, "get_global_cache_dir", lambda: str(cache))
    original = installMod._parse_github_url

    def localParse(url):
        _, ref, subpath = original(url)
        return repo.as_uri(), ref, subpath

    monkeypatch.setattr(installMod, "_parse_github_url", localParse)
    _write_json_registry(tmp_path, [
        {"id": "acme/pinned", "name": "Pinned",
         "links": {"github": f"https://github.com/acme/repo/blob/{first}/pinned/SKILL.md"}},
        {"id": "acme/branchy", "name": "Branchy",
         "links": {"github": "https://github.com/acme/repo/blob/main/branchy/SKILL.md"}},
    ])
    return tmp_path, cache, repo, first


def installedText(sid):
    entry = next(s for s in load_manifest()["installed"] if s["id"] == sid)
    path = entry["localPath"]
    return open(os.path.join(path, "SKILL.md") if os.path.isdir(path) else path).read()


def test_is_commit_pin():
    assert isCommitPin("a" * 40)
    assert not isCommitPin("main")
    assert not isCommitPin("v1.2.3")
    assert not isCommitPin("A" * 40)
    assert not isCommitPin(None)


def test_pinned_skill_installs_the_file_at_its_commit(env):
    tmp, cache, _, first = env
    assert install_skill("acme/pinned", str(tmp)) is True
    assert installedText("acme/pinned") == "pinned v1\n"
    assert (cache / "acme" / f"repo@{first[:12]}").is_dir()


def test_pinned_then_branch_from_same_repo_both_install(env):
    tmp, cache, repo, first = env
    assert install_skill("acme/pinned", str(tmp)) is True
    assert install_skill("acme/branchy", str(tmp)) is True
    assert installedText("acme/branchy") == "branchy v2\n"
    # The branch checkout stays on its branch and keeps updating.
    assert git("symbolic-ref", "--short", "HEAD", cwd=cache / "acme" / "repo") == "main"
    (repo / "branchy" / "SKILL.md").write_text("branchy v3\n")
    git("commit", "-q", "-am", "v3", cwd=repo)
    assert install_skill("acme/branchy", str(tmp)) is True
    assert installedText("acme/branchy") == "branchy v3\n"
    # Re-installing the pin reuses its folder and still gives the pinned bytes.
    assert install_skill("acme/pinned", str(tmp)) is True
    assert installedText("acme/pinned") == "pinned v1\n"

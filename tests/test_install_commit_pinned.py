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


# H1: a pinned cache folder is trusted only when it is a complete checkout of the pin.

def pinFolder(cache, first):
    return cache / "acme" / f"repo@{first[:12]}"


def test_interrupted_pinned_fetch_is_rebuilt(env):
    tmp, cache, _, first = env
    folder = pinFolder(cache, first)
    folder.mkdir(parents=True)
    git("init", "-q", cwd=folder)  # .git exists, but no commit was ever checked out
    assert install_skill("acme/pinned", str(tmp)) is True
    assert installedText("acme/pinned") == "pinned v1\n"
    assert git("rev-parse", "HEAD", cwd=folder) == first


def test_pinned_cache_at_wrong_commit_is_rebuilt(env):
    tmp, cache, repo, first = env
    folder = pinFolder(cache, first)
    git("clone", "-q", repo.as_uri(), str(folder), cwd=tmp)  # checkout of v2, not the pin
    assert install_skill("acme/pinned", str(tmp)) is True
    assert installedText("acme/pinned") == "pinned v1\n"
    assert git("rev-parse", "HEAD", cwd=folder) == first


def test_pinned_cache_with_incomplete_work_tree_is_rebuilt(env):
    tmp, cache, _, first = env
    assert install_skill("acme/pinned", str(tmp)) is True
    folder = pinFolder(cache, first)
    os.remove(folder / "pinned" / "SKILL.md")  # HEAD is right, the checkout is not
    assert install_skill("acme/pinned", str(tmp)) is True
    assert installedText("acme/pinned") == "pinned v1\n"


def test_failed_pinned_fetch_leaves_no_cache_folder(env):
    tmp, cache, _, _ = env
    missing = "0" * 40
    _write_json_registry(tmp, [
        {"id": "acme/pinned", "name": "Pinned",
         "links": {"github": f"https://github.com/acme/repo/blob/{missing}/pinned/SKILL.md"}},
    ])
    assert install_skill("acme/pinned", str(tmp)) is False
    owner = cache / "acme"
    assert not owner.exists() or sorted(os.listdir(owner)) == []


# H2: the manifest records the pin, and `gaia update` never pulls for a pinned entry.

def manifestEntry(sid):
    return next(s for s in load_manifest()["installed"] if s["id"] == sid)


def test_manifest_records_the_pin(env):
    tmp, cache, _, first = env
    assert install_skill("acme/pinned", str(tmp)) is True
    assert install_skill("acme/branchy", str(tmp)) is True
    assert manifestEntry("acme/pinned")["pinnedCommit"] == first
    assert manifestEntry("acme/pinned")["cachePath"] == str(pinFolder(cache, first))
    assert "pinnedCommit" not in manifestEntry("acme/branchy")


def test_update_skips_pinned_entries_and_leaves_shared_branch_cache_alone(env, capsys):
    tmp, cache, repo, first = env
    assert install_skill("acme/pinned", str(tmp)) is True
    # Another project's branch checkout of the same repository, in the shared cache.
    shared = cache / "acme" / "repo"
    git("clone", "-q", "--depth", "1", repo.as_uri(), str(shared), cwd=tmp)
    before = git("rev-parse", "HEAD", cwd=shared)
    (repo / "branchy" / "SKILL.md").write_text("branchy v3\n")
    git("commit", "-q", "-am", "v3", cwd=repo)
    capsys.readouterr()
    installMod.update_skills(str(tmp))
    out = capsys.readouterr().out
    assert "Skipping acme/pinned: pinned to commit" in out
    assert git("rev-parse", "HEAD", cwd=shared) == before
    assert installedText("acme/pinned") == "pinned v1\n"


def test_update_still_pulls_legacy_entries_without_pin_field(env):
    tmp, cache, repo, _ = env
    assert install_skill("acme/branchy", str(tmp)) is True
    manifest = load_manifest()
    for entry in manifest["installed"]:
        entry.pop("pinnedCommit", None)
        entry.pop("cachePath", None)
    installMod.save_manifest(manifest)
    (repo / "branchy" / "SKILL.md").write_text("branchy v3\n")
    git("commit", "-q", "-am", "v3", cwd=repo)
    installMod.update_skills(str(tmp))
    assert installedText("acme/branchy") == "branchy v3\n"


def test_pinned_cache_folder_is_never_visible_half_built(env, monkeypatch):
    tmp, cache, _, first = env
    folder = pinFolder(cache, first)
    seen = []
    realRun = installMod._run_git

    def watchingRun(args, cwd=None):
        seen.append(folder.exists())
        return realRun(args, cwd=cwd)

    monkeypatch.setattr(installMod, "_run_git", watchingRun)
    assert install_skill("acme/pinned", str(tmp)) is True
    assert seen and not any(seen)
    assert folder.is_dir()
    assert not [n for n in os.listdir(cache / "acme") if ".partial-" in n]

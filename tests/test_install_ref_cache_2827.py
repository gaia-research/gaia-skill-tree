"""Skills that link to different tags or branches of one repository (#2827).

The shared clone keeps the ref it was first cloned at. Before the fix a second skill
at another tag was read from that clone: it installed the wrong version, or failed
on a path only its own tag has. Uses a real local git repository.
"""

import os

import pytest

from gaia_cli import install as installMod
from gaia_cli.install import checkoutHoldsRef, install_skill, refCacheName

from tests.test_install import _write_json_registry
from tests.test_install_commit_pinned import git, installedText, manifestEntry


@pytest.fixture
def env(tmp_path, monkeypatch):
    repo = tmp_path / "upstream" / "repo"
    repo.mkdir(parents=True)
    git("init", "-q", "-b", "main", cwd=repo)
    git("config", "user.email", "t@example.com", cwd=repo)
    git("config", "user.name", "t", cwd=repo)

    def commit(text, *names):
        for name in names:
            (repo / name).mkdir(exist_ok=True)
            (repo / name / "SKILL.md").write_text(f"{name} {text}\n")
        git("add", "-A", cwd=repo)
        git("commit", "-q", "-m", text, cwd=repo)

    commit("v1", "old", "both")
    git("tag", "v1.0", cwd=repo)
    commit("v2", "both", "added")
    git("tag", "-a", "v2.0", "-m", "annotated", cwd=repo)
    commit("tip", "both")

    monkeypatch.chdir(tmp_path)
    cache = tmp_path / ".gaia" / "skills"
    monkeypatch.setattr(installMod, "get_global_cache_dir", lambda: str(cache))
    original = installMod._parse_github_url
    monkeypatch.setattr(installMod, "_parse_github_url", lambda url: (repo.as_uri(), *original(url)[1:]))
    blob = "https://github.com/acme/repo/blob"
    _write_json_registry(tmp_path, [
        {"id": f"acme/{sid}", "name": sid, "links": {"github": f"{blob}/{ref}/{folder}/SKILL.md"}}
        for sid, ref, folder in (
            ("old", "v1.0", "old"), ("both", "v2.0", "both"), ("added", "v2.0", "added"), ("tip", "main", "both"),
        )
    ])
    return tmp_path, cache / "acme", repo, commit


def test_second_tag_delivers_its_own_version(env):
    tmp, _, _, _ = env
    assert install_skill("acme/old", str(tmp)) is True
    assert install_skill("acme/both", str(tmp)) is True
    assert installedText("acme/both") == "both v2\n"
    assert installedText("acme/old") == "old v1\n"


def test_path_only_the_second_tag_has_installs(env):
    tmp, _, _, _ = env
    assert install_skill("acme/old", str(tmp)) is True
    assert install_skill("acme/added", str(tmp)) is True
    assert installedText("acme/added") == "added v2\n"


def test_skills_at_one_ref_share_one_folder(env):
    tmp, owner, _, _ = env
    for sid in ("old", "both", "added", "both"):
        assert install_skill(f"acme/{sid}", str(tmp)) is True
    assert sorted(os.listdir(owner)) == ["repo", refCacheName("repo", "v2.0")]
    assert "cachePath" not in manifestEntry("acme/old")
    assert manifestEntry("acme/both")["cachePath"] == str(owner / refCacheName("repo", "v2.0"))


def test_update_pulls_the_branch_folder_the_skill_reads(env):
    tmp, _, _, commit = env
    assert install_skill("acme/old", str(tmp)) is True  # the shared clone is now at tag v1.0
    assert install_skill("acme/tip", str(tmp)) is True
    assert installedText("acme/tip") == "both tip\n"
    commit("newer", "both")
    installMod.update_skills(str(tmp))
    assert installedText("acme/tip") == "both newer\n"
    assert installedText("acme/old") == "old v1\n"


def test_reinstall_repairs_a_wrong_version_from_an_older_gaia(env):
    tmp, owner, repo, _ = env
    git("clone", "-q", "--depth", "1", "-b", "v1.0", repo.as_uri(), str(owner / "repo"), cwd=tmp)
    installMod.save_manifest({"installed": [{"id": "acme/both", "repoUrl": repo.as_uri(), "subpath": "both"}]})
    assert install_skill("acme/both", str(tmp)) is True
    assert installedText("acme/both") == "both v2\n"


def test_checkout_holds_ref(env):
    tmp, _, repo, _ = env
    git("clone", "-q", "--depth", "1", "-b", "v2.0", repo.as_uri(), str(tmp / "tag"), cwd=tmp)
    assert checkoutHoldsRef(str(tmp / "tag"), "v2.0")
    assert not checkoutHoldsRef(str(tmp / "tag"), "v1.0")
    assert not checkoutHoldsRef(str(tmp / "tag"), None)
    assert checkoutHoldsRef(str(repo), "main") and checkoutHoldsRef(str(repo), None)
    assert not checkoutHoldsRef(str(repo), "other")
    # Unreadable: leave it to the caller, whose failed pull rebuilds the folder.
    assert checkoutHoldsRef(str(tmp / "missing"), "main")


def test_ref_folder_names_are_safe_and_distinct():
    assert refCacheName("repo", "a/b") != refCacheName("repo", "a-b")
    assert "/" not in refCacheName("repo", "feature/../x")

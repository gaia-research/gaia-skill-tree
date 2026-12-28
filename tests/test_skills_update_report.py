"""`gaia skills update` names what it could not update and exits 1 (it used to say "Update complete").

Uses a real local git repository. The command only reports: it never deletes or
replaces an installed skill.
"""

import argparse
import os
import shutil

import pytest

from gaia_cli import install as installMod
from gaia_cli.impl import skills_command
from gaia_cli.install import install_skill, load_manifest

from tests.test_install import _write_json_registry
from tests.test_install_commit_pinned import git, installedText, manifestEntry


@pytest.fixture
def env(tmp_path, monkeypatch):
    repo = tmp_path / "upstream" / "repo"
    repo.mkdir(parents=True)
    git("init", "-q", "-b", "main", cwd=repo)
    git("config", "user.email", "t@example.com", cwd=repo)
    git("config", "user.name", "t", cwd=repo)
    for name in ("kept", "gone"):
        (repo / name).mkdir()
        (repo / name / "SKILL.md").write_text(f"{name} v1\n")
    git("add", "-A", cwd=repo)
    git("commit", "-q", "-m", "v1", cwd=repo)
    git("tag", "v1.0", cwd=repo)

    monkeypatch.chdir(tmp_path)
    cache = tmp_path / ".gaia" / "skills"
    monkeypatch.setattr(installMod, "get_global_cache_dir", lambda: str(cache))
    original = installMod._parse_github_url
    monkeypatch.setattr(installMod, "_parse_github_url", lambda url: (repo.as_uri(), *original(url)[1:]))
    blob = "https://github.com/acme/repo/blob"
    _write_json_registry(tmp_path, [
        {"id": "acme/kept", "name": "Kept", "links": {"github": f"{blob}/main/kept/SKILL.md"}},
        {"id": "acme/gone", "name": "Gone", "links": {"github": f"{blob}/main/gone/SKILL.md"}},
        {"id": "acme/tagged", "name": "Tagged", "links": {"github": f"{blob}/v1.0/kept/SKILL.md"}},
    ])
    return tmp_path, cache / "acme" / "repo", repo


def update(tmp):
    """Run the real command; return its exit code."""
    args = argparse.Namespace(skills_command="update", registry=str(tmp), exclude_pending=True)
    try:
        skills_command(args)
    except SystemExit as exc:
        return exc.code
    return 0


def test_normal_update_delivers_the_new_version(env, capsys):
    tmp, _, repo = env
    assert install_skill("acme/kept", str(tmp))
    (repo / "kept" / "SKILL.md").write_text("kept v2\n")
    git("commit", "-q", "-am", "v2", cwd=repo)
    capsys.readouterr()
    assert update(tmp) == 0
    assert "Update complete. 1 repository/repositories checked." in capsys.readouterr().out
    assert installedText("acme/kept") == "kept v2\n"


def test_skill_removed_by_its_author_is_named_and_left_alone(env, capsys):
    tmp, _, repo = env
    assert install_skill("acme/kept", str(tmp)) and install_skill("acme/gone", str(tmp))
    link = manifestEntry("acme/gone")["localPath"]
    git("rm", "-rq", "gone", cwd=repo)
    git("commit", "-q", "-m", "remove", cwd=repo)
    before = load_manifest()
    capsys.readouterr()
    assert update(tmp) == 1
    out, err = capsys.readouterr()
    assert "Update complete" not in out
    assert "acme/gone does not work" in err and "removed or moved" in err
    assert "gaia skills uninstall acme/gone" in err
    assert "acme/kept" not in err
    assert os.path.lexists(link) and load_manifest() == before


def test_tag_checkout_stays_at_its_tag_and_is_no_failure(env, capsys, monkeypatch):
    tmp, _, repo = env
    assert install_skill("acme/tagged", str(tmp))
    (repo / "kept" / "SKILL.md").write_text("kept v2\n")
    git("commit", "-q", "-am", "v2", cwd=repo)
    monkeypatch.setattr(installMod, "_run_git", lambda *a, **k: pytest.fail("a tag must not be pulled"))
    capsys.readouterr()
    assert update(tmp) == 0
    out = capsys.readouterr().out
    assert "repo stays at v1.0" in out and "Update complete. 1" in out
    assert installedText("acme/tagged") == "kept v1\n"


def test_missing_checkout_folder_is_reported(env, capsys):
    tmp, cache, _ = env
    assert install_skill("acme/kept", str(tmp))
    shutil.rmtree(cache)
    capsys.readouterr()
    assert update(tmp) == 1
    err = capsys.readouterr().err
    assert "acme/kept does not work: its downloaded copy is missing" in err
    assert "gaia skills install acme/kept" in err


def test_failed_pull_is_reported_and_the_skill_still_works(env, capsys):
    tmp, _, repo = env
    assert install_skill("acme/kept", str(tmp))
    shutil.move(repo, repo.with_name("offline"))
    capsys.readouterr()
    assert update(tmp) == 1
    err = capsys.readouterr().err
    assert "repo could not be updated" in err and "acme/kept" in err
    assert "does not work" not in err
    assert installedText("acme/kept") == "kept v1\n"


def test_skill_folder_deleted_from_the_project_is_reported(env, capsys):
    tmp, _, _ = env
    assert install_skill("acme/kept", str(tmp))
    os.remove(manifestEntry("acme/kept")["localPath"])
    capsys.readouterr()
    assert update(tmp) == 1
    assert "gaia skills install acme/kept" in capsys.readouterr().err


def test_nothing_installed_is_no_failure(env):
    assert update(env[0]) == 0
